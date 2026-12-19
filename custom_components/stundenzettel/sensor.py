"""📊 Sensoren: Überstunden-Konto, Stunden diesen Monat, Urlaub und Krank, nächster Arbeitsbeginn und Feierabend – für Dashboard und eigene Automationen."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import timedelta
from typing import Any, Callable

from homeassistant.components.sensor import SensorDeviceClass, SensorEntity, SensorEntityDescription, SensorStateClass
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.dispatcher import async_dispatcher_connect
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.event import async_track_time_interval
from homeassistant.util import dt as dt_util

from .const import DOMAIN, SIGNAL_UPDATE, VERSION


@dataclass(frozen=True, kw_only=True)
class SzSensorDescription(SensorEntityDescription):
    value: Callable[[dict[str, Any]], Any]
    attrs: Callable[[dict[str, Any]], dict[str, Any]] | None = None
    plan: bool = False  # 🔮 rechnet mit der Uhrzeit (Plan) statt mit der Summe → bekommt den Manager und schaut jede Minute nach


def _next_value(m) -> Any:
    n = m.next_work()
    return n["at"] if n else None


def _next_attrs(m) -> dict[str, Any]:
    n = m.next_work()
    if not n:
        return {"datum": None, "beginn": None, "ende": None, "quelle": None, "notiz": None, "in_tagen": None}
    return {"datum": n["date"], "beginn": n["start"], "ende": n["end"], "quelle": n["source"], "notiz": n.get("note"),
            "in_tagen": (n["at"].date() - dt_util.now().date()).days}  # 0 = heute, 1 = morgen …


def _end_value(m) -> Any:
    e = m.end_today()
    return e["at"] if e else None


def _end_attrs(m) -> dict[str, Any]:
    e = m.end_today()
    if not e:
        return {"arbeitstag": False, "beginn": None, "quelle": None, "eingestempelt": False, "vorbei": None}
    return {"arbeitstag": True, "beginn": e["start"], "quelle": e["source"], "eingestempelt": e["stamped_in"],
            "vorbei": e["at"] <= dt_util.now()}


SENSORS = [
    SzSensorDescription(key="balance", name="Überstunden", icon="mdi:scale-balance", native_unit_of_measurement="h",
                        state_class=SensorStateClass.MEASUREMENT, suggested_display_precision=2, value=lambda s: s["balance"],
                        attrs=lambda s: {"stand_vormonat": s["last_month_total"]}),
    SzSensorDescription(key="month", name="Stunden diesen Monat", icon="mdi:clock-outline", native_unit_of_measurement="h",
                        state_class=SensorStateClass.MEASUREMENT, suggested_display_precision=2, value=lambda s: s["month_hours"],
                        attrs=lambda s: {"bezahlt": s["month_paid"]}),
    SzSensorDescription(key="vacation_left", name="Resturlaub", icon="mdi:beach", native_unit_of_measurement="Tage",
                        value=lambda s: s["vacation_left"], attrs=lambda s: {"genommen": s["vacation_taken"]}),
    SzSensorDescription(key="sick", name="Kranktage dieses Jahr", icon="mdi:emoticon-sick-outline", native_unit_of_measurement="Tage",
                        value=lambda s: s["sick_days"]),
    SzSensorDescription(key="child_sick", name="Kind krank dieses Jahr", icon="mdi:account-child-outline", native_unit_of_measurement="Tage",
                        value=lambda s: s.get("child_sick_days", 0)),  # 🧒 getrennt gezählt – wichtig fürs Kinderkrankengeld
    # 🔮 Für Automationen: Wecker stellen, vor Feierabend heizen … (Eintrag → Kalender „Arbeiten“ → Wochenplan; Urlaub/Krank/Frei/Feiertag zählen nicht)
    SzSensorDescription(key="next_work", name="Nächster Arbeitsbeginn", icon="mdi:briefcase-clock-outline",
                        device_class=SensorDeviceClass.TIMESTAMP, plan=True, value=_next_value, attrs=_next_attrs),
    SzSensorDescription(key="end_today", name="Feierabend geplant", icon="mdi:home-clock-outline",
                        device_class=SensorDeviceClass.TIMESTAMP, plan=True, value=_end_value, attrs=_end_attrs),
]


def device_info(entry: ConfigEntry) -> DeviceInfo:
    return DeviceInfo(identifiers={(DOMAIN, entry.entry_id)}, name=entry.title or "Stundenzettel", manufacturer="Mister-M",
                      sw_version=VERSION, entry_type=DeviceEntryType.SERVICE)


def entity_prefix(entry: ConfigEntry) -> str:
    """🏷️ Der erste heißt wie bisher „stundenzettel_…“, jeder weitere nach seinem Namen (z. B. „stundenzettel_anna_…“)."""
    if entry.unique_id in (None, DOMAIN):
        return "stundenzettel"
    slug = _slug(entry.title or "") or str(entry.unique_id)
    return slug if slug.startswith("stundenzettel") else f"stundenzettel_{slug}"


def manager_of(hass: HomeAssistant, entry: ConfigEntry):
    return hass.data[DOMAIN]["managers"][entry.entry_id]


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback) -> None:
    async_add_entities(SzSensor(hass, entry, d) for d in SENSORS)


def _slug(name: str) -> str:
    out = name.lower()
    for a, b in (("ä", "ae"), ("ö", "oe"), ("ü", "ue"), ("ß", "ss"), (" ", "_")):
        out = out.replace(a, b)
    return "".join(c if c.isalnum() or c == "_" else "_" for c in out).strip("_")


class SzSensor(SensorEntity):
    _attr_has_entity_name = True
    _attr_should_poll = False

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry, desc: SzSensorDescription) -> None:
        self.hass = hass
        self.entity_description = desc
        self._attr_unique_id = f"{entry.entry_id}_{desc.key}"
        self._attr_device_info = device_info(entry)
        self._entry = entry
        self.entity_id = f"sensor.{entity_prefix(entry)}_{_slug(desc.name)}"

    async def async_added_to_hass(self) -> None:
        self.async_on_remove(async_dispatcher_connect(self.hass, f"{SIGNAL_UPDATE}_{self._entry.entry_id}", self._update))
        if self.entity_description.plan:  # 🔮 Beginn vorbei → nächster Tag rückt nach (ohne dass sich im Stundenzettel etwas ändert)
            self.async_on_remove(async_track_time_interval(self.hass, self._minute, timedelta(minutes=1)))

    @callback
    def _update(self) -> None:
        self.async_write_ha_state()

    @callback
    def _minute(self, _now: Any) -> None:
        self.async_write_ha_state()

    @property
    def _sum(self) -> dict[str, Any]:
        return manager_of(self.hass, self._entry).summary()

    @property
    def _src(self) -> Any:
        return manager_of(self.hass, self._entry) if self.entity_description.plan else self._sum

    @property
    def native_value(self) -> Any:
        return self.entity_description.value(self._src)

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        return self.entity_description.attrs(self._src) if self.entity_description.attrs else None
