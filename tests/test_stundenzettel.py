"""🧪 Tests: Rechnen, Import, Stempeln, Kalender (mit einem Pappkalender statt Google)."""

from __future__ import annotations

from datetime import date, datetime, timedelta
from types import SimpleNamespace
from unittest.mock import patch

import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry, async_fire_time_changed

from homeassistant.components.calendar import CalendarEntityFeature
from homeassistant.core import HomeAssistant
from homeassistant.setup import async_setup_component
from homeassistant.util import dt as dt_util

from custom_components.stundenzettel import manager as mgr
from custom_components.stundenzettel.const import DEFAULT_SETTINGS, DOMAIN

ST = dict(DEFAULT_SETTINGS)


def test_pause_rules_wie_auf_dem_zettel():
    # 6:30–16:15 → 9,25 · 6:30–12:00 → 5,25 · 6:30–10:45 → 4,00 (ausgedachte Beispiel-Tage)
    assert mgr.day_hours({"kind": "work", "start": "06:30", "end": "16:15"}, ST)["hours"] == 9.25
    assert mgr.day_hours({"kind": "work", "start": "06:30", "end": "12:00"}, ST)["hours"] == 5.25
    assert mgr.day_hours({"kind": "work", "start": "06:30", "end": "10:45"}, ST)["hours"] == 4.0
    assert mgr.day_hours({"kind": "work", "start": "07:00", "end": "17:00", "pause": 0.5}, ST)["hours"] == 9.5
    assert mgr.day_hours({"kind": "urlaub"}, ST)["hours"] == 8
    assert mgr.day_hours({"kind": "pauschal", "amount": 40}, ST)["hours"] == 0


def test_monate_und_konto():
    days = {
        "2026-01-05": {"kind": "work", "start": "06:30", "end": "16:15"},
        "2026-01-06": {"kind": "urlaub"},
        "2026-03-02": {"kind": "krank"},
    }
    st = {**ST, "paid_hours": 10, "start_balance": 5}
    rows = mgr.compute_months(days, {"2026-01": {"adjust": -2}}, st, date(2026, 3, 31))
    jan, feb, mar = rows
    assert jan["hours"] == 17.25 and jan["paid"] == 10 and jan["total"] == pytest.approx(5 + 7.25 - 2)
    assert feb["tracked"] is False and feb["total"] == jan["total"]  # Lücke zählt nicht
    assert mar["old"] == jan["total"] and mar["krank"] == 1
    assert jan["long"] == 1  # 9,75 Std. weg ≥ 8



def test_kommende_monate_zaehlen_nicht():
    """🔮 Schon eingetragener Urlaub im Dezember darf das Konto im November nicht runterziehen."""
    days = {
        "2026-10-05": {"kind": "work", "start": "06:30", "end": "16:15"},
        "2026-11-02": {"kind": "work", "start": "06:30", "end": "16:15"},
        "2026-12-21": {"kind": "urlaub"},
        "2026-12-22": {"kind": "urlaub"},
    }
    st = {**ST, "paid_hours": 9.25, "start_balance": 0}
    rows = mgr.compute_months(days, {}, st, date(2026, 11, 4))
    okt, nov, dez = rows
    assert okt["total"] == 0 and "now" in nov and nov["future"] is False
    assert dez["future"] is True and dez["tracked"] is False and dez["paid"] == 0
    assert dez["total"] == nov["total"] and dez["urlaub"] == 2

def test_soll_frueher_anders():
    st = {**ST, "paid_hours": 175, "paid_periods": [{"from": "2012-03", "hours": 160}, {"from": "2023-01", "hours": 175}]}
    assert mgr.paid_for("2015-06", st) == 160 and mgr.paid_for("2024-02", st) == 175 and mgr.paid_for("2010-01", st) == 175


def test_import_text():
    text = """  März 2012      April 2012
15.03.2012    7:00 - 17:00       9,5        02.04.2012    7:00 - 17:00        9,5
16.03.2012    7:00 - 15:30         8        14.04.2012    8:00 - 11:00    33,00 Euro
12.06.2012     7:00 - 10:45     3,5
12.06.2012    11:30 - 16:00    4,25
02.08.2012       Urlaub            8        24.01.2026       Wochenende      0
25.05.2026         Feiertag       8
26.03.3014    7:00 - 16:00   8,5
"""
    found, skipped = mgr.parse_import(text)
    assert found["2012-03-15"] == {"kind": "work", "start": "07:00", "end": "17:00", "pause": 0.5}
    assert found["2012-04-14"]["kind"] == "pauschal" and found["2012-04-14"]["amount"] == 33
    assert found["2012-08-02"]["kind"] == "urlaub" and found["2026-05-25"]["kind"] == "feiertag"
    assert "2026-01-24" not in found and skipped == 2  # Wochenende + Tippfehler-Jahr 3014
    split = found["2012-06-12"]
    assert split["start"] == "07:00" and split["end"] == "16:00"
    assert mgr.day_hours(split, ST)["hours"] == 7.75


def test_beschreibung_lesen():
    note, pause = mgr.parse_desc("Musterstadt - Terrasse\n[9,25 Stunden (+0,50 h Pause)]")
    assert note == "Musterstadt - Terrasse" and pause == 0.5
    assert mgr.desc_line(9.25, 0.5) == "[9,25 Stunden (+0,50 h Pause)]"


class FakeCal:
    """📅 Pappkalender: kann anlegen und löschen, aber NICHT ändern (wie Google in HA)."""

    supported_features = CalendarEntityFeature.CREATE_EVENT | CalendarEntityFeature.DELETE_EVENT

    def __init__(self):
        self.events = []
        self.n = 0

    async def async_get_events(self, hass, start, end):
        return [e for e in self.events if start <= e.start < end]

    async def async_create_event(self, **kw):
        self.n += 1
        self.events.append(SimpleNamespace(uid=f"u{self.n}", recurrence_id=None, start=kw["dtstart"], end=kw["dtend"],
                                           summary=kw["summary"], description=kw.get("description"), location=kw.get("location")))

    async def async_delete_event(self, uid, recurrence_id=None, recurrence_range=None):
        self.events = [e for e in self.events if e.uid != uid]


@pytest.fixture(autouse=True)
async def _zeit(hass: HomeAssistant, freezer):
    await hass.config.async_set_time_zone("Europe/Berlin")
    freezer.move_to(datetime(2026, 11, 4, 12, 0, tzinfo=dt_util.get_time_zone("Europe/Berlin")))


async def _setup(hass: HomeAssistant):
    assert await async_setup_component(hass, "http", {})
    hass.config.components.update({"frontend", "lovelace", "panel_custom"})
    entry = MockConfigEntry(domain=DOMAIN, title="Stundenzettel", data={}, options={"sidebar": False})
    entry.add_to_hass(hass)
    with patch("custom_components.stundenzettel.frontend.add_extra_js_url"):
        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()
    return hass.data[DOMAIN]["manager"]


async def test_setup_und_tag(hass: HomeAssistant):
    m = await _setup(hass)
    res = m.apply([{"type": "day_set", "date": "2026-10-29", "kind": "work", "start": "06:30", "end": "16:15", "note": "Beispiel-Baustelle"}])
    assert res[0]["ok"]
    assert m.snapshot()["days"]["2026-10-29"]["hours"] == 9.25
    bad = m.apply([{"type": "day_set", "date": "2026-10-30", "kind": "work", "start": "06:30"}])
    assert not bad[0]["ok"]
    await hass.async_block_till_done()
    assert hass.states.get("sensor.stundenzettel_ueberstunden") is not None
    assert hass.states.get("binary_sensor.stundenzettel_eingestempelt").state == "off"


