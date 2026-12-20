<img src="docs/icon.png" width="96" align="right" alt="Icon">

# ⏱️ Stundenzettel (timesheet) for Home Assistant

🇩🇪 **Deutsch?** → [README auf Deutsch](README.md)

**No more handwritten timesheets.** The card takes your working hours from your calendar (or you clock in by button, or automatically by phone), subtracts the break and keeps your **overtime balance** – just like the old paper sheet: total, paid, carried over, new balance.

One click opens it right in your Home Assistant: [![Open in HACS](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=misterm2310&repository=stundenzettel-card&category=integration) [![Add integration](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=stundenzettel) [![Downloads](https://img.shields.io/github/downloads/misterm2310/stundenzettel-card/total?label=Downloads)](https://github.com/misterm2310/stundenzettel-card/releases)

![Preview – Stundenzettel (made-up times only)](docs/screenshot.png)

> 🔒 **Your times stay with you.** Everything lives only in your Home Assistant. No cloud, no third-party server. This repo contains made-up example data only.

> 🧪 **Brand new (version 0.2).** Running in tests, but still fresh – feedback is welcome.

---

## ✨ What can it do?

- ⏱️ **Today at a glance**: today's hours big at the top (running while clocked in), below that hours this month and your overtime balance.
- 📅 **From your calendar**: an event „Arbeiten“ (work) with start and end? It's picked up every 15 minutes – including the note (e.g. the job site) and „(+0,50 h Pause)“.
- 📤 **Or the other way round**: the card is the boss and writes your times into the event. Sick or on vacation → the work event disappears. If an event is missing, the card creates it again; „write all days to the calendar“ catches up on whole periods. (Google can't edit events through Home Assistant – the card then deletes and re-creates.)
- ⏱️ **Arrive & Leave** as two fields at the top of Today (tap, change the time, done), ⏱️ „now“ to clock in/out – or **automatically** when your phone enters or leaves the zone „Arbeit“ (work). Round times to 5 or 15 minutes.
- ⚖️ **Overtime balance** like on paper: total − paid = plus/minus, carried over + plus/minus = new balance. Fair in the running month: **target only up to today**. 💶 Enter the **carried-over balance from your payslip** each month – the card continues with your boss's number and shows the difference.
- 🏖️ **Work, vacation, sick, holiday, day off, flat rate** (e.g. Saturday for a fixed amount in euros – doesn't count towards hours). Vacation left and sick days per year. Under vacation you pick **full day | ½ day** (½ counts half plus what you still worked that day), under sick **me | child** – child sick is counted separately (for the German child sickness benefit).
- 📆 **Several days at once**: in a day with vacation, sick or day off just pick **„To“** (e.g. „until Friday“) and save once – or „vacation 3rd–14th“ in the vacation planner. Weekends, days off and holidays are skipped.
- 🏝️ **Vacation countdown** in Today: „12 more workdays until vacation (from Mon 07.12.)“ – counts only real workdays from tomorrow (no weekends, holidays, days off, sick days). No vacation entered → the line stays hidden.
- 🗓️ **Vacation planner with bridge days** (in a day under vacation → „Plan vacation“ or Today → 📆 Several days): „take the 2nd–5th and 12 days are left“ (across New Year for both years) – plus tips where 1 vacation day gets you 4 days off, from your holiday calendar.
- ✂️ **Split day**: two time blocks on one day (e.g. 6–11 and 13–17, with the doctor in between) – the gap already counts as a break.
- 🔍 **Note search** across all days: „When was I in Lünen?“ – tap a hit to jump to the day.
- ⚠️ **Calendar conflict**: if your calendar says vacation/sick but you clocked in (or „Arbeiten“ in the calendar but vacation in the card), Today lets you know – „View“ or „That's fine“.
- ☕ **Break rules** by duration (default: more than 0 h → 0.25 · more than 6 h → 0.50) **or by the time you leave** (e.g. until 12:00 → 0.25 · later → 0.50) – single days can differ.
- 💶 **Paid hours** per month, **different in the past** (e.g. until December 2019: 160) and **corrections** (paid out, waived).
- 🎌 **Holidays automatically** from a holiday calendar (e.g. the „Holidays“ integration for your state).
- 🥪 **„8 hours and more“**: counts the long days (calculated without break).
- 📊 **Statistics**: overtime curve, hours per month with target line, 🟩 year tiles (one square per day, the darker the longer – tap to jump to the day), weekdays, 📍 places & activities, vacation & sick per year, records – for one year or all years. 🟣 In the shopping-list look: tab pills at the top (Balance, Months, Tiles, Weekdays, Places, Vacation & sick, Records), the year by drop-down, thin ranking bars.
- 📍 **Places & activities** (in Statistics): how often were you where, and what did you do? This month, this year and all time side by side, e.g. “Lünen · 3× · 14× · 52×”. Comes from your notes “Place - activity” (like the note bar), every entry counts – twice in Lünen on one day = 2×.
- 📅 **Week bar** in Today: “This week 31.50 of 42.25 h” – the target comes from your normal day (⚙️), holidays without an entry don't count.
- ⏰ **Clock-in watchdog**: clocked in for more than 12 h (e.g. forgot to clock out)? The card asks under Today **“Still there?”** – suggesting the leave time from your normal day. **Enter leave time** saves the day with the right time (instead of 23:59 at midnight), **Still here** leaves you alone. Limit under ⚙️ → Clocking by phone (0 = off), plus a sensor for your own automations.
- ⚖️ **Working time act hints**: more than 10 h a day or less than 11 h rest until you arrive again? Then the day shows a small ⚖️ hint. The card doesn't change any numbers. Can be turned off under ⚙️ → Paid hours & balance.
- 📄 **Compare your employer's sheet**: in a month pick the „Zeitsaldenliste“ PDF – where their hours differ they appear left of yours (green = employer has more, red = fewer), plus their balance. „Saldo Vormonat“ goes in as carried-over hours with one tap. Works only with this sheet type (PDF from a computer, no photos).
- 🩺 **Health** (⚙️): **All ok?** looks for things that do not fit (calendar or zone gone, phone stamping half set up, missing work days of the last 2 weeks, errors, waiting changes) – each finding with “how to fix it”. Plus **Error log** and **Resources** (how much space the timesheet needs).
- ⓘ **Tap-help**: in ⚙️ there's a small ⓘ next to the fields instead of long texts.
- 📥 **Take over your old sheet**: just copy from Google Sheets/Excel/PDF and paste. From spreadsheets the **monthly values** come along too (total, carried over, balance, 8 hours and more) – every old month looks like on paper. Otherwise **„set the balance“** to the value of the paper sheet.
- 📤 **Print & share** month and year: as **PDF** (WhatsApp, mail, iPhone printing), print or as text – with ✍️ **signature lines** for you and your employer at the bottom, 📄 **CSV**, 💾 **backup**, 📜 **log**, 📌 **sidebar**.
- 📱 **Offline app** for your phone: clock in and enter days **without signal** (e.g. in the basement of the job site) – sent later, keeping the time you pressed the button. Shortcuts „Kommen“/„Gehen“ (arrive/leave) on the app icon, fingerprint lock.
- ✅ **Close day**: done for the day and everything entered? In Today tap **✅ Close day** next to „Today's entry“ – Arrive/Leave and the note bar disappear, only the entry stays. Applies to this one day only (tomorrow everything is back) and on all devices; **🔓 Reopen** brings everything back.
- 📅 **Flip through days** in Today: ‹ › at the top of the hours tile or swipe.
- 📝 **Note bar**: on work days your 6 most used places and 6 activities sit right under Arrive/Leave in Today as buttons (learned from your notes) – **one tap and it's in the note**, also while clocked in and offline, with ↩️ undo. Each place goes on a new line. If the note only says „Baustelle“ from the calendar, the place replaces it (word adjustable under ⚙️ → Notes); the times from the calendar stay. The day form has the same buttons (work only). 📍 **Place from phone**: in ⚙️ → Clock in by phone pick your HA app's „… Geocoded location“ sensor – the town you are in right now (e.g. Lünen) is shown first and preselected. 🕘 **Last place**: right next to it is the town you were in before (e.g. 📍 Altenberge, 🕘 Wettringen). Drive on to Steinfurt and Steinfurt becomes 📍 while Altenberge moves to 🕘. Home Assistant remembers this – the same on all devices, also offline and after a restart.
- 🔮 **For automations**: sensors **“Next work start”** and **“Planned end of work”** – taken from your entries first, then from the calendar (“Arbeiten”, up to 14 days ahead), otherwise from your normal day in ⚙️. Vacation, sick, off and public holidays are skipped. So the alarm only rings on work days.
- 👥 **Several timesheets**: for a second person with their own employer simply add the integration again (with its own name) – own entries, own PIN, own sensors. In the card editor you pick which timesheet the card shows.
- 🔒 **PIN lock** for ⚙️, for changes in the month and to older days (today and yesterday stay free) or the whole card – checked offline too, relocks after 10 minutes.
- 🌍 **German and English** (automatically like your Home Assistant).
- ⏰ **Mascot**: a little alarm clock with moods and seasonal costumes (off by default).
- 🙈 **Veil overtime**, ↩️ **undo** after deleting, 🧘 **calm mode**, hide tabs.

---

## 📦 Installation

Install via HACS (from Home Assistant 2026.11: Settings > Marketplace).

1. Open **HACS**, top right **⋮ → Custom repositories**, enter `https://github.com/misterm2310/stundenzettel-card`, type **Integration**, **Add**.
2. Search for **Stundenzettel**, **Download**, then **restart Home Assistant**.
3. **Settings → Devices & services → Add integration → Stundenzettel** → Submit. 🎉
4. Dashboard → **Edit → Add card → Stundenzettel**.

```yaml
type: custom:stundenzettel-card
```

> 🙌 You do **not** have to add a resource by hand, the integration does that itself.

<details><summary>Card options – <i>expand</i></summary>

| Key | Default | What |
|---|---|---|
| `title` | `Stundenzettel` | Heading (only if different from „Stundenzettel“) |
| `language` | automatic | `de` or `en` – otherwise like your Home Assistant |

Everything else is set right in the card under ⚙️.
</details>

<details><summary>📱 Offline app – <i>expand</i></summary>

1. In the card ⚙️ → **App & info → Offline app** → copy the address (needs an **https** address, e.g. Nabu Casa).
2. Open it on your phone in the **browser** (not in the HA app), log in once with your Home Assistant user.
3. Browser menu → **„Add to home screen“**. Done – its own icon.

Without signal the app shows the last state. Clock-ins and entered days land in the **outbox** („⏳ 1 waiting“) and go out as soon as there's signal again – on **Android (Chrome)** even when the app is already closed: the phone sends them in the background, and next time you open it you'll see „✅ … sent in the background“ (iPhone: the next time you open it). **Log out** only deletes the copy on the phone, everything stays in Home Assistant.
</details>

<details><summary>🔒 Forgot your PIN? – <i>expand</i></summary>

An admin goes to **Settings → Devices & services → Stundenzettel → Configure** and ticks **„Reset PIN“**. The PIN is stored only as a checksum in Home Assistant.
</details>

<details><summary>Without HACS (by hand)</summary>

Copy the folder `custom_components/stundenzettel` to `/config/custom_components/stundenzettel` and restart Home Assistant. Then continue with step 3.
</details>

---

## 👆 How to use it

<details><summary>First start – <i>expand</i></summary>

1. ⚙️ → **Calendar**: pick your calendar that has an event **„Arbeiten“** on every workday (the name is adjustable).
2. ⚙️ → **Paid hours & balance**: how many hours per month are paid (default 175).
3. ⚙️ → **Normal day**: your usual times per weekday (for the „📋 Normal day“ button and the target up to today).
4. Optional: ⚙️ → **Clock in by phone** (person + zone) and ⚙️ → **Import** for your old sheet.

Everything else is in the card under **📖 Guide** (with search).
</details>

<details><summary>🧮 How it calculates – <i>expand</i></summary>

- Work day: (end − start) − break. Example: 6:30–16:15 = 9.75 h present → more than 6 → 0.50 break → **9.25 h**
- Split day: both blocks together. The gap in between already counts as break – the break rule only subtracts what's missing. Example: 6–11 + 13–17 = **9.00 h**
- Vacation, sick, child sick, holiday: count **8 h** each (adjustable). ½ vacation = **4 h** + worked time and ½ vacation day. Day off = 0. Flat rate doesn't count at all.
- Month: **total − paid = plus/minus**. **Carried over + plus/minus + correction = new balance**. If a month has a **carried-over balance from the payslip**, the card uses that number instead of its own previous-month balance.
- Running month: the target only counts for the workdays up to today → **„balance today“**.
- Months without any entries don't count (otherwise gaps would give huge minus hours).
- ✋ Whatever you change in the card, the calendar never touches again.
</details>

---

## 🤖 For automations

<details><summary>Sensors and actions – <i>expand</i></summary>

| Entity | What |
|---|---|
| `sensor.stundenzettel_ueberstunden` | Overtime balance today (attribute: previous month) |
| `sensor.stundenzettel_stunden_diesen_monat` | Hours in the running month (attribute: paid) |
| `sensor.stundenzettel_resturlaub` | Vacation left this year (attribute: taken) |
| `sensor.stundenzettel_kranktage_dieses_jahr` | Sick days this year |
| `sensor.stundenzettel_kind_krank_dieses_jahr` | „Child sick“ days this year (for the child sickness benefit) |
| `sensor.stundenzettel_naechster_arbeitsbeginn` | 🔮 date + time when work starts next (later today, tomorrow, after the weekend). Attributes: `datum` (date), `beginn` (start), `ende` (end), `quelle` (source: eintrag = entry / kalender = calendar / plan = normal day), `notiz` (note), `in_tagen` (0 = today, 1 = tomorrow) |
| `sensor.stundenzettel_feierabend_geplant` | 🏁 date + time when you finish today (clocked in without an entry: end of your normal day). No work today = “unknown”. Attributes: `arbeitstag` (work day), `beginn` (start), `quelle` (source), `eingestempelt` (clocked in), `vorbei` (already over) |
| `binary_sensor.stundenzettel_eingestempelt` | on while you are clocked in |
| `binary_sensor.stundenzettel_stempel_vergessen` | ⏰ on when you've been clocked in longer than set under ⚙️ (default 12 h) – attributes: seit (since), datum (date), stunden (hours), grenze (limit) |

Actions: `stundenzettel.kommen` (clock in), `stundenzettel.gehen` (clock out), `stundenzettel.tag_eintragen` (record a day: date, kind, from, to, break, note …), `stundenzettel.abgleichen` (sync), `stundenzettel.daten_abrufen` (returns balance and months as a response).

👥 **Second timesheet?** Its sensors are named after it, e.g. `sensor.stundenzettel_erika_ueberstunden`. In every action you pick the one you mean in the **Timesheet** field (empty = the first).

Example: reminder if you're still clocked in at 6 pm.

```yaml
alias: Stundenzettel – forgot to clock out?
description: Reminds you at 6 pm if you are still clocked in.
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
      message: "⏱️ You're still clocked in – forgot to call it a day?"
```

Example: phone notification when the clock-in watchdog fires (forgot to clock out).

```yaml
alias: Timesheet – forgot to clock out
description: Sends a message when you've been clocked in for too long (limit under ⚙️ → Clocking by phone).
triggers:
  - trigger: state
    entity_id: binary_sensor.stundenzettel_stempel_vergessen
    to: "on"
actions:
  - action: notify.notify
    continue_on_error: true
    data:
      message: "⏰ Clocked in since {{ state_attr('binary_sensor.stundenzettel_stempel_vergessen', 'seit') }} – forgot to clock out?"
```

Example: turn up the heating 30 minutes before you finish work (work days only).

```yaml
alias: Timesheet – heat up before end of work
description: Turns up the heating 30 minutes before the planned end of work – only on days you work.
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

**⏳ When will the next beta come?** To be honest: I build these integrations with the help of Claude (AI). How fast new betas come depends on how much Claude quota (tokens) is available. Once it is used up, I have to wait until it is refilled – no tokens, no betas. 😅 Thank you for your patience and understanding! 🙏

---

## 💙 Like the timesheet?

⭐ **Like the card? Give us a star:** on [GitHub](https://github.com/misterm2310/stundenzettel-card), tap „⭐ Star“ at the top right (free GitHub account needed) – that shows me how many people like the card and helps others find it. The button is also under ⚙️ → Credits.

📊 **Download counter:** the „Downloads“ badge at the top counts how often the ready-made ZIP file of the releases (betas and official versions together) was downloaded. Only GitHub counts this, nothing about you is sent. ⚙️ → Credits shows the same number as „📥 about N downloads (as of last release)“: it is packed into the ZIP at release time, the card never asks GitHub itself.

It is and stays **free**. If you like, you can send me a small voluntary donation via PayPal: [paypal.me/MarcoStrickmann](https://paypal.me/MarcoStrickmann). The link is also under ⚙️ → Credits. The end-of-shift coffee is on you. ☕

[![PayPal](https://img.shields.io/badge/PayPal-Donate-0070BA?logo=paypal&logoColor=white)](https://paypal.me/MarcoStrickmann)

---

## 💡 Ideas, wishes and bugs

- **Idea or wish?** Post it in the [Discussions](https://github.com/misterm2310/stundenzettel-card/discussions).
- **Something doesn't work?** Open an [Issue](https://github.com/misterm2310/stundenzettel-card/issues) with your version (top right in the card). **Please don't send real working times!**

---

## 🧪 For developers

<details><summary>Tests – <i>expand</i></summary>

```bash
pip install -r requirements_test.txt
pytest
```

Plus a **UI test** in the browser (all tabs, editing a day, all settings, guide, PIN, offline, English, mascot, close day) with made-up data: `cd tests/ui && npm install && npx playwright install chromium && node ui.test.mjs`. The example data is built by `python tests/ui/make_demo.py`.

A 🐶 **Dependabot** watchdog checks once a month whether the GitHub Actions used are outdated and suggests an update.

</details>

License: MIT · by [Mister-M](https://github.com/misterm2310) · Icons: [Material Design Icons](https://pictogrammers.com) (Apache 2.0)
