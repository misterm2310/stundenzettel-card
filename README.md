<img src="docs/icon.png" width="96" align="right" alt="Icon">

# ⏱️ Stundenzettel für Home Assistant

🇬🇧 **English?** → [README in English](README.en.md)

**Schluss mit dem Stundenzettel von Hand.** Die Karte holt sich deine Arbeitszeit aus dem Kalender (oder du stempelst per Knopf bzw. automatisch per Handy), zieht die Pause ab und führt dein **Überstunden-Konto** – genau wie der alte Papier-Zettel: Summe, Bezahlt, Ü.-Alt, Ü.-Gesamt.

Ein Klick öffnet es direkt in deinem Home Assistant: [![In HACS öffnen](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=misterm2310&repository=stundenzettel-card&category=integration) [![Integration hinzufügen](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=stundenzettel) [![Downloads](https://img.shields.io/github/downloads/misterm2310/stundenzettel-card/total?label=Downloads)](https://github.com/misterm2310/stundenzettel-card/releases)

![Vorschau – Stundenzettel (nur ausgedachte Zeiten)](docs/screenshot.png)

> 🔒 **Deine Zeiten bleiben bei dir.** Alles liegt nur in deinem Home Assistant. Keine Cloud, kein fremder Server. In diesem Repo stehen nur ausgedachte Beispieldaten.

> 🧪 **Ganz neu (Version 0.2).** Läuft im Test, ist aber noch frisch – Rückmeldungen sind willkommen.

---

## ✨ Was kann das Ding?

- ⏱️ **Heute auf einen Blick**: oben groß die Stunden von heute (beim Stempeln läuft die Zeit mit), darunter Stunden im Monat und Überstunden-Konto.
- 📅 **Aus dem Kalender**: Termin „Arbeiten“ mit Anfang und Ende? Wird alle 15 Minuten übernommen – inklusive Notiz (z. B. Baustelle) und „(+0,50 h Pause)“.
- 📤 **Oder andersrum**: Die Karte ist die Chefin und schreibt deine Zeiten in den Termin. Krank oder Urlaub → der Arbeits-Termin verschwindet. Fehlt ein Termin, legt die Karte ihn wieder an; „Alle Tage in den Kalender schreiben“ holt ganze Zeiträume nach. (Google kann über Home Assistant nicht ändern – die Karte löscht dann und legt neu an.)
- ⏱️ **Kommen & Gehen** als zwei Felder oben unter Heute (antippen, Uhrzeit ändern, fertig), ⏱️ „jetzt“ zum Stempeln – oder **automatisch**, wenn dein Handy in die Zone „Arbeit“ kommt bzw. sie verlässt. Zeiten auf 5 oder 15 Minuten runden.
- ⚖️ **Überstunden-Konto** wie auf Papier: Summe − Bezahlt = Plus/Minus, Ü.-Alt + Plus/Minus = Ü.-Gesamt. Im laufenden Monat fair: **Soll nur bis heute**. 💶 **Ü.-Alt laut Lohnabrechnung** pro Monat eintragen – die Karte rechnet mit der Zahl vom Chef weiter und zeigt die Abweichung.
- 🏖️ **Arbeit, Urlaub, Krank, Feiertag, Frei, Pauschal** (z. B. Samstag für feste Euro – zählt nicht zu den Stunden). Resturlaub und Kranktage pro Jahr. Unter Urlaub gibt's **Ganzer Tag | ½ Tag** (½ zählt die Hälfte plus was du an dem Tag noch gearbeitet hast), unter Krank **Ich | Kind** – Kind krank wird getrennt gezählt, fürs Kinderkrankengeld.
- 📆 **Mehrere Tage auf einmal**: im Tag bei Urlaub, Krank oder Frei einfach **„Bis“** wählen (z. B. „bis Freitag“) und einmal speichern – oder „Urlaub 3.–14.“ über den Urlaubsplaner. Wochenenden, freie Tage und Feiertage werden übersprungen.
- 🏝️ **Urlaubs-Countdown** in Heute: „noch 12 Arbeitstage bis Urlaub (ab Mo 07.12.)“ – zählt ab morgen nur echte Arbeitstage (ohne Wochenende, Feiertage, Frei, Krank). Kein Urlaub eingetragen → die Zeile bleibt weg.
- 🗓️ **Urlaubsplaner mit Brückentagen** (im Tag unter Urlaub → „Urlaub planen“ oder Heute → 📆 Mehrere Tage): „Nimmst du 2.–5., bleiben 12 Tage“ (über Silvester für beide Jahre) – dazu Tipps, wo 1 Urlaubstag 4 Tage frei bringt, aus deinem Feiertags-Kalender.
- ✂️ **Geteilter Tag**: zwei Zeitblöcke an einem Tag (z. B. 6–11 und 13–17, dazwischen Arzt) – die Lücke zählt schon als Pause.
- 🔍 **Notizen-Suche** über alle Tage: „Wann war ich in Lünen?“ – Treffer antippen springt zum Tag.
- ⚠️ **Kalender-Konflikt**: Steht im Kalender Urlaub/Krank, aber du hast gestempelt (oder „Arbeiten“ im Kalender, bei dir Urlaub), sagt die Karte unter Heute Bescheid – „Ansehen“ oder „Passt so“.
- ☕ **Pausen-Regeln** nach Dauer (Standard: mehr als 0 Std. → 0,25 · mehr als 6 Std. → 0,50) **oder nach Uhrzeit beim Gehen** (z. B. bis 12 Uhr 0,25 · danach 0,50) – einzelne Tage auch anders.
- 💶 **Bezahlte Stunden** pro Monat, **früher anders** (z. B. bis Dezember 2019: 160) und **Korrekturen** (ausgezahlt, geschenkt).
- 🎌 **Feiertage automatisch** aus einem Feiertags-Kalender (z. B. Integration „Feiertage“ für dein Bundesland).
- 🥪 **„8 Stunden und →“**: zählt die langen Tage (ohne Pause gerechnet).
- 📊 **Statistik**: Überstunden-Kurve, Stunden pro Monat mit Soll-Linie, 🟩 Jahres-Kacheln (jeder Tag ein Kästchen, je dunkler, desto länger – antippen springt zum Tag), Wochentage, 📍 Orte & Tätigkeiten, Urlaub & Krank pro Jahr, Rekorde – für ein Jahr oder alle Jahre. 🟣 Im Look der Einkaufsliste: oben Reiter-Pillen (Konto, Monate, Kacheln, Wochentage, Orte, Urlaub & Krank, Rekorde), das Jahr per Ausklappliste, dünne Balken-Ranglisten.
- 📍 **Orte & Tätigkeiten** (in der Statistik): Wie oft warst du wo, und was hast du gemacht? Diesen Monat, dieses Jahr und insgesamt nebeneinander, z. B. „Lünen · 3× · 14× · 52×“. Kommt aus deinen Notizen „Ort - Tätigkeit“ (wie die Notiz-Leiste), jeder Eintrag zählt – zweimal Lünen am Tag = 2×.
- 📅 **Wochen-Balken** in Heute: „Diese Woche 31,50 von 42,25 Std.“ – das Soll kommt aus deinem normalen Tag (⚙️), Feiertage ohne Eintrag zählen nicht mit.
- ⏰ **Stempel-Wächter**: Bist du länger als 12 Std. eingestempelt (z. B. Gehen vergessen), fragt die Karte unter Heute **„Noch da?“** – mit der Uhrzeit aus deinem normalen Tag als Vorschlag. **Gehen eintragen** speichert den Tag mit der richtigen Uhrzeit (statt 23:59 um Mitternacht), **Bin noch da** lässt dich in Ruhe. Grenze unter ⚙️ → Stempeln per Handy (0 = aus), dazu ein Sensor für eigene Automationen.
- ⚖️ **Arbeitszeitgesetz-Hinweise**: Mehr als 10 Std. am Tag oder weniger als 11 Std. Ruhe bis zum nächsten Kommen? Dann steht am Tag ein kleiner ⚖️-Hinweis. Die Karte rechnet nichts um. Abschaltbar unter ⚙️ → Bezahlte Stunden & Konto.
- 📄 **Zettel vom Chef vergleichen**: im Monat die „Zeitsaldenliste“ als PDF wählen – wo seine Stunden anders sind, stehen sie links neben deinen (grün = Chef hat mehr, rot = weniger), dazu sein Saldo. „Saldo Vormonat“ geht mit einem Tipp als Ü.-Alt rein. Geht nur mit diesem Zettel-Typ (PDF vom Computer, keine Fotos).
- 🩺 **Gesundheit** (⚙️): **Alles ok?** sucht nach Dingen, die nicht zusammenpassen (Kalender oder Zone weg, Stempeln halb eingerichtet, fehlende Arbeitstage der letzten 2 Wochen, Fehler, wartende Änderungen) – jeder Fund mit „so reparierst du's“. Dazu **Fehler-Protokoll** und **Ressourcen** (wie viel Platz der Stundenzettel braucht).
- ⓘ **Hilfe zum Antippen**: In ⚙️ steht neben den Feldern ein kleines ⓘ statt langer Texte.
- 📥 **Alten Zettel übernehmen**: einfach aus Google Tabellen/Excel/PDF kopieren und einfügen. Aus Tabellen kommen auch die **Monatswerte** mit (Summe, Ü.-Alt, Ü.-Gesamt, 8 Stunden und →) – jeder alte Monat sieht aus wie auf dem Zettel. Sonst **„Konto stellen“** auf den Stand vom Zettel.
- 📤 **Drucken & Teilen** für Monat und Jahr: als **PDF** (WhatsApp, Mail, iPhone-Druck), drucken oder als Text – unten mit ✍️ **Unterschrift-Linien** für dich und den Chef, 📄 **CSV**, 💾 **Sicherung**, 📜 **Verlauf**, 📌 **Seitenleiste**.
- 📱 **Offline-App** fürs Handy: stempeln und Tage eintragen auch **ohne Netz** (z. B. im Keller der Baustelle) – wird nachgeschickt, die Uhrzeit vom Knopfdruck bleibt. Kurzbefehle „Kommen“ und „Gehen“ am App-Symbol, Fingerabdruck-Sperre.
- ✅ **Tag abschließen**: Feierabend und alles eingetragen? In Heute neben „Eintrag für heute“ auf **✅ Tag abschließen** tippen – Kommen/Gehen und die Notiz-Leiste verschwinden, nur der Eintrag bleibt stehen. Gilt nur für diesen einen Tag (morgen ist alles wieder da) und auf allen Geräten; **🔓 Wieder öffnen** holt alles zurück.
- 📅 **Tage blättern** in Heute: ‹ › oben in der Stunden-Kachel oder wischen.
- 📝 **Notiz-Leiste**: An Arbeitstagen stehen unter Heute direkt unter Kommen/Gehen deine 6 häufigsten Orte und 6 Tätigkeiten als Knöpfe (lernt aus deinen Notizen) – **1 Tipp, schon steht es in der Notiz**, auch beim Stempeln und ohne Netz, mit ↩️ Rückgängig. Jeder Ort kommt in eine neue Zeile. Steht nur „Baustelle“ aus dem Kalender drin, wird es durch den Ort ersetzt (Wort einstellbar unter ⚙️ → Notizen); die Uhrzeiten aus dem Kalender bleiben. Im Tag-Formular gibt's dieselben Knöpfe (nur bei Arbeit). 📍 **Ort vom Handy**: In ⚙️ → Stempeln per Handy den Sensor „… Geocoded location“ deiner HA-App wählen – dann steht der Ort, an dem du gerade bist (z. B. Lünen), vorne und ist schon vorgewählt. 🕘 **Letzter Ort**: Gleich daneben steht der Ort, an dem du davor warst (z. B. 📍 Altenberge, 🕘 Wettringen). Fährst du weiter nach Steinfurt, wird Steinfurt 📍 und Altenberge rückt auf 🕘. Home Assistant merkt sich das – auf allen Geräten gleich, auch offline und nach einem Neustart.
- 🔮 **Für Automationen**: Sensoren **„Nächster Arbeitsbeginn“** und **„Feierabend geplant“** – zuerst aus deinen Einträgen, dann aus dem Kalender („Arbeiten“, bis 14 Tage voraus), sonst aus dem normalen Tag unter ⚙️. Urlaub, Krank, Frei und Feiertage werden übersprungen. So klingelt der Wecker nur an Arbeitstagen.
- 👥 **Mehrere Stundenzettel**: Für eine zweite Person mit eigener Firma die Integration einfach nochmal hinzufügen (eigener Name) – eigene Zettel, eigene PIN, eigene Sensoren. Im Karten-Editor wählst du, welchen Stundenzettel die Karte zeigt.
- 🔒 **PIN-Sperre** für ⚙️, fürs Ändern im Monat und älterer Tage (Heute und gestern gehen frei) oder die ganze Karte – prüft auch ohne Netz, sperrt nach 10 Minuten wieder.
- 🌍 **Deutsch und Englisch** (automatisch wie dein Home Assistant).
- ⏰ **Maskottchen**: ein kleiner Wecker mit Laune und Jahreszeiten-Kostüm (Standard aus).
- 🙈 **Überstunden verschleiern**, ↩️ **Rückgängig** nach dem Löschen, 🧘 **Ruhiger Modus**, Reiter ausblenden.

---

## 📦 Installation

Installation über HACS (ab Home Assistant 2026.11: Einstellungen > Marketplace).

1. **HACS** öffnen, oben rechts **⋮ → Benutzerdefinierte Repositories**, `https://github.com/misterm2310/stundenzettel-card` eintragen, Typ **Integration**, **Hinzufügen**.
2. Nach **Stundenzettel** suchen, **Herunterladen**, danach **Home Assistant neu starten**.
3. **Einstellungen → Geräte & Dienste → Integration hinzufügen → Stundenzettel** → Absenden. 🎉
4. Dashboard → **Bearbeiten → Karte hinzufügen → Stundenzettel**.

```yaml
type: custom:stundenzettel-card
```

> 🙌 Eine Ressource musst du **nicht** von Hand eintragen, das macht die Integration selbst.

<details><summary>Optionen der Karte – <i>aufklappen</i></summary>

| Schlüssel | Standard | Was |
|---|---|---|
| `title` | `Stundenzettel` | Überschrift (nur wenn anders als „Stundenzettel“) |
| `language` | automatisch | `de` oder `en` – sonst wie dein Home Assistant |

Alles andere stellst du direkt in der Karte unter ⚙️ ein.
</details>

<details><summary>📱 Offline-App – <i>aufklappen</i></summary>

1. In der Karte ⚙️ → **App & Info → Offline-App** → Adresse kopieren (braucht eine **https**-Adresse, z. B. Nabu Casa).
2. Auf dem Handy im **Browser** öffnen (nicht in der HA-App), einmal mit deinem Home-Assistant-Benutzer anmelden.
3. Browser-Menü → **„Zum Startbildschirm hinzufügen“**. Fertig – eigenes Symbol.

Ohne Netz zeigt die App den letzten Stand. Stempeln und Tage eintragen landen im **Postausgang** („⏳ 1 wartet“) und gehen raus, sobald wieder Netz da ist – auf **Android (Chrome)** sogar, wenn die App schon zu ist: Das Handy schickt im Hintergrund nach, beim nächsten Öffnen steht „✅ … im Hintergrund nachgeschickt“ (iPhone: beim nächsten Öffnen). **Abmelden** löscht nur die Kopie im Handy, in Home Assistant bleibt alles.
</details>

<details><summary>🔒 PIN vergessen? – <i>aufklappen</i></summary>

Ein Admin geht auf **Einstellungen → Geräte & Dienste → Stundenzettel → Konfigurieren** und hakt **„PIN zurücksetzen“** an. Die PIN liegt nur als Prüfsumme in Home Assistant.
</details>

<details><summary>Ohne HACS (von Hand)</summary>

Den Ordner `custom_components/stundenzettel` nach `/config/custom_components/stundenzettel` kopieren und Home Assistant neu starten. Dann weiter mit Schritt 3.
</details>

---

## 👆 So wird's benutzt

<details><summary>Erster Start – <i>aufklappen</i></summary>

1. ⚙️ → **Kalender**: deinen Kalender wählen, in dem jeden Arbeitstag ein Termin **„Arbeiten“** steht (der Name ist einstellbar).
2. ⚙️ → **Bezahlte Stunden & Konto**: wie viele Stunden pro Monat bezahlt werden (Standard 175).
3. ⚙️ → **Normaler Tag**: deine üblichen Zeiten pro Wochentag (für den Knopf „📋 Normaler Tag“ und das Soll bis heute).
4. Optional: ⚙️ → **Stempeln per Handy** (Person + Zone) und ⚙️ → **Import** für den alten Zettel.

Alles Weitere steht in der Karte unter **📖 Anleitung** (mit Suche).
</details>

<details><summary>🧮 So wird gerechnet – <i>aufklappen</i></summary>

- Arbeitstag: (Ende − Anfang) − Pause. Beispiel: 6:30–16:15 = 9,75 Std. da → mehr als 6 → 0,50 Pause → **9,25 Std.**
- Geteilter Tag: beide Blöcke zusammen. Die Lücke dazwischen ist schon Pause – die Pausen-Regel zieht nur noch ab, was fehlt. Beispiel: 6–11 + 13–17 = **9,00 Std.**
- Urlaub, Krank, Kind krank, Feiertag: zählen je **8 Std.** (einstellbar). ½ Urlaub = **4 Std.** + gearbeitete Zeit und ½ Urlaubstag. Frei = 0. Pauschal zählt gar nicht.
- Monat: **Summe − Bezahlt = Plus/Minus**. **Ü.-Alt + Plus/Minus + Korrektur = Ü.-Gesamt**. Steht beim Monat ein **Ü.-Alt laut Lohnabrechnung**, nimmt die Karte diese Zahl statt des eigenen Vormonats-Stands.
- Laufender Monat: Das Soll zählt nur für die Arbeitstage bis heute → **„Konto heute“**.
- Monate ganz ohne Einträge zählen nicht mit (sonst gäbe es für Lücken riesige Minusstunden).
- ✋ Was du in der Karte änderst, fasst der Kalender nie wieder an.
</details>

---

## 🤖 Für Automationen

<details><summary>Sensoren und Aktionen – <i>aufklappen</i></summary>

| Entität | Was |
|---|---|
| `sensor.stundenzettel_ueberstunden` | Überstunden-Konto heute (Attribut: Stand Vormonat) |
| `sensor.stundenzettel_stunden_diesen_monat` | Stunden im laufenden Monat (Attribut: bezahlt) |
| `sensor.stundenzettel_resturlaub` | Resturlaub dieses Jahr (Attribut: genommen) |
| `sensor.stundenzettel_kranktage_dieses_jahr` | Kranktage dieses Jahr |
| `sensor.stundenzettel_kind_krank_dieses_jahr` | Tage „Kind krank“ dieses Jahr (fürs Kinderkrankengeld) |
| `sensor.stundenzettel_naechster_arbeitsbeginn` | 🔮 Datum + Uhrzeit, wann die Arbeit das nächste Mal anfängt (heute später, morgen, nach dem Wochenende). Attribute: `datum`, `beginn`, `ende`, `quelle` (eintrag / kalender / plan), `notiz`, `in_tagen` (0 = heute, 1 = morgen) |
| `sensor.stundenzettel_feierabend_geplant` | 🏁 Datum + Uhrzeit, wann heute Schluss ist (eingestempelt ohne Eintrag: Ende laut normalem Tag). Kein Arbeitstag heute = „unbekannt“. Attribute: `arbeitstag`, `beginn`, `quelle`, `eingestempelt`, `vorbei` |
| `binary_sensor.stundenzettel_eingestempelt` | an, solange du eingestempelt bist |
| `binary_sensor.stundenzettel_stempel_vergessen` | ⏰ an, wenn du länger eingestempelt bist als unter ⚙️ eingestellt (Standard 12 Std.) – Attribute: seit, datum, stunden, grenze |

Aktionen: `stundenzettel.kommen`, `stundenzettel.gehen`, `stundenzettel.tag_eintragen` (Datum, Art, von, bis, Pause, Notiz …), `stundenzettel.abgleichen`, `stundenzettel.daten_abrufen` (gibt Konto und Monate als Antwort zurück).

👥 **Zweiter Stundenzettel?** Seine Sensoren heißen nach seinem Namen, z. B. `sensor.stundenzettel_erika_ueberstunden`. In jeder Aktion wählst du im Feld **Stundenzettel**, welcher gemeint ist (leer = der erste).

Beispiel: Erinnerung, wenn du um 18 Uhr noch eingestempelt bist.

```yaml
alias: Stundenzettel – Ausstempeln vergessen?
description: Erinnert um 18 Uhr, wenn du noch eingestempelt bist.
triggers:
  - trigger: time
    at: "18:00:00"
conditions:
  - condition: state
    entity_id: input_boolean.schalter_wartung
    state: "off"
  - condition: state
    entity_id: binary_sensor.stundenzettel_eingestempelt
    state: "on"
actions:
  - action: notify.notify
    continue_on_error: true
    data:
      message: "⏱️ Du bist noch eingestempelt – Feierabend vergessen?"
```

Beispiel: Handy-Nachricht, wenn der Stempel-Wächter anschlägt (Gehen vergessen).

```yaml
alias: Stundenzettel – Stempel vergessen
description: Schickt eine Nachricht, wenn du schon zu lange eingestempelt bist (Grenze unter ⚙️ → Stempeln per Handy).
triggers:
  - trigger: state
    entity_id: binary_sensor.stundenzettel_stempel_vergessen
    to: "on"
conditions:
  - condition: state
    entity_id: input_boolean.schalter_wartung
    state: "off"
actions:
  - action: notify.notify
    continue_on_error: true
    data:
      message: "⏰ Du bist seit {{ state_attr('binary_sensor.stundenzettel_stempel_vergessen', 'seit') }} Uhr eingestempelt – Gehen vergessen?"
```

Beispiel: Heizung 30 Minuten vor Feierabend hochdrehen (nur an Arbeitstagen).

```yaml
alias: Stundenzettel – Vor Feierabend heizen
description: Dreht die Heizung 30 Minuten vor dem geplanten Feierabend hoch – nur an Tagen, an denen du arbeitest.
triggers:
  - trigger: time
    at:
      entity_id: sensor.stundenzettel_feierabend_geplant
      offset: "-00:30:00"
conditions:
  - condition: state
    entity_id: input_boolean.schalter_wartung
    state: "off"
actions:
  - action: climate.set_temperature
    continue_on_error: true
    target:
      entity_id: climate.wohnzimmer
    data:
      temperature: 21
```

</details>

**⏳ Wann kommt die nächste Beta?** Ehrlich gesagt: Ich baue die Integrationen mit Hilfe von Claude (KI). Wie schnell neue Betas kommen, hängt davon ab, wie viel Claude-Kontingent (Tokens) gerade frei ist. Ist es aufgebraucht, muss ich warten, bis es wieder aufgefüllt ist – keine Tokens, keine Betas. 😅 Danke für eure Geduld und euer Verständnis! 🙏

---

## 💙 Gefällt dir der Stundenzettel?

⭐ **Gefällt dir die Karte? Gib uns einen Stern:** Auf [GitHub](https://github.com/misterm2310/stundenzettel-card) oben rechts auf „⭐ Star“ tippen (kostenloses GitHub-Konto nötig) – so sehe ich, wie vielen die Karte gefällt, und andere finden sie leichter. Den Knopf gibt es auch unter ⚙️ → Credits.

📊 **Download-Zähler:** Das Schild „Downloads“ oben zählt, wie oft die fertige ZIP-Datei der Releases (Betas und offizielle Versionen zusammen) geladen wurde. Das zählt nur GitHub, von dir wird nichts übertragen. Unter ⚙️ → Credits steht dieselbe Zahl als „📥 rund N Downloads (Stand letztes Release)“: Sie wird beim Release in die ZIP gepackt, die Karte fragt nie selbst bei GitHub nach.

Er ist und bleibt **kostenlos**. Wenn du magst, kannst du mir ganz freiwillig eine kleine Spende per PayPal schicken: [paypal.me/MarcoStrickmann](https://paypal.me/MarcoStrickmann). Den Link gibt es auch unter ⚙️ → Credits. Der Feierabend-Kaffee geht auf dich. ☕

[![PayPal](https://img.shields.io/badge/PayPal-Spenden-0070BA?logo=paypal&logoColor=white)](https://paypal.me/MarcoStrickmann)

---

## 💡 Ideen, Wünsche und Fehler

- **Idee oder Wunsch?** Schreib sie bei den [Diskussionen](https://github.com/misterm2310/stundenzettel-card/discussions).
- **Etwas funktioniert nicht?** Mach ein [Issue](https://github.com/misterm2310/stundenzettel-card/issues) auf, mit deiner Version (oben rechts in der Karte). **Bitte keine echten Arbeitszeiten mitschicken!**

---

## 🧪 Für Entwickler

<details><summary>Tests – <i>aufklappen</i></summary>

```bash
pip install -r requirements_test.txt
pytest
```

Dazu ein **Oberflächen-Test** im Browser (alle Reiter, Tag bearbeiten, alle Einstellungen, Anleitung, PIN, ohne Netz, Englisch, Maskottchen, Tag abschließen) mit ausgedachten Daten: `cd tests/ui && npm install && npx playwright install chromium && node ui.test.mjs`. Die Beispieldaten baut `python tests/ui/make_demo.py`.

Ein 🐶 **Dependabot**-Wachhund schaut einmal im Monat, ob die benutzten GitHub-Actions veraltet sind, und schlägt ein Update vor.

</details>

Lizenz: MIT · von [Mister-M](https://github.com/misterm2310) · Symbole: [Material Design Icons](https://pictogrammers.com) (Apache 2.0)