async def test_kalender_lesen_und_schreiben(hass: HomeAssistant, monkeypatch):
    cal = FakeCal()
    monkeypatch.setattr(mgr, "_cal_entity", lambda hass, eid: cal)
    m = await _setup(hass)
    tz = dt_util.get_default_time_zone()
    d0 = dt_util.now().date() - timedelta(days=3)
    a = datetime.combine(d0, datetime.min.time(), tz) + timedelta(hours=6, minutes=30)
    await cal.async_create_event(dtstart=a, dtend=a + timedelta(hours=9, minutes=45), summary="Arbeiten", description="Beispiel\n[9,25 Stunden (+0,50 h Pause)]")
    m.apply([{"type": "set", "key": "calendar", "value": "calendar.test"}])
    await m.async_sync()
    e = m.data["days"][d0.isoformat()]
    assert e["source"] == "calendar" and e["start"] == "06:30" and e["end"] == "16:15" and e["pause"] == 0.5 and e["note"] == "Beispiel"
    # ✍️ In der Karte ändern + Schreiben an → alter Termin weg, neuer rein (Google kann nicht ändern)
    m.apply([{"type": "set", "key": "cal_write", "value": True}])
    m.apply([{"type": "day_set", "date": d0.isoformat(), "kind": "work", "start": "06:30", "end": "15:00", "note": "Beispiel"}])
    await hass.async_block_till_done()
    assert len(cal.events) == 1
    ev = cal.events[0]
    assert ev.uid != "u1" and ev.end == a + timedelta(hours=8, minutes=30) and ev.description.endswith("[8,00 Stunden (+0,50 h Pause)]")
    await m.async_sync()  # der Kalender überschreibt den Tag „von Hand“ nicht
    assert m.data["days"][d0.isoformat()]["source"] == "card"
    # 🤒 Krank statt Arbeit → Termin wird gelöscht
    m.apply([{"type": "day_set", "date": d0.isoformat(), "kind": "krank"}])
    await hass.async_block_till_done()
    assert cal.events == []


async def test_stempeln(hass: HomeAssistant):
    m = await _setup(hass)
    m.apply([{"type": "set", "key": "round", "value": 15}])
    base = dt_util.now().replace(hour=6, minute=28, second=0, microsecond=0)
    m.apply([{"type": "stamp_in", "ts": base.timestamp() * 1000}])
    assert m.data["stamp"]["in"] == "06:30"
    m.apply([{"type": "stamp_out", "ts": (base + timedelta(hours=9, minutes=49)).timestamp() * 1000}])
    e = m.data["days"][base.date().isoformat()]
    assert (e["start"], e["end"], e["source"]) == ("06:30", "16:15", "stamp") and m.data["stamp"] is None


async def test_zone_stempeln(hass: HomeAssistant):
    m = await _setup(hass)
    hass.states.async_set("zone.arbeit", "0", {"friendly_name": "Arbeit"})
    hass.states.async_set("person.test", "home")
    m.apply([{"type": "set", "key": "stamp_person", "value": "person.test"}, {"type": "set", "key": "stamp_zone", "value": "zone.arbeit"}])
    hass.states.async_set("person.test", "Arbeit")
    await hass.async_block_till_done()
    assert m.data["stamp"] is not None
    hass.states.async_set("person.test", "not_home")
    await hass.async_block_till_done()
    assert m.data["stamp"] is None and m.data["days"]



async def test_ort_vom_handy(hass: HomeAssistant):
    """📍 Ort vom Handy kommt mit den Daten mit (auch für die Offline-App) und meldet sich nur bei neuem Ort."""
    m = await _setup(hass)
    hass.states.async_set("sensor.handy_geocoded_location", "Linnenkamp 2, Lünen", {"locality": "Lünen"})
    m.apply([{"type": "set", "key": "place_sensor", "value": "sensor.handy_geocoded_location"}])
    assert m.snapshot()["place_now"] == "Lünen"
    hass.states.async_set("sensor.handy_geocoded_location", "Markt 1, Steinfurt", {"locality": "Steinfurt"})
    await hass.async_block_till_done()
    assert m.snapshot()["place_now"] == "Steinfurt"
    hass.states.async_set("sensor.handy_geocoded_location", "Markt 1, Steinfurt", {"locality": "null"})
    await hass.async_block_till_done()
    assert m.snapshot()["place_now"] is None
    m.apply([{"type": "set", "key": "place_sensor", "value": ""}])
    assert m.snapshot()["place_now"] is None


async def test_letzter_ort(hass: HomeAssistant):
    """🕘 Letzter Ort: Wettringen → Altenberge → Steinfurt – der Ort davor rückt nach, „unbekannt“ und gleicher Ort ändern nichts."""
    m = await _setup(hass)
    sensor = "sensor.handy_geocoded_location"

    async def go(loc):
        hass.states.async_set(sensor, f"Markt 1, {loc}", {"locality": loc})
        await hass.async_block_till_done()

    hass.states.async_set(sensor, "Kirchstr. 1, Wettringen", {"locality": "Wettringen"})
    m.apply([{"type": "set", "key": "place_sensor", "value": sensor}])
    snap = m.snapshot()
    assert snap["place_cur"] == "Wettringen" and snap["place_prev"] is None  # noch kein letzter Ort
    await go("Altenberge")
    snap = m.snapshot()
    assert (snap["place_now"], snap["place_prev"]) == ("Altenberge", "Wettringen")
    await go("Altenberge")  # gleicher Ort nochmal (neue Straße) → bleibt
    assert m.snapshot()["place_prev"] == "Wettringen"
    await go("null")  # Sensor kurz ohne Ort → letzter Ort bleibt
    assert m.snapshot()["place_prev"] == "Wettringen" and m.data["place_cur"] == "Altenberge"
    await go("Steinfurt")
    snap = m.snapshot()
    assert (snap["place_now"], snap["place_prev"]) == ("Steinfurt", "Altenberge")  # Wettringen fällt raus
    await go("Altenberge")  # zurück → die beiden tauschen
    assert m.snapshot()["place_prev"] == "Steinfurt"
    m.apply([{"type": "set", "key": "place_sensor", "value": ""}])
    assert m.snapshot()["place_prev"] is None  # Sensor aus → kein letzter Ort in der Karte

async def test_import_und_konto_stellen(hass: HomeAssistant):
    m = await _setup(hass)
    prev = m.import_text("01.10.2026 7:00 - 17:00 9,5\n02.10.2026 Urlaub 8", apply=False, overwrite=False)
    assert prev["found"] == 2 and prev["new"] == 2 and not m.data["days"]
    m.import_text("01.10.2026 7:00 - 17:00 9,5\n02.10.2026 Urlaub 8", apply=True, overwrite=False)
    assert len(m.data["days"]) == 2
    res = m.apply([{"type": "balance_fix", "month": "2026-10", "value": 12.5}])
    assert res[0]["ok"]
    assert next(r for r in m.months() if r["month"] == "2026-10")["total"] == 12.5
    b = m.backup()
    m.factory_reset()
    assert not m.data["days"]
    m.restore(b)
    assert len(m.data["days"]) == 2


async def test_einrichten_mehrfach(hass: HomeAssistant):
    """👥 Erster Stundenzettel wie bisher, jeder weitere braucht einen eigenen Namen."""
    from homeassistant import config_entries

    assert await async_setup_component(hass, "http", {})
    hass.config.components.update({"frontend", "lovelace", "panel_custom", "websocket_api"})
    with patch("custom_components.stundenzettel.async_setup_entry", return_value=True):
        r = await hass.config_entries.flow.async_init(DOMAIN, context={"source": config_entries.SOURCE_USER})
        assert r["type"] == "form"
        r = await hass.config_entries.flow.async_configure(r["flow_id"], {"sidebar": False})
        assert r["type"] == "create_entry" and r["title"] == "Stundenzettel" and r["result"].unique_id == DOMAIN
        r = await hass.config_entries.flow.async_init(DOMAIN, context={"source": config_entries.SOURCE_USER})
        assert r["type"] == "form"
        r = await hass.config_entries.flow.async_configure(r["flow_id"], {"name": "Stundenzettel", "sidebar": False})
        assert r["type"] == "form" and r["errors"] == {"name": "name_needed"}
        r = await hass.config_entries.flow.async_configure(r["flow_id"], {"name": "Erika Muster", "sidebar": False})
        assert r["type"] == "create_entry" and r["title"] == "Erika Muster" and r["result"].unique_id == "erika_muster"
        r = await hass.config_entries.flow.async_init(DOMAIN, context={"source": config_entries.SOURCE_USER})
        r = await hass.config_entries.flow.async_configure(r["flow_id"], {"name": "Erika Muster", "sidebar": False})
        assert r["type"] == "abort"


async def test_zwei_stundenzettel_getrennt(hass: HomeAssistant, hass_ws_client):
    """👥 Zwei Personen, zwei Firmen: eigene Daten, eigene Sensoren, Karte wählt per entry_id."""
    first = await _setup(hass)
    e2 = MockConfigEntry(domain=DOMAIN, title="Erika Muster", unique_id="erika_muster", data={}, options={"sidebar": False})
    e2.add_to_hass(hass)
    with patch("custom_components.stundenzettel.frontend.add_extra_js_url"):
        assert await hass.config_entries.async_setup(e2.entry_id)
        await hass.async_block_till_done()
    second = hass.data[DOMAIN]["managers"][e2.entry_id]
    assert second is not first and hass.data[DOMAIN]["manager"] is first
    assert second.store.key == f"{DOMAIN}.{e2.entry_id}" and first.store.key == DOMAIN
    second.apply([{"type": "day_set", "date": "2026-11-03", "kind": "work", "start": "08:00", "end": "12:00"}])
    await hass.async_block_till_done()
    assert "2026-11-03" in second.data["days"] and "2026-11-03" not in first.data["days"]
    assert hass.states.get("sensor.stundenzettel_erika_muster_stunden_diesen_monat") is not None
    assert hass.states.get("sensor.stundenzettel_stunden_diesen_monat") is not None
    assert hass.states.get("binary_sensor.stundenzettel_erika_muster_eingestempelt") is not None
    client = await hass_ws_client(hass)
    await client.send_json({"id": 1, "type": "stundenzettel/entries"})
    res = (await client.receive_json())["result"]["entries"]
    assert {e["title"] for e in res} == {"Stundenzettel", "Erika Muster"} and sum(e["first"] for e in res) == 1
    await client.send_json({"id": 2, "type": "stundenzettel/apply", "entry_id": e2.entry_id,
                            "ops": [{"type": "day_set", "date": "2026-11-02", "kind": "urlaub"}]})
    assert (await client.receive_json())["success"]
    assert "2026-11-02" in second.data["days"] and "2026-11-02" not in first.data["days"]
    await hass.services.async_call(DOMAIN, "tag_eintragen", {"stundenzettel": e2.entry_id, "datum": "2026-11-05", "art": "krank"}, blocking=True)
    assert "2026-11-05" in second.data["days"] and "2026-11-05" not in first.data["days"]
    assert await hass.config_entries.async_unload(e2.entry_id)
    assert e2.entry_id not in hass.data[DOMAIN]["managers"] and hass.data[DOMAIN]["manager"] is first


async def test_pin(hass: HomeAssistant):
    """🔒 PIN: festlegen, prüfen, Offline-Schlüssel, 5× falsch = Pause, Werkseinstellungen behalten sie."""
    import hashlib

    from homeassistant.exceptions import HomeAssistantError

    m = await _setup(hass)
    snap = m.snapshot()
    assert snap["pin"] is False and snap["pin_off"] is None
    m.set_pin("4711")
    snap = m.snapshot()
    assert snap["pin"] is True and "4711" not in str(snap)  # die echte PIN geht nie raus
    off = snap["pin_off"]
    assert hashlib.pbkdf2_hmac("sha256", b"4711", bytes.fromhex(off["salt"]), off["iter"]).hex() == off["hash"]  # so rechnet die Karte offline nach
    assert m.check_pin("4711") and not m.check_pin("0000")
    with pytest.raises(HomeAssistantError):
        m.set_pin("12")  # zu kurz
    with pytest.raises(HomeAssistantError):
        m.set_pin("5555", old="0000")  # alte PIN falsch
    for _ in range(2):  # zusammen mit den 3 Fehlversuchen oben (2× ohne alte PIN) = 5× falsch
        m.check_pin("0000")
    with pytest.raises(HomeAssistantError):
        m.check_pin("4711")  # 5× falsch → 1 Minute Pause
    m._pin_locked_until = 0
    m.factory_reset()
    assert m.snapshot()["pin"] is True  # 💣 alles weg, nur die PIN bleibt
    m.clear_pin()
    assert m.snapshot()["pin"] is False


async def test_ansicht_einstellungen(hass: HomeAssistant):
    """👁️ Neue Schalter: Maskottchen, Verschleiern, Reiter, ganze Karte sperren."""
    m = await _setup(hass)
    res = m.apply([{"type": "set", "key": "mascot", "value": True}, {"type": "set", "key": "view", "value": {"monat": False, "quatsch": True}},
                   {"type": "set", "key": "veil", "value": 1}, {"type": "set", "key": "lock_all", "value": True}])
    assert all(r["ok"] for r in res)
    st = m.snapshot()["settings"]
    assert st["mascot"] is True and st["veil"] is True and st["lock_all"] is True and st["view"] == {"monat": False}


async def test_offline_app_seite(hass: HomeAssistant, hass_client_no_auth):
    """📱 Die Offline-App ist ohne Anmeldung abrufbar, enthält aber keine Daten – nur Programm."""
    await _setup(hass)
    client = await hass_client_no_auth()
    r = await client.get("/stundenzettel/app/")
    body = await r.text()
    assert r.status == 200 and "__SZ_VERSION__" not in body and "stundenzettel-card" in body
    r = await client.get("/stundenzettel/app/sw.js")
    assert r.status == 200 and r.headers.get("Service-Worker-Allowed") == "/stundenzettel/app/"
    assert (await client.get("/stundenzettel/app/manifest.webmanifest")).status == 200
    assert (await client.get("/stundenzettel/app/geheim.json")).status == 404


async def test_resturlaub_vorjahr(hass: HomeAssistant) -> None:
    """🧳 Resturlaub aus dem Vorjahr zählt zum Anspruch dazu, Unsinn wird aussortiert."""
    m = mgr.StundenzettelManager(hass)
    y = str(m.today().year)
    assert m._clean_setting("vacation_carry", {y: "9", "abc": 3, "2025": 0}) == {y: 9.0}
    m.data["settings"]["vacation_carry"] = {y: 9}
    m.data["days"][f"{y}-01-02"] = {"kind": "urlaub"}
    s = m.summary()
    assert s["vacation_carry"] == 9 and s["vacation_left"] == 30 + 9 - 1


def test_pause_nach_uhrzeit_beim_gehen():
    """☕ Marco: Gehen bis 12 Uhr → 0,25 Pause, danach 0,50."""
    st = {**ST, "pause_by": "ende", "pause_rules": [{"from": 0, "pause": 0.25}, {"from": 12, "pause": 0.5}]}
    assert mgr.day_hours({"kind": "work", "start": "06:30", "end": "12:00"}, st)["hours"] == 5.25
    assert mgr.day_hours({"kind": "work", "start": "06:30", "end": "12:15"}, st)["pause"] == 0.5
    assert mgr.day_hours({"kind": "work", "start": "06:30", "end": "16:15"}, st)["hours"] == 9.25
    assert mgr.day_hours({"kind": "work", "start": "06:30", "end": "16:15", "pause": 0}, st)["hours"] == 9.75  # von Hand bleibt von Hand


def test_bezahlt_bis_monat():
    """💶 „bis Dezember 2019: 160“, danach das aktuelle Soll."""
    st = {**ST, "paid_hours": 175, "paid_until": [{"until": "2019-12", "hours": 160}]}
    assert mgr.paid_for("2015-06", st) == 160 and mgr.paid_for("2019-12", st) == 160 and mgr.paid_for("2020-01", st) == 175


async def test_pause_set_und_pdf(hass: HomeAssistant) -> None:
    """📝 Snapshot sagt, ob die Pause wirklich eingetragen ist · 📄 PDF-Link für die HA-App."""
    from custom_components.stundenzettel.pdf_share import get_pdf, store_pdf

    m = mgr.StundenzettelManager(hass)
    m.data["days"]["2026-11-02"] = {"kind": "work", "start": "06:30", "end": "16:15"}
    m.data["days"]["2026-11-03"] = {"kind": "work", "start": "06:30", "end": "16:15", "pause": 0.25}
    days = m.snapshot()["days"]
    assert days["2026-11-02"]["pause_set"] is False and days["2026-11-02"]["pause"] == 0.5
    assert days["2026-11-03"]["pause_set"] is True
    import base64

    r = store_pdf(hass, base64.b64encode(b"%PDF-1.4 test").decode(), "Stundenzettel Nov")
    assert r["url"].startswith("/api/stundenzettel/pdf/") and r["url"].endswith("/Stundenzettel-Nov.pdf")
    assert get_pdf(hass, r["url"].split("/")[4])["data"].startswith(b"%PDF")
    with pytest.raises(ValueError):
        store_pdf(hass, base64.b64encode(b"keine pdf").decode())


async def test_fehlender_termin_kommt_zurueck(hass: HomeAssistant, monkeypatch):
    """📤 Karte ist die Chefin: im Kalender gelöschter Termin wird beim Abgleich neu angelegt – ohne Doppelte."""
    cal = FakeCal()
    monkeypatch.setattr(mgr, "_cal_entity", lambda hass, eid: cal)
    m = await _setup(hass)
    d0 = (dt_util.now().date() - timedelta(days=2)).isoformat()
    m.apply([{"type": "set", "key": "calendar", "value": "calendar.test"}, {"type": "set", "key": "cal_write", "value": True}])
    m.apply([{"type": "day_set", "date": d0, "kind": "work", "start": "06:30", "end": "16:15"}])
    await hass.async_block_till_done()
    assert len(cal.events) == 1
    cal.events = []  # 🗑️ aus Versehen im Kalender gelöscht
    res = await m.async_sync()
    await hass.async_block_till_done()
    assert res.get("write") == 1 and len(cal.events) == 1 and m.data["days"][d0]["source"] == "card"
    await m.async_sync()
    await hass.async_block_till_done()
    assert len(cal.events) == 1  # keine doppelten Termine
    # 📤 Zeitraum nachschreiben
    cal.events = []
    assert m.cal_write_range(date.fromisoformat(d0), dt_util.now().date()) == 1
    await hass.async_block_till_done()
    assert len(cal.events) == 1


TSV = "\n".join([
    "Oktober\t2026\t\t\tNovember\t2026",
    "Datum\tZeit\tStunden\t\tDatum\tZeit\tStunden",
    "01.10.2026\t6:30 - 16:15\t9,25\t\t02.11.2026\t6:30 - 16:15\t9,25",
    "02.10.2026\t6:30 - 16:15\t9,25",
    "\t\t20,5",
    "Bezahlt\t-175\t-154,5\t\tBezahlt\t-175\t-165,75",
    "Ü.-Alt\t\t31\t\tÜ.-Alt\t\t0",
    "Ü.-Gesamt\t\t-123,5\t\tÜ.-Gesamt\t\t-165,75",
    "Urlaubstage\t\t0",
    "Kranktage\t\t0",
    "8 Stunden und ->\t\t2",
])


async def test_import_monatswerte_und_lohnabrechnung(hass: HomeAssistant) -> None:
    """🧾 Import übernimmt die Monatswerte 1:1 · 💶 Ü.-Alt laut Lohnabrechnung · laufender Monat bleibt frei."""
    months = mgr.parse_import_months(TSV)
    assert months["2026-10"] == {"sum": 20.5, "alt": 31.0, "ges": -123.5, "urlaub": 0.0, "krank": 0.0, "long": 2.0}
    m = mgr.StundenzettelManager(hass)
    m.data["months"]["2026-10"] = {"adjust": -10}
    res = m.import_text(TSV, apply=True, overwrite=False)
    assert res["months"] == 1 and "2026-11" not in m.data["months"]  # November wartet auf die Lohnabrechnung
    assert "adjust" not in m.data["months"]["2026-10"]
    rows = {r["month"]: r for r in m.months()}
    okt = rows["2026-10"]
    assert okt["old"] == 31 and okt["hours"] == 20.5 and okt["total"] == -123.5 and okt["sheet"] and okt["long"] == 2
    assert rows["2026-11"]["old"] == -123.5
    # 💶 Lohnabrechnung für November: Konto rechnet mit der Zahl vom Chef weiter, Abweichung sichtbar
    m.apply([{"type": "month_set", "month": "2026-11", "alt": -120}])
    nov = {r["month"]: r for r in m.months()}["2026-11"]
    assert nov["old"] == -120 and nov["alt"] and nov["calc_old"] == -123.5
    m.apply([{"type": "month_set", "month": "2026-11", "alt": None}])
    assert {r["month"]: r for r in m.months()}["2026-11"]["old"] == -123.5
    # 🧮 „Mit Karte neu rechnen“ → Tage zählen wieder
    m.apply([{"type": "month_set", "month": "2026-10", "sheet": None}])
    assert {r["month"]: r for r in m.months()}["2026-10"]["hours"] == 18.5
    # 🥪 8 Stunden und → zählt ohne Pause
    m.data["days"]["2026-09-01"] = {"kind": "work", "start": "06:30", "end": "14:45"}  # 8,25 da, 7,75 ohne Pause
    assert {r["month"]: r for r in m.months()}["2026-09"]["long"] == 0


# ---------------------------------------------------------------- 📄 Zettel vom Chef (AUSGEDACHT, Max Mustermann)
def _fake_zeitsaldenliste() -> bytes:
    """Baut eine kleine PDF wie aus „Microsoft Print to PDF“: Schrift mit Glyph-Nummern (Identity-H) + ToUnicode."""
    import zlib

    def hx(t: str) -> str:
        return "".join(f"<{ord(c):04X}>" for c in t)

    rows = [  # (y, [(x, Text oder [Text, Abstand, Text …])])
        (70, [(75, "Zeitsaldenliste Juni 2026")]),
        (90, [(75, "Mitarbeiter :     1, Mustermann, Max")]),
        (120, [(60, "01.06.2026"), (120, "Mo"), (150, ["K", -4000, "G"]), (160, "06:20"), (230, "16:15"), (300, "09:15"), (340, "09:15"), (380, "08:05"), (420, "00:30"), (500, "01:10")]),
        (135, [(60, "02.06.2026"), (120, "Di  K"), (150, ["N", -4000, "N"]), (160, "00:00"), (230, "00:00"), (380, "08:05"), (460, "08:05")]),
        (150, [(60, "04.06.2026"), (120, "DoVF"), (150, ["N", -4000, "N"]), (160, "00:00"), (230, "00:00"), (380, "08:05"), (460, "08:05")]),
        (165, [(60, "05.06.2026"), (120, "Fr"), (150, ["K", -4000, "G"]), (160, "06:15"), (230, "12:00"), (300, "05:15"), (340, "05:15"), (380, "08:05"), (420, "00:15")]),
        (200, [(100, "Gesamt"), (300, "30:36")]),
        (215, [(100, "Sollzeit"), (300, "32:20")]),
        (230, [(100, "Saldo Vormonat"), (300, "10:30")]),
        (245, [(100, "Saldo Übertrag"), (300, "-2:45")]),
    ]
    ops = []
    for y, cells in rows:
        for x, t in cells:
            arr = "".join(hx(p) if isinstance(p, str) else f"{p}" for p in (t if isinstance(t, list) else [t]))
            ops.append(f"BT /F1 10 Tf 1 0 0 -1 {x} {y} Tm [{arr}] TJ ET")
    content = zlib.compress("\n".join(ops).encode())
    chars = sorted({ord(c) for _, cells in rows for _, t in cells for c in "".join(p for p in (t if isinstance(t, list) else [t]) if isinstance(p, str))})
    cmap = ("/CIDInit /ProcSet findresource begin begincmap 1 begincodespacerange <0000> <FFFF> endcodespacerange "
            f"{len(chars)} beginbfchar " + " ".join(f"<{c:04X}> <{c:04X}>" for c in chars) + " endbfchar endcmap end").encode()
    objs = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >>",
        b"<< /Filter /FlateDecode /Length %d >>\nstream\n" % len(content) + content + b"\nendstream",
        b"<< /Type /Font /Subtype /Type0 /BaseFont /F1 /Encoding /Identity-H /DescendantFonts [ << /W [ 32 [ 250 ] 48 57 500 ] /DW 500 >> ] /ToUnicode 6 0 R >>",
        b"<< /Length %d >>\nstream\n" % len(cmap) + cmap + b"\nendstream",
    ]
    out = b"%PDF-1.7\n" + b"".join(b"%d 0 obj\n" % (i + 1) + o + b"\nendobj\n" for i, o in enumerate(objs))
    return out + b"%%EOF"


def test_zettel_vom_chef_lesen():
    from custom_components.stundenzettel import zettel

    z = zettel.read_zettel(_fake_zeitsaldenliste())
    assert z["month"] == "2026-06"
    assert z["days"]["2026-06-01"] == {"h": 9.25, "in": "06:20", "out": "16:15", "pause": 0.5}
    assert z["days"]["2026-06-02"]["kind"] == "krank" and z["days"]["2026-06-04"]["kind"] == "feiertag"
    assert z["days"]["2026-06-05"]["h"] == 5.25
    assert z["saldo_vm"] == 10.5 and z["saldo_ue"] == -2.75 and z["gesamt"] == 30.6 and z["soll"] == 32.33
    # 📋 Kopierter Text geht genauso
    text = "Zeitsaldenliste Juni 2026\n01.06.2026 Mo K 06:20 G 16:15 09:15 09:15 08:05 00:30 01:10\nSaldo Übertrag -2:45\n"
    assert zettel.read_zettel(text.encode())["days"]["2026-06-01"]["h"] == 9.25
    # 🚫 Andere Zettel / Fotos: klare Meldung
    for bad in (b"%PDF-1.4\n1 0 obj << >> endobj", b"irgendein Text", b"\xff\xd8\xff\xe0JPEG"):
        with pytest.raises(zettel.ZettelError):
            zettel.read_zettel(bad)


async def test_zettel_vom_chef_beim_monat(hass: HomeAssistant) -> None:
    from homeassistant.exceptions import HomeAssistantError

    m = mgr.StundenzettelManager(hass)
    m.data["days"]["2026-06-01"] = {"kind": "work", "start": "06:30", "end": "16:15"}
    res = m.boss_import(_fake_zeitsaldenliste(), "Max")
    assert res["month"] == "2026-06" and res["days"] == 4 and res["saldo_vm"] == 10.5
    assert m.data["months"]["2026-06"]["boss"]["days"]["2026-06-01"]["h"] == 9.25
    assert m.data["days"]["2026-06-01"]["end"] == "16:15"  # ✋ eigene Tage bleiben, wie sie sind
    with pytest.raises(HomeAssistantError):
        m.boss_import(b"kein Zettel", "Max")
    m.apply([{"type": "month_set", "month": "2026-06", "alt": 10.5}])
    assert m.data["months"]["2026-06"]["alt"] == 10.5 and "boss" in m.data["months"]["2026-06"]
    m.apply([{"type": "month_set", "month": "2026-06", "boss": None}])
    assert "boss" not in m.data["months"]["2026-06"]


# ---------------------------------------------------------------- 🆕 1.0.2-beta.5
def test_geteilter_tag():
    """✂️ 6–11 und 13–17 (dazwischen Arzt): 5 + 4 = 9 Std. – die 2 Std. Lücke sind schon mehr als die Pause."""
    e = {"kind": "work", "start": "06:00", "end": "11:00", "start2": "13:00", "end2": "17:00"}
    assert mgr.day_hours(e, ST) == {"hours": 9.0, "brutto": 9.0, "pause": 0.0}
    # kurze Lücke (15 Min.) → nur der Rest der Pause wird abgezogen: Regel 0,50 − 0,25 Lücke = 0,25
    e2 = {"kind": "work", "start": "06:30", "end": "10:00", "start2": "10:15", "end2": "15:00"}
    assert mgr.day_hours(e2, ST)["pause"] == 0.25 and mgr.day_hours(e2, ST)["hours"] == 8.0
    # nach Uhrzeit beim Gehen: zählt das Ende vom zweiten Block
    st = {**ST, "pause_by": "ende", "pause_rules": [{"from": 0, "pause": 0.25}, {"from": 12, "pause": 0.5}]}
    assert mgr.day_hours({"kind": "work", "start": "06:00", "end": "09:00", "start2": "09:00", "end2": "13:00"}, st)["pause"] == 0.5


def test_halber_urlaub_und_kind_krank():
    st = {**ST, "absence_hours": 8}
    assert mgr.day_hours({"kind": "urlaub_halb"}, st)["hours"] == 4
    assert mgr.day_hours({"kind": "urlaub_halb", "start": "06:30", "end": "10:30"}, st)["hours"] == 7.75  # 4 + 4 − 0,25 Pause
    assert mgr.day_hours({"kind": "kind_krank"}, st)["hours"] == 8
    days = {"2026-10-05": {"kind": "urlaub"}, "2026-10-06": {"kind": "urlaub_halb"}, "2026-10-07": {"kind": "kind_krank"},
            "2026-10-08": {"kind": "krank"}}
    okt = mgr.compute_months(days, {}, st, date(2026, 10, 31))[0]
    assert okt["urlaub"] == 1.5 and okt["kind_krank"] == 1 and okt["krank"] == 1  # 🧒 getrennt gezählt


async def test_zeitraum_halber_urlaub_kind_krank(hass: HomeAssistant) -> None:
    from homeassistant.exceptions import HomeAssistantError

    m = mgr.StundenzettelManager(hass)
    m.data["days"]["2026-12-25"] = {"kind": "feiertag", "source": "holiday", "note": "1. Weihnachtstag"}
    dates = ["2026-12-21", "2026-12-22", "2026-12-23", "2026-12-25"]
    res = m.apply([{"type": "range_set", "kind": "urlaub", "dates": dates, "note": "Ostsee", "op_id": "r1"}])
    assert res[0]["ok"]
    assert [m.data["days"][d]["kind"] for d in dates] == ["urlaub", "urlaub", "urlaub", "feiertag"]  # 🎌 bleibt Feiertag
    assert m.data["days"]["2026-12-21"]["note"] == "Ostsee"
    assert m.apply([{"type": "range_set", "kind": "pauschal", "dates": dates}])[0]["ok"] is False
    assert m.apply([{"type": "range_set", "kind": "urlaub", "dates": [f"2027-01-{i:02d}" for i in range(1, 32)] + [f"2027-02-{i:02d}" for i in range(1, 29)] + ["2027-03-01", "2027-03-02", "2027-03-03", "2027-03-04"]}])[0]["ok"] is False
    # ✂️ geteilter Tag speichern + Prüfungen
    assert m.apply([{"type": "day_set", "date": "2026-11-03", "kind": "work", "start": "06:00", "end": "11:00", "start2": "13:00", "end2": "17:00"}])[0]["ok"]
    assert m.snapshot()["days"]["2026-11-03"]["hours"] == 9.0
    for bad in ({"start2": "10:00", "end2": "12:00"}, {"start2": "13:00"}, {"start2": "14:00", "end2": "13:00"}):
        r = m.apply([{"type": "day_set", "date": "2026-11-02", "kind": "work", "start": "06:00", "end": "11:00", **bad}])
        assert r[0]["ok"] is False, bad
    # ½ Urlaub mit gearbeiteter Hälfte, Kind krank als Sensor-Wert
    assert m.apply([{"type": "day_set", "date": "2026-11-02", "kind": "urlaub_halb", "start": "06:30", "end": "10:30"}])[0]["ok"]
    assert m.apply([{"type": "day_set", "date": "2026-11-02", "kind": "urlaub_halb", "start": "06:30"}])[0]["ok"] is False
    m.apply([{"type": "day_set", "date": "2026-11-04", "kind": "kind_krank"}])
    s = m.summary()
    assert s["child_sick_days"] == 1 and s["vacation_taken"] == 3.5  # 3 Tage Dezember + ½ im November
    with pytest.raises(HomeAssistantError):
        m._clean_setting("pause_rules", [{"from": "x"}])


class FakeCalAllDay(FakeCal):
    """📅 Pappkalender, der auch ganztägige Termine (Datum statt Uhrzeit) kann."""

    async def async_get_events(self, hass, start, end):
        return [e for e in self.events if start.date() <= mgr._day_of(e.start) < end.date()]


async def test_kalender_konflikt_und_feiertage_voraus(hass: HomeAssistant, monkeypatch) -> None:
    tz = dt_util.get_default_time_zone()
    cal, hol = FakeCalAllDay(), FakeCalAllDay()
    monkeypatch.setattr(mgr, "_cal_entity", lambda hass, eid: hol if eid == "calendar.feiertage" else cal)
    m = await _setup(hass)
    at = lambda iso, h: datetime.fromisoformat(f"{iso}T{h}").replace(tzinfo=tz)  # noqa: E731
    # Kalender: 02.11. „Urlaub“ (ganztägig), 03.11. „Arbeiten“
    cal.events = [SimpleNamespace(uid="a", recurrence_id=None, start=date(2026, 11, 2), end=date(2026, 11, 3), summary="Urlaub", description=None),
                  SimpleNamespace(uid="b", recurrence_id=None, start=at("2026-11-03", "06:30"), end=at("2026-11-03", "16:15"), summary="Arbeiten", description=None)]
    hol.events = [SimpleNamespace(uid="h", recurrence_id=None, start=date(2027, 5, 6), end=date(2027, 5, 7), summary="Christi Himmelfahrt", description=None)]
    m.apply([{"type": "set", "key": "calendar", "value": "calendar.test"}, {"type": "set", "key": "holiday_calendar", "value": "calendar.feiertage"}])
    m.apply([{"type": "day_set", "date": "2026-11-02", "kind": "work", "start": "06:30", "end": "16:15"},
             {"type": "day_set", "date": "2026-11-03", "kind": "urlaub"}])
    await m.async_sync()
    await hass.async_block_till_done()
    keys = {c["key"] for c in m.snapshot()["conflicts"]}
    assert keys == {"2026-11-02:urlaub:work", "2026-11-03:work:urlaub"}
    assert m.snapshot()["holidays"].get("2027-05-06") == "Christi Himmelfahrt"  # 🎌 auch weit voraus
    m.apply([{"type": "set", "key": "conflict_ok", "value": ["2026-11-02:urlaub:work", "quatsch"]}])
    assert m.settings["conflict_ok"] == ["2026-11-02:urlaub:work"]
    assert [c["key"] for c in m.conflicts()] == ["2026-11-03:work:urlaub"]
    # Tag korrigiert → Hinweis ist sofort weg (ohne neuen Abgleich)
    m.apply([{"type": "day_set", "date": "2026-11-03", "kind": "work", "start": "06:30", "end": "16:15"}])
    assert m.conflicts() == []


async def test_notiz_leiste(hass: HomeAssistant, monkeypatch):
    """📝 Notiz-Leiste: nur die Notiz ändern – beim Stempeln, an Kalender-Tagen (Zeiten kommen weiter vom Kalender)."""
    cal = FakeCal()
    monkeypatch.setattr(mgr, "_cal_entity", lambda hass, eid: cal)
    m = await _setup(hass)
    assert m.settings["note_ph_on"] is True and m.settings["note_ph"] == "Baustelle"
    # ⏱️ eingestempelt, Tag gibt's noch nicht → Notiz wartet am Stempel und kommt beim Gehen in den Tag
    base = dt_util.now().replace(hour=6, minute=30, second=0, microsecond=0)
    today = base.date().isoformat()
    m.apply([{"type": "stamp_in", "ts": base.timestamp() * 1000}])
    assert m.apply([{"type": "note_set", "date": today, "note": "Lünen - Fliesen"}])[0]["ok"]
    assert m.snapshot()["stamp"]["note"] == "Lünen - Fliesen"
    m.apply([{"type": "stamp_out", "ts": (base + timedelta(hours=8)).timestamp() * 1000}])
    assert m.data["days"][today]["note"] == "Lünen - Fliesen" and m.data["days"][today]["start"] == "06:30"
    # 🚫 Ohne Eintrag und ohne Stempel geht es nicht
    assert not m.apply([{"type": "note_set", "date": "2026-10-20", "note": "x"}])[0]["ok"]
    # 📅 Kalender-Tag: Notiz gehört dir, Zeiten kommen weiter aus dem Kalender
    tz = dt_util.get_default_time_zone()
    d0 = dt_util.now().date() - timedelta(days=2)
    a = datetime.combine(d0, datetime.min.time(), tz) + timedelta(hours=7)
    await cal.async_create_event(dtstart=a, dtend=a + timedelta(hours=8), summary="Arbeiten", description="Baustelle")
    m.apply([{"type": "set", "key": "calendar", "value": "calendar.test"}])
    await m.async_sync()
    assert m.data["days"][d0.isoformat()]["note"] == "Baustelle"
    m.apply([{"type": "note_set", "date": d0.isoformat(), "note": "Lünen - Pflaster"}])
    cal.events[0].end = a + timedelta(hours=9)  # Chef ändert die Zeit im Kalender
    await m.async_sync()
    e = m.data["days"][d0.isoformat()]
    assert e["source"] == "calendar" and e["end"] == "16:00" and e["note"] == "Lünen - Pflaster" and e["note_own"]
    # 🔤 Platzhalter einstellbar
    m.apply([{"type": "set", "key": "note_ph", "value": "Montage"}, {"type": "set", "key": "note_ph_on", "value": False}])
    assert m.settings["note_ph"] == "Montage" and m.settings["note_ph_on"] is False


async def test_summary_wird_gemerkt(hass: HomeAssistant, monkeypatch) -> None:
    """🐢 5 Sensoren × (Wert + Zusatz) = 10 Abfragen → trotzdem nur 1× rechnen; neuer Eintrag oder neuer Tag rechnet neu."""
    from custom_components.stundenzettel import manager as mgr

    m = await _setup(hass)
    calls = {"n": 0}
    orig = mgr.compute_months

    def zaehlen(*a, **k):
        calls["n"] += 1
        return orig(*a, **k)

    monkeypatch.setattr(mgr, "compute_months", zaehlen)
    m._sum_cache = None
    for _ in range(10):
        m.summary()
    assert calls["n"] == 1
    m.apply([{"type": "day_set", "date": m.today().isoformat(), "kind": "urlaub"}])
    s = m.summary()
    assert calls["n"] == 2 and s["vacation_taken"] >= 1
    s["vacation_taken"] = 999  # eine Kopie – das Gemerkte bleibt heil
    assert m.summary()["vacation_taken"] != 999
    monkeypatch.setattr(m, "today", lambda: date(2099, 1, 1))
    m.summary()
    assert calls["n"] == 3


async def test_abgleich_meldet_nur_einmal(hass: HomeAssistant, monkeypatch) -> None:
    """🐢 Speichert der 15-Minuten-Abgleich schon (= meldet), meldet _tick nicht noch ein zweites Mal."""
    m = await _setup(hass)
    hits = []
    m.add_listener(lambda: hits.append(1))

    async def sync_mit_speichern():
        m._save()

    async def sync_ohne():
        return None

    monkeypatch.setattr(m, "async_sync", sync_mit_speichern)
    await m._tick()
    assert len(hits) == 1
    monkeypatch.setattr(m, "async_sync", sync_ohne)
    await m._tick()
    assert len(hits) == 2


# ---------------------------------------------------------------- 🧪 1.0.4: mehr Tests für Speichern, Dienste und WebSocket


async def test_tag_abschliessen(hass: HomeAssistant) -> None:
    """✅ „Tag abschließen“: nur ein echtes Datum wird gemerkt, leer = wieder offen, Sicherung nimmt es mit."""
    m = await _setup(hass)
    assert m.snapshot()["settings"]["day_closed"] == ""
    assert m.apply([{"type": "set", "key": "day_closed", "value": "2026-12-03"}])[0]["ok"]
    assert m.snapshot()["settings"]["day_closed"] == "2026-12-03"
    m.apply([{"type": "set", "key": "day_closed", "value": "quatsch<script>"}])
    assert m.settings["day_closed"] == ""  # kein Datum → einfach wieder offen
    m.apply([{"type": "set", "key": "day_closed", "value": "2026-12-04"}])
    m.restore(m.backup())
    assert m.settings["day_closed"] == "2026-12-04"
    m.apply([{"type": "set", "key": "day_closed", "value": ""}])
    assert m.settings["day_closed"] == ""


async def test_doppelte_aenderung_zaehlt_nur_einmal(hass: HomeAssistant) -> None:
    """📮 Postausgang schickt nach einem Funkloch doppelt – dieselbe op_id wird nur einmal ausgeführt."""
    m = await _setup(hass)
    op = {"op_id": "abc-1", "type": "day_set", "date": "2026-11-02", "kind": "work", "start": "06:30", "end": "16:15"}
    assert m.apply([op])[0] == {"op_id": "abc-1", "ok": True}
    m.apply([{"type": "day_delete", "date": "2026-11-02"}])
    again = m.apply([op])[0]
    assert again["dup"] is True and "2026-11-02" not in m.data["days"]


async def test_falsche_aenderungen_werden_abgelehnt(hass: HomeAssistant) -> None:
    """🚫 Kaputte Änderungen kommen mit Fehlertext zurück, der Rest im selben Paket klappt trotzdem."""
    m = await _setup(hass)
    res = m.apply([
        {"type": "set", "key": "gibts_nicht", "value": 1},
        {"type": "day_set", "date": "2026-13-45", "kind": "work", "start": "06:30", "end": "16:15"},
        {"type": "day_set", "date": "2026-11-02", "kind": "work", "start": "06:30"},
        {"type": "note_set", "date": "2026-11-09", "note": "kein Tag da"},
        {"type": "month_set", "month": "11/2026", "adjust": 1},
        {"type": "set", "key": "paid_hours", "value": 99999},
        {"type": "day_set", "date": "2026-11-03", "kind": "urlaub"},
    ])
    assert [r["ok"] for r in res] == [False, False, False, False, False, False, True]
    assert all(r.get("error") for r in res[:-1])
    assert "2026-11-03" in m.data["days"] and m.settings["paid_hours"] == DEFAULT_SETTINGS["paid_hours"]


async def test_tag_loeschen_und_notiz(hass: HomeAssistant) -> None:
    """📝 Notiz ändern lässt Uhrzeiten in Ruhe, leer = Notiz weg, Löschen nimmt den Tag raus."""
    m = await _setup(hass)
    m.apply([{"type": "day_set", "date": "2026-11-02", "kind": "work", "start": "06:30", "end": "16:15", "note": "alt"}])
    m.apply([{"type": "note_set", "date": "2026-11-02", "note": "Musterstadt - Terrasse"}])
    e = m.data["days"]["2026-11-02"]
    assert (e["start"], e["end"], e["note"]) == ("06:30", "16:15", "Musterstadt - Terrasse")
    m.apply([{"type": "note_set", "date": "2026-11-02", "note": "   "}])
    assert "note" not in m.data["days"]["2026-11-02"]
    m.apply([{"type": "day_delete", "date": "2026-11-02"}])
    assert "2026-11-02" not in m.data["days"]


async def test_monat_werte_setzen_und_entfernen(hass: HomeAssistant) -> None:
    """💶 Monat: Ü.-Alt, Korrektur und Notiz setzen – None/leer entfernt sie wieder."""
    m = await _setup(hass)
    m.apply([{"type": "month_set", "month": "2026-10", "alt": "12,5", "adjust": -2, "note": "Lohn kam spät"}])
    meta = m.data["months"]["2026-10"]
    assert meta["alt"] == 12.5 and meta["adjust"] == -2 and meta["note"] == "Lohn kam spät"
    m.apply([{"type": "month_set", "month": "2026-10", "alt": None, "note": ""}])
    meta = m.data["months"]["2026-10"]
    assert "alt" not in meta and "note" not in meta and meta["adjust"] == -2


async def test_dienste_kommen_gehen_tag_abrufen(hass: HomeAssistant) -> None:
    """🛠️ Die Dienste kommen, gehen, tag_eintragen und daten_abrufen."""
    m = await _setup(hass)
    await hass.services.async_call(DOMAIN, "kommen", {}, blocking=True)
    assert m.data["stamp"] is not None
    await hass.services.async_call(DOMAIN, "gehen", {}, blocking=True)
    assert m.data["stamp"] is None
    await hass.services.async_call(DOMAIN, "tag_eintragen", {"datum": "2026-11-02", "von": "06:30", "bis": "16:15", "notiz": "Beispiel"}, blocking=True)
    e = m.data["days"]["2026-11-02"]
    assert (e["kind"], e["start"], e["end"], e["note"]) == ("work", "06:30", "16:15", "Beispiel")
    await hass.services.async_call(DOMAIN, "tag_eintragen", {"datum": "2026-11-03", "art": "pauschal", "betrag": 40}, blocking=True)
    assert m.data["days"]["2026-11-03"]["amount"] == 40
    res = await hass.services.async_call(DOMAIN, "daten_abrufen", {}, blocking=True, return_response=True)
    assert "zusammenfassung" in res and isinstance(res["monate"], list) and len(res["monate"]) <= 13
    import voluptuous as vol
    from homeassistant.exceptions import HomeAssistantError
    with pytest.raises((vol.Invalid, HomeAssistantError)):  # unbekannte Art → klarer Fehler statt stillem Unsinn
        await hass.services.async_call(DOMAIN, "tag_eintragen", {"datum": "2026-10-01", "art": "quatsch"}, blocking=True)
    assert "2026-10-01" not in m.data["days"]


async def test_websocket_sicherung_und_zuruecksetzen(hass: HomeAssistant, hass_ws_client) -> None:
    """💾 WebSocket: Sicherung holen, alles zurücksetzen, Sicherung wieder einspielen."""
    m = await _setup(hass)
    m.apply([{"type": "day_set", "date": "2026-11-02", "kind": "urlaub"}, {"type": "set", "key": "paid_hours", "value": 160}])
    client = await hass_ws_client(hass)
    await client.send_json({"id": 1, "type": "stundenzettel/backup"})
    backup = (await client.receive_json())["result"]
    assert backup["kind"] == "stundenzettel-sicherung" and "2026-11-02" in backup["days"]
    await client.send_json({"id": 2, "type": "stundenzettel/factory_reset"})
    assert (await client.receive_json())["success"]
    assert not m.data["days"] and m.settings["paid_hours"] == DEFAULT_SETTINGS["paid_hours"]
    await client.send_json({"id": 3, "type": "stundenzettel/restore", "data": backup})
    assert (await client.receive_json())["success"]
    assert "2026-11-02" in m.data["days"] and m.settings["paid_hours"] == 160
    await client.send_json({"id": 4, "type": "stundenzettel/restore", "data": {"quatsch": 1}})
    msg = await client.receive_json()
    assert not msg["success"] and msg["error"]["code"] == "restore_failed"


async def test_websocket_apply_und_abo(hass: HomeAssistant, hass_ws_client) -> None:
    """📡 WebSocket: Abo liefert den Stand, apply meldet pro Änderung ok/Fehler."""
    m = await _setup(hass)
    client = await hass_ws_client(hass)
    await client.send_json({"id": 1, "type": "stundenzettel/subscribe"})
    first = await client.receive_json()
    assert first["success"]
    await client.send_json({"id": 2, "type": "stundenzettel/apply", "ops": [
        {"op_id": "x1", "type": "day_set", "date": "2026-11-02", "kind": "krank"},
        {"op_id": "x2", "type": "set", "key": "gibts_nicht", "value": 1},
    ]})
    msg = await client.receive_json()
    while msg.get("id") != 2 or msg.get("type") != "result":
        msg = await client.receive_json()
    res = msg["result"]["results"]
    assert [r["ok"] for r in res] == [True, False] and m.data["days"]["2026-11-02"]["kind"] == "krank"


async def test_naechster_arbeitsbeginn_und_feierabend(hass: HomeAssistant, monkeypatch, freezer) -> None:
    """🔮 Sensoren „Nächster Arbeitsbeginn“ + „Feierabend geplant“: Eintrag → Kalender → Wochenplan, Urlaub/Feiertag überspringen."""
    cal = FakeCalAllDay()
    monkeypatch.setattr(mgr, "_cal_entity", lambda hass, eid: cal)
    tz = dt_util.get_default_time_zone()
    m = await _setup(hass)  # Mi 04.11.2026, 12:00 – Wochenplan Mo–Do 06:30–16:15, Fr 06:30–12:00
    nxt, fei = "sensor.stundenzettel_naechster_arbeitsbeginn", "sensor.stundenzettel_feierabend_geplant"
    await hass.async_block_till_done()
    # Heute (Mi) läuft schon → nächster Beginn morgen früh laut Wochenplan, Feierabend heute 16:15
    st = hass.states.get(nxt)
    assert dt_util.parse_datetime(st.state) == datetime(2026, 11, 5, 6, 30, tzinfo=tz)
    assert st.attributes["quelle"] == "plan" and st.attributes["in_tagen"] == 1 and st.attributes["ende"] == "16:15"
    st = hass.states.get(fei)
    assert dt_util.parse_datetime(st.state) == datetime(2026, 11, 4, 16, 15, tzinfo=tz) and st.attributes["arbeitstag"]
    # 🏖️ Do Urlaub, Fr Feiertag (Feiertags-Kalender) → Mo 09.11.; Termin „Arbeiten“ am Mo (weit weg) gewinnt gegen den Plan
    m.apply([{"type": "day_set", "date": "2026-11-05", "kind": "urlaub"}])
    a = datetime(2026, 11, 9, 7, 0, tzinfo=tz)
    await cal.async_create_event(dtstart=a, dtend=a + timedelta(hours=8), summary="Arbeiten", description="Lünen")
    m.apply([{"type": "set", "key": "calendar", "value": "calendar.test"}])
    await m.async_sync()
    m.holidays = {"2026-11-06": "Testfeiertag"}  # 🎌 wie aus dem Feiertags-Kalender
    assert "2026-11-09" not in m.data["days"]  # 🔮 nur angeschaut, nicht in die Liste geschrieben
    n = m.next_work()
    assert n["date"] == "2026-11-09" and n["start"] == "07:00" and n["source"] == "kalender" and n["note"] == "Lünen"
    # 🤒 Urlaub im Kalender am Mo → dann Di laut Plan
    await cal.async_create_event(dtstart=date(2026, 11, 9), dtend=date(2026, 11, 10), summary="Urlaub")
    await m.async_sync()
    m.holidays = {"2026-11-06": "Testfeiertag"}
    assert m.next_work()["date"] == "2026-11-10"
    # ✍️ Heute ein Eintrag von Hand mit späterem Beginn → der zählt (heute, 0 Tage)
    m.apply([{"type": "day_set", "date": "2026-11-04", "kind": "work", "start": "13:00", "end": "18:30"}])
    assert m.next_work()["date"] == "2026-11-04" and m.end_today()["end"] == "18:30" and m.end_today()["source"] == "eintrag"
    # ⏱️ Eingestempelt → heute fängt nichts mehr an
    m.apply([{"type": "day_delete", "date": "2026-11-04"}])
    m.apply([{"type": "stamp_in"}])
    assert m.next_work()["date"] == "2026-11-10"
    assert m.end_today()["stamped_in"] is True
    # 🛋️ Frei heute → kein Feierabend
    m.apply([{"type": "stamp_out"}])
    m.apply([{"type": "day_set", "date": "2026-11-04", "kind": "frei"}])
    assert m.end_today() is None
    # ⏰ Uhr läuft weiter → Sensor rückt von alleine nach (jede Minute)
    m.apply([{"type": "day_delete", "date": "2026-11-04"}])
    m.apply([{"type": "day_set", "date": "2026-11-10", "kind": "frei"}])
    freezer.move_to(datetime(2026, 11, 10, 9, 0, tzinfo=tz))
    async_fire_time_changed(hass, dt_util.utcnow() + timedelta(minutes=2))
    await hass.async_block_till_done()
    assert dt_util.parse_datetime(hass.states.get(nxt).state) == datetime(2026, 11, 11, 6, 30, tzinfo=tz)
    assert hass.states.get(fei).state == "unknown" and hass.states.get(fei).attributes["arbeitstag"] is False


async def test_stempel_waechter(hass: HomeAssistant, freezer) -> None:
    """⏰ Stempel-Wächter: Sensor „Stempel vergessen“ geht nach 12 Std. an (einstellbar, 0 = aus), auch über Mitternacht."""
    tz = dt_util.get_default_time_zone()
    m = await _setup(hass)  # Mi 04.11.2026, 12:00
    ent = "binary_sensor.stundenzettel_stempel_vergessen"
    await hass.async_block_till_done()
    assert hass.states.get(ent).state == "off" and m.settings["stamp_warn"] == 12
    m.apply([{"type": "stamp_in"}])
    assert m.stamp_overdue() is None  # gerade erst rein
    freezer.move_to(datetime(2026, 11, 5, 0, 30, tzinfo=tz))  # 12,5 Std. später – Gehen vergessen
    async_fire_time_changed(hass, dt_util.utcnow() + timedelta(minutes=2))
    await hass.async_block_till_done()
    st = hass.states.get(ent)
    assert st.state == "on" and st.attributes["datum"] == "2026-11-04" and st.attributes["seit"] == "12:00" and st.attributes["stunden"] >= 12
    m.apply([{"type": "set", "key": "stamp_warn", "value": 0}])  # 0 = Wächter aus
    assert m.stamp_overdue() is None
    m.apply([{"type": "set", "key": "stamp_warn", "value": "14,5"}])
    assert m.settings["stamp_warn"] == 14.5 and m.stamp_overdue() is None
    m.apply([{"type": "set", "key": "stamp_warn", "value": 12}, {"type": "stamp_out"}])
    assert m.stamp_overdue() is None and not m.data["stamp"]
    m.apply([{"type": "set", "key": "arbzg", "value": False}])
    assert m.settings["arbzg"] is False
