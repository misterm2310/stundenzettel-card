// 🧪 Oberflächen-Test: Karte im echten Browser (ohne Home Assistant, mit AUSGEDACHTEN Daten)
// Prüft: keine JavaScript-Fehler, alle Reiter, Tag bearbeiten, alle ⚙️-Seiten, Anleitung. Optional Bilder: SHOTS=ordner
import { createServer } from "node:http";
import { readFile } from "node:fs/promises";
import { extname, join, resolve } from "node:path";
import { chromium } from "playwright";

const ROOT = resolve(import.meta.dirname, "../..");
// 🏷️ Version aus manifest.json – in einer Beta wird der Beta-Kasten geprüft, in einer offiziellen Version nicht
const VER = JSON.parse(await readFile(join(ROOT, "custom_components/stundenzettel/manifest.json"), "utf8")).version;
const IS_BETA = /-beta/.test(VER);
const TYPES = { ".html": "text/html", ".js": "text/javascript", ".json": "application/json", ".webp": "image/webp" };
const server = createServer(async (req, res) => {
  const p = join(ROOT, decodeURIComponent(req.url.split("?")[0]).replace(/^\/stundenzettel\/files\//, "/custom_components/stundenzettel/www/"));
  try { const body = await readFile(p); res.writeHead(200, { "content-type": TYPES[extname(p)] || "application/octet-stream" }); res.end(body); }
  catch (_) { res.writeHead(404); res.end(); }
}).listen(0);
const base = `http://127.0.0.1:${server.address().port}/tests/ui/harness.html`;
const SHOTS = process.env.SHOTS;
const browser = await chromium.launch(process.env.CHROMIUM ? { executablePath: process.env.CHROMIUM } : {});
let fails = 0;
const ok = (cond, text) => { console.log(`${cond ? "✅" : "❌"} ${text}`); if (!cond) fails++; };

async function open(hash = "", width = 520, at = "2026-11-04T10:00:00") {
  const page = await browser.newPage({ viewport: { width, height: 1000 }, deviceScaleFactor: SHOTS ? 2 : 1 });
  const errors = [];
  await page.clock.setFixedTime(new Date(at)); // 📅 Uhr auf den Tag der Beispiel-Daten stellen
  page.on("pageerror", (e) => errors.push(e.message));
  page.on("console", (m) => { if (m.type() === "error" || (m.type() === "warning" && /Symbol fehlt/.test(m.text()))) errors.push(m.text()); });
  await page.goto(base + hash);
  await page.waitForFunction(() => window.ready && document.getElementById("c1").shadowRoot?.querySelector(".tabs"));
  await page.waitForTimeout(300);
  return { page, errors };
}
const card = (page) => page.locator("#c1");
const click = async (page, sel) => { await card(page).locator(sel).first().click(); await page.waitForTimeout(120); };
const shot = async (page, name) => { if (SHOTS) await card(page).screenshot({ path: `${SHOTS}/${name}.png` }); };

{
  // ⏰ Stempel-Wächter: um 19:00 ist man seit 06:30 eingestempelt (12,5 Std.) → „Noch da?“
  const { page, errors } = await open("", 520, "2026-11-04T19:00:00");
  const w = await card(page).locator(".szwarn").innerText().catch(() => "");
  ok(/Noch da\?/.test(w) && /06:30/.test(w) && /12,50 Std\./.test(w), "Stempel-Wächter: fragt „Noch da?“ nach 12,5 Std.");
  const sug = await card(page).locator('.szwarn input[data-w="end"]').inputValue();
  ok(/^\d\d:\d\d$/.test(sug) && sug > "06:30" && sug <= "19:00", `Stempel-Wächter: Vorschlag fürs Gehen (${sug})`);
  await shot(page, "1b-stempel-waechter");
  await card(page).locator('.szwarn input[data-w="end"]').fill("16:45");
  await click(page, '[data-a="warnout"]');
  await page.waitForTimeout(150);
  const wops = await page.evaluate(() => fake.msgs.filter((m) => m.type === "stundenzettel/apply").flatMap((m) => m.ops));
  ok(wops.some((o) => o.type === "stamp_cancel") && wops.some((o) => o.type === "day_set" && o.date === "2026-11-04" && o.start === "06:30" && o.end === "16:45"), "Stempel-Wächter: „Gehen eintragen“ speichert 06:30–16:45");
  ok(errors.length === 0, "Stempel-Wächter: keine Fehler" + (errors.length ? ` (${errors.join(" | ")})` : ""));
  await page.close();
  const p2 = await open("", 520, "2026-11-04T19:00:00");
  await click(p2.page, '[data-a="warnok"]');
  ok(await card(p2.page).locator(".szwarn").count() === 0, "Stempel-Wächter: „Bin noch da“ – Frage ist weg");
  await p2.page.close();
}

{
  const { page, errors } = await open();
  const txt = async () => card(page).locator("ha-card").innerText();
  const heroTxt = await card(page).locator(".hero").first().innerText();
  ok(/Heute, Mittwoch 04\.11\./.test(heroTxt) && /Std\./.test(heroTxt) && /läuft/.test(heroTxt), "Heute: oben groß die Stunden von heute (läuft mit)");
  ok(/Std\. diesen Monat/.test(await txt()) && /Überstunden-Konto/.test(await txt()), "Heute: darunter Monat und Überstunden-Konto");
  const order = await card(page).locator("ha-card").evaluate((el) => { const t = el.innerText; return [t.indexOf("Heute, Mittwoch"), t.indexOf("Überstunden-Konto")]; });
  ok(order[0] >= 0 && order[0] < order[1], "Heute: Stunden heute stehen VOR dem Überstunden-Konto");
  ok(await card(page).locator(".kg.running input[data-v='start']").inputValue() !== "" && /Eingestempelt seit/.test(await txt()), "Heute: eingestempelt → Felder Kommen/Gehen, Kommen läuft");
  const wk = await card(page).locator(".szweek").innerText().catch(() => "");
  ok(/Diese Woche/.test(wk) && /von\s+\d/.test(wk) && /Std\./.test(wk), "Heute: Wochen-Balken „Diese Woche … von … Std.“");
  ok(await card(page).locator(".szwarn").count() === 0, "Stempel-Wächter: nach 3,5 Std. noch keine Frage");
  // ⚖️ Arbeitszeitgesetz: über 10 Std. und zu wenig Ruhe
  const az = await page.evaluate(() => { const c = document.getElementById("c1"), dd = c._d.days; const keep = [dd["2026-10-05"], dd["2026-10-06"]];
    dd["2026-10-05"] = { kind: "work", start: "06:00", end: "22:00", hours: 15.5 }; dd["2026-10-06"] = { kind: "work", start: "06:00", end: "12:00", hours: 5.75 };
    const r = [c._arbzg("2026-10-05"), c._arbzg("2026-10-06")]; c._st.arbzg = false; r.push(c._arbzg("2026-10-05")); c._st.arbzg = true; dd["2026-10-05"] = keep[0]; dd["2026-10-06"] = keep[1]; return r; });
  ok(az[0].some((x) => /über 10 Std/.test(x)) && az[1].some((x) => /nur 8,00 Std\. Ruhe/.test(x)) && az[2].length === 0, "Arbeitszeitgesetz: über 10 Std. und 8 Std. Ruhe erkannt, abschaltbar");
  await shot(page, "1-heute");
  await click(page, '[data-a="tab"][data-v="monat"]');
  ok(/Dein Konto heute/.test(await txt()) && /Soll bis heute/.test(await txt()) && /Gearbeitet bis heute/.test(await txt()), "Monat (läuft noch): Soll nur bis heute");
  await shot(page, "2-monat");
  await click(page, '[data-a="mon"][data-v="-1"]');
  ok(/Oktober 2026/.test(await txt()) && /Konto Ende Oktober/.test(await txt()) && /Dieser Monat/.test(await txt()) && await card(page).locator(".zchip").count() >= 3, "Vormonat: Zettel mit Summe/Bezahlt/Ü.-Gesamt");
  await shot(page, "2b-monat-oktober");
  await click(page, '[data-a="mon"][data-v="1"]');
  await click(page, '.dayrow[data-d="2026-11-03"]');
  ok(await card(page).locator('form[data-form="day"]').count() === 1, "Tag antippen öffnet das Formular");
  await shot(page, "3-tag-bearbeiten");
  await click(page, '[data-a="fkind"][data-v="krank"]');
  await click(page, 'form[data-form="day"] button[type="submit"]');
  await page.waitForTimeout(100);
  const sent = await page.evaluate(() => fake.msgs.filter((m) => m.type === "stundenzettel/apply").flatMap((m) => m.ops));
  ok(sent.some((o) => o.type === "day_set" && o.date === "2026-11-03" && o.kind === "krank"), "Speichern schickt day_set (krank)");
  await click(page, '[data-a="tab"][data-v="monat"]');
  await click(page, '[data-a="share"][data-v="month"]');
  ok(/Drucken & Teilen/.test(await txt()) && /PDF/.test(await txt()) && /November 2026/.test(await txt()), "Monat → Drucken & Teilen zeigt PDF-Knöpfe und Vorschau");
  const pdf = await card(page).evaluate((el) => { const b = el._sharePdfBytes(); return { head: String.fromCharCode(...b.slice(0, 5)), tail: String.fromCharCode(...b.slice(-6)), n: b.length }; });
  ok(pdf.head === "%PDF-" && /%%EOF/.test(pdf.tail) && pdf.n > 1500, "PDF vom Monat ist eine echte PDF-Datei");
  await shot(page, "4b-teilen");
  await click(page, '[data-a="back"]');
  ok(await card(page).locator(".tabs").count() === 1, "Schließen führt zurück zum Monat");
  await click(page, '.dayrow[data-d="2026-11-04"]');
  ok(await card(page).locator('form[data-form="day"] input[name="pause"]').inputValue() === "", "Tag bearbeiten: Pause leer, wenn sie nur nach Regel kommt");
  await click(page, '[data-a="tab"][data-v="jahr"]');
  ok(/Okt/.test(await txt()) && /Σ/.test(await txt()), "Jahr: Tabelle mit Summe");
  await shot(page, "4-jahr");
  await click(page, '[data-a="share"][data-v="year"]');
  const pdfY = await card(page).evaluate((el) => el._sharePdfBytes().length);
  ok(/Stundenzettel 2026/.test(await txt()) && pdfY > 1500, "Jahr → Drucken & Teilen mit PDF");
  const sign = await card(page).evaluate((el) => { const b = el._sharePdfBytes(); let s = ""; for (const x of b) s += String.fromCharCode(x); return { pdf: /Unterschrift Arbeitnehmer/.test(s) && /Unterschrift Chef/.test(s), print: /Unterschrift Arbeitnehmer[\s\S]*Unterschrift Chef/.test(el._shareHtmlDoc(el._shareModel())) }; });
  ok(sign.pdf && sign.print, "PDF und Drucken: unten Unterschrift-Linien für Arbeitnehmer und Chef");
  const news = await card(page).evaluate((el) => { const d = document.createElement("div"); d.innerHTML = el._newsHtml(); return { box: d.querySelector(".betabox")?.innerText || "", rest: [...d.children].filter((x) => !x.classList.contains("betabox")).map((x) => x.innerText).join("\n"), n: d.querySelectorAll(":scope > ul > li").length }; });
  if (IS_BETA) {
    ok(/Du bist in der Beta/.test(news.box) && /Neu in dieser Beta/.test(news.box) && /Beta \d+ ·/.test(news.box) && !/Erste offizielle/.test(news.box), "Was ist neu: oranger Beta-Kasten in der Beta");
    ok(/Die letzten Neuerungen bis Version \d+\.\d+\.\d+ /.test(news.rest) && news.n > 0 && news.n <= 15, "Was ist neu: darunter höchstens 15 Neuerungen bis zur letzten offiziellen Version");
  } else {
    ok(!news.box, "Was ist neu: offizielle Version ohne Beta-Kasten");
    ok(new RegExp("Die letzten Neuerungen bis Version " + VER.replace(/\./g, "\\.") + " ").test(news.rest) && news.n > 0 && news.n <= 15, "Was ist neu: höchstens 15 Neuerungen bis Version " + VER);
  }
  await click(page, '[data-a="back"]');
  await click(page, '[data-a="tab"][data-v="set"]');
  // 🩺 Gesundheit wie in der Einkaufsliste: eigene Gruppe, Fehler-Protokoll nicht mehr unter App & Info · 🔢 Zählzeile „N Einstellungen · M an“
  const grps = await card(page).locator('.lgroup[data-a="setgrp"]').evaluateAll((els) => els.map((e) => [e.dataset.v, e.querySelector("small").textContent]));
  ok(grps.map((g) => g[0]).join("|") === "Arbeitszeit|Kalender & Stempeln|Daten|Gesundheit|Ansicht|App & Info", "⚙️ Gruppen: Gesundheit steht nach Daten");
  ok(grps.find((g) => g[0] === "Gesundheit")[1] === "Alles ok?, Fehler-Protokoll, Ressourcen" && /^\d+ Einstellungen · \d+ an$/.test(grps.find((g) => g[0] === "Ansicht")[1]) && /^5 Einstellungen · \d+ an$/.test(grps.find((g) => g[0] === "App & Info")[1]), "⚙️ Zählzeile wie in der Einkaufsliste");
  await click(page, '[data-a="setgrp"][data-v="Gesundheit"]');
  await shot(page, "5c-gesundheit");
  await click(page, '.lrow[data-v="check"]');
  ok(/Alles ok – nichts gefunden|Sache(n)? gefunden/.test(await txt()), "🩺 Alles ok? zeigt Ergebnis");
  await shot(page, "5d-alles-ok");
  await click(page, '[data-a="back"]');
  await click(page, '.lrow[data-v="stats"]');
  ok(/In Home Assistant/.test(await txt()) && /Tage/.test(await txt()) && /Auf diesem Gerät/.test(await txt()), "🩺 Ressourcen: Platz und Umfang");
  await shot(page, "5e-ressourcen");
  await click(page, '[data-a="back"]');
  await click(page, '[data-a="setgrp"][data-v="Gesundheit"]');
  const chk = await page.evaluate(() => { const c = document.getElementById("c1"), st = c._d.settings, keep = [st.stamp_person, st.stamp_zone, st.calendar];
    st.stamp_person = "person.max"; st.stamp_zone = ""; st.calendar = "calendar.weg"; const r = c._checks().map((x) => x.t); [st.stamp_person, st.stamp_zone, st.calendar] = keep; return r; });
  ok(chk.some((t) => /halb eingerichtet/.test(t)) && chk.some((t) => /calendar\.weg/.test(t)), "🩺 Alles ok? findet halbes Stempeln und fehlenden Kalender");
  for (const grp of ["Arbeitszeit", "Kalender & Stempeln", "Daten", "Gesundheit", "Ansicht", "App & Info"]) {
    await click(page, `[data-a="setgrp"][data-v="${grp}"]`);
    const keys = await card(page).locator('[data-a="sheet"]').evaluateAll((els) => els.map((e) => e.dataset.v));
    for (const k of keys) {
      await click(page, `.lrow[data-v="${k}"]`);
      ok(await card(page).locator(".pagehost").count() === 1, `⚙️ ${grp} → ${k} öffnet sich`);
      if (SHOTS && ["cal", "work", "imp", "mascot", "pin", "app"].includes(k)) await shot(page, `5-einstellungen-${k}`);
      await click(page, '[data-a="back"]');
    }
  }
  await click(page, '[data-a="setgrp"][data-v="Kalender & Stempeln"]');
  await shot(page, "5-einstellungen");
  await click(page, '.foot [data-v="guide"]');
  ok(/So funktioniert der Stundenzettel/.test(await txt()), "Anleitung öffnet sich");
  await shot(page, "6-anleitung");
  ok(await card(page).locator('a.elcbtn.star[href="https://github.com/misterm2310/stundenzettel-card"]').count() === 1, "Credits: ⭐-Knopf führt zum GitHub-Repo (nur ein Link, nichts wird geschickt)");
  await click(page, '[data-a="tab"][data-v="heute"]');
  await click(page, '[data-a="kgnow"][data-v="end"]');
  await page.waitForTimeout(100);
  ok(await card(page).locator(".kg.running").count() === 0 && await card(page).locator(".kg input[data-v='end']").inputValue() !== "", "⏱️ bei Gehen stempelt aus – Gehen-Feld ist gefüllt");
  await card(page).locator(".kg input[data-v='end']").fill("16:15");
  await card(page).locator(".kg input[data-v='end']").dispatchEvent("change");
  await page.waitForTimeout(150);
  const kgOps = await page.evaluate(() => fake.msgs.filter((m) => m.type === "stundenzettel/apply").flatMap((m) => m.ops));
  ok(kgOps.some((o) => o.type === "day_set" && o.date === "2026-11-04" && o.end === "16:15" && o.start), "Gehen-Feld ändern trägt den Tag ein (day_set)");
  // 📈 Statistik im Look der Einkaufsliste: lila Reiter-Pillen oben, immer genau ein Teil sichtbar (Start: Konto)
  await click(page, '[data-a="tab"][data-v="stat"]');
  const pills = await card(page).locator('.sttabs .tab[data-a="sttab"]').count();
  ok(pills === 7 && await card(page).locator(".sttabs .tab.active").count() === 1 && await card(page).locator('.sttabs .tab.active[data-v="konto"]').count() === 1 && await card(page).locator(".chart svg polyline").count() === 2 && await card(page).locator(".stx .yrbig").count() === 3, "Statistik: 7 Reiter-Pillen, Start auf Konto mit Kurve und 3 großen Zahlen");
  ok(await card(page).locator(".stsec, .yrchips").count() === 0, "Statistik: keine Klapp-Kästen und keine Jahres-Knöpfe");
  const yopts = await card(page).locator('select[data-a="statyear"] option').evaluateAll((els) => els.map((e) => e.value));
  ok(yopts[0] === "all" && yopts.includes("2026"), "Statistik: Jahr als Ausklappliste, „Alle Jahre“ ganz oben");
  await card(page).locator('select[data-a="statyear"]').selectOption("all");
  await page.waitForTimeout(150);
  ok(await card(page).locator('select[data-a="statyear"]').inputValue() === "all" && /Alle Jahre/.test(await txt()), "Statistik: „Alle Jahre“ wählbar");
  await card(page).locator('select[data-a="statyear"]').selectOption("2026");
  await page.waitForTimeout(150);
  await click(page, '[data-a="sttab"][data-v="kacheln"]');
  ok(await card(page).locator(".chart svg").count() === 0 && await card(page).locator('.sttabs .tab.active[data-v="kacheln"]').count() === 1, "Statistik: Reiter wechselt den Inhalt");
  ok(await card(page).locator(".hmg .hm:not(.pad)").count() === 365 && await card(page).locator(".hmg .hm.l1, .hmg .hm.l2, .hmg .hm.l3, .hmg .hm.l4").count() > 20 && await card(page).locator(".hmm span").count() === 12, "Jahres-Kacheln: 365 Kästchen, 12 Monate, Arbeitstage eingefärbt");
  await click(page, '[data-a="sttab"][data-v="orte"]');
  const np = await card(page).locator(".nps").first().innerText();
  ok(/Orte/i.test(np) && /Musterstadt/.test(np) && /Nov/i.test(np) && /2026/.test(np) && /Alle/i.test(np) && /\d+×/.test(np) && await card(page).locator(".nps .yrrow .bar").count() >= 3, "Orte & Tätigkeiten: Balken + Monat, Jahr und Alle nebeneinander");
  ok(await card(page).locator(".nps").count() === 2 && /Terrasse/.test(await card(page).locator(".nps").nth(1).innerText()), "Orte & Tätigkeiten: Tätigkeiten stehen extra");
  await shot(page, "7b-statistik-orte");
  const dbl = await page.evaluate(() => { const c = document.getElementById("c1"), dd = c._d.days, keep = dd["2026-11-02"];
    dd["2026-11-02"] = { kind: "work", start: "06:30", end: "16:15", hours: 9.25, note: "Testort - Bohren\nTestort - Bohren, Schrauben" };
    const t = c._placeStats(); dd["2026-11-02"] = keep; return t; });
  ok(/Testort<\/span>.*?<span class="n3"><span>2×<\/span><span>2×<\/span><span><b>2×/.test(dbl) && /Bohren<\/span>.*?<span class="n3"><span>2×/.test(dbl) && /Schrauben<\/span>.*?<span class="n3"><span>1×/.test(dbl), "Orte & Tätigkeiten: zweimal am selben Tag zählt 2×");
  await click(page, '[data-a="sttab"][data-v="wochentage"]');
  const wbars = await card(page).locator(".stx .yrrow .bar i").evaluateAll((els) => els.map((e) => Math.round(e.getBoundingClientRect().left - e.parentElement.getBoundingClientRect().left)));
  ok(/Wochentage/i.test(await txt()) && wbars.length >= 5 && wbars.every((x) => x === 0), "Statistik: Wochentags-Balken stehen alle links");
  await click(page, '[data-a="sttab"][data-v="urlaub"]');
  ok(/Urlaub pro Jahr/.test(await txt()) && /Krank pro Jahr/.test(await txt()), "Statistik: Urlaub & Krank pro Jahr");
  await click(page, '[data-a="sttab"][data-v="rekorde"]');
  ok(/Rekorde/i.test(await txt()) && /Längster Tag/.test(await txt()) && await card(page).locator(".stx .yrbig.rec").count() >= 4, "Statistik: Rekorde als Kacheln");
  await shot(page, "7-statistik");
  await click(page, '[data-a="sttab"][data-v="monate"]');
  ok(/Stunden pro Monat/i.test(await txt()) && await card(page).locator(".yrmonths .vb").count() >= 2 && await card(page).locator(".stx .yrrow.under").count() >= 1, "Statistik: Monats-Säulen + Liste, unter Soll orange");
  await click(page, '[data-a="sttab"][data-v="kacheln"]');
  await click(page, '.hmg .hm[data-d="2026-11-03"]');
  ok(/November 2026/.test(await txt()) && await card(page).locator('.dayrow[data-d="2026-11-03"]').count() === 1, "Jahres-Kacheln: Kästchen antippen springt zum Tag im Monat");
  // 💶 Lohnabrechnung
  await click(page, '[data-a="tab"][data-v="monat"]');
  await click(page, '[data-a="monthform"]');
  ok(await card(page).locator('form[data-form="month"] input[name="alt"]').count() === 1, "Monat: Feld „Ü.-Alt laut Lohnabrechnung“");
  await card(page).locator('form[data-form="month"] input[name="alt"]').fill("31");
  await click(page, 'form[data-form="month"] button[type="submit"]');
  await page.waitForTimeout(150);
  const mOps = await page.evaluate(() => fake.msgs.filter((m) => m.type === "stundenzettel/apply").flatMap((m) => m.ops));
  ok(mOps.some((o) => o.type === "month_set" && o.alt === 31), "Lohnabrechnung speichern schickt month_set mit alt");
  // 📄 Zettel vom Chef
  await click(page, '[data-a="tab"][data-v="monat"]');
  await click(page, '.bossrow .finfo');
  ok(/Zeitsaldenliste/.test(await card(page).locator('.fhint[data-tip="boss"]').innerText()), "Monat: ⓘ neben „Zettel vom Chef“ sagt, welche Zettel gehen");
  await card(page).locator("#bossfile").setInputFiles({ name: "zettel.pdf", mimeType: "application/pdf", buffer: Buffer.from("%PDF-1.7 ausgedacht") });
  await page.waitForTimeout(250);
  ok(/Oktober 2026/.test(await txt()) && /Laut Chef/.test(await txt()) && /Laut mir/.test(await txt()) && /Unterschied/.test(await txt()), "Zettel vom Chef: springt zum Monat und zeigt den Saldo vom Chef");
  const bossN = await card(page).locator(".dayrow .boss").count();
  ok(bossN >= 3, `Zettel vom Chef: rote Stunden nur an abweichenden Tagen (${bossN})`);
  const firstBoss = await card(page).locator(".dayrow .hrs").filter({ has: page.locator(".boss") }).first().innerText();
  ok(/^\d+,\d\d\s*\d+,\d\d$/.test(firstBoss.trim()), `Rote Zahl steht links neben den eigenen Stunden („${firstBoss.trim().replace(/\s+/, " ")}“)`);
  const up = await card(page).locator(".dayrow .boss.up").count(), down = await card(page).locator(".dayrow .boss:not(.up)").count();
  ok(up >= 1 && down >= 1, `Zettel vom Chef: grün wo der Chef mehr hat (${up}), rot wo weniger (${down})`);
  ok(await card(page).locator(".boss-box .vpos").count() >= 2, "Zettel vom Chef: Salden im Plus sind grün");
  const bbox = await card(page).locator(".boss-box").innerText();
  ok(/\+40:07 Std\./.test(bbox) && !/40,12/.test(bbox) && /Chef \+40:07/.test(await card(page).locator(".bpick").innerText()), "Zettel vom Chef: Zahlen in Std:Min wie auf dem Lohnzettel (+40:07)");
  // 📝 Notizen nur als Symbol
  const mt = await txt();
  ok(!/Musterstadt – Terrasse/.test(mt) && await card(page).locator(".dayrow .notebtn").count() >= 5, "Monat: Notizen nur als 📝-Symbol, kein Text");
  await click(page, '.dayrow .notebtn');
  ok(await card(page).locator(".dayrow .notetext").count() === 1 && await card(page).locator('form[data-form="day"]').count() === 0, "📝 antippen zeigt die Notiz (ohne den Tag zu öffnen)");
  await click(page, '.dayrow .notebtn');
  ok(await card(page).locator(".dayrow .notetext").count() === 0, "📝 nochmal antippen: Notiz wieder zu");
  await shot(page, "2b-zettel-vom-chef");
  await click(page, '[data-a="bossue"]');
  await page.waitForTimeout(150);
  const uOps = await page.evaluate(() => fake.msgs.filter((m) => m.type === "stundenzettel/apply").flatMap((m) => m.ops));
  ok(uOps.some((o) => o.type === "month_set" && o.month === "2026-11" && o.alt === 40.12), "„Chef“ wählen: November startet mit dem Übertrag vom Chef – month_set für den nächsten Monat");
  await click(page, '[data-a="bossmine"]');
  await page.waitForTimeout(150);
  const mOps2 = await page.evaluate(() => fake.msgs.filter((m) => m.type === "stundenzettel/apply").flatMap((m) => m.ops));
  ok(mOps2.some((o) => o.type === "month_set" && o.month === "2026-11" && o.alt === null), "„Mir“ wählen: November rechnet wieder mit der eigenen Zahl");
  await click(page, '[data-a="mon"][data-v="1"]');
  // ⓘ in den Einstellungen
  await click(page, '[data-a="tab"][data-v="set"]');
  await click(page, '[data-a="setgrp"][data-v="Arbeitszeit"]');
  await click(page, '.lrow[data-v="work"]');
  const hidden0 = await card(page).locator(".fhint:not([hidden])").count();
  await click(page, '.finfo[data-v="paid_hours"]');
  ok(hidden0 === 0 && await card(page).locator('.fhint[data-tip="paid_hours"]:not([hidden])').count() === 1, "⚙️ ⓘ neben dem Feld klappt die Erklärung auf (vorher keine Textwand)");
  await click(page, '.finfo[data-v="paid_hours"]');
  ok(await card(page).locator('.fhint[data-tip="paid_hours"]:not([hidden])').count() === 0, "⚙️ ⓘ nochmal antippen = zu");
  await click(page, '[data-a="back"]');
  await click(page, '[data-a="back"]');
  // ↩️ Tag löschen → Rückgängig
  await click(page, '[data-a="tab"][data-v="monat"]');
  await click(page, '.dayrow[data-d="2026-11-02"]');
  await click(page, '[data-a="delday"]');
  ok(await card(page).locator(".undobar").count() === 1, "Löschen zeigt „Rückgängig“");
  await click(page, '[data-a="undo"]');
  await page.waitForTimeout(150);
  const ops = await page.evaluate(() => fake.msgs.filter((m) => m.type === "stundenzettel/apply").flatMap((m) => m.ops));
  ok(ops.some((o) => o.type === "day_set" && o.date === "2026-11-02" && o.kind === "work" && o.start), "Rückgängig schickt den alten Tag zurück");
  // 📴 ohne Netz: Postausgang
  await page.evaluate(() => window.setOnline(false));
  await click(page, '[data-a="tab"][data-v="monat"]');
  ok(await card(page).locator(".bossrow").count() === 0, "Ohne Netz: kein Knopf „Zettel vom Chef“ (braucht Home Assistant)");
  await click(page, '[data-a="tab"][data-v="heute"]');
  await click(page, '[data-a="kgnow"][data-v="start"]');
  ok(/wartet/.test(await card(page).locator(".topbar").innerText()) && await card(page).locator(".kg.running").count() === 1, "Ohne Netz: Einstempeln landet im Postausgang und wirkt sofort");
  await shot(page, "8-offline-postausgang");
  const before = await page.evaluate(() => fake.msgs.length);
  await page.evaluate(() => window.setOnline(true));
  await page.waitForTimeout(300);
  ok(await page.evaluate((b) => fake.msgs.slice(b).some((m) => m.type === "stundenzettel/apply" && m.ops.some((o) => o.type === "stamp_in" && o.ts)), before), "Netz wieder da: Postausgang wird mit Uhrzeit nachgeschickt");
  ok(/verbunden/.test(await card(page).locator(".topbar").innerText()), "Danach: nichts wartet mehr");
  ok(!errors.length, "keine Fehler in der Konsole" + (errors.length ? ": " + errors.join(" | ") : ""));
  await page.close();
}
{ // 🆕 1.0.2-beta.5: Kalender-Konflikt, geteilter Tag, ½ Urlaub, Kind krank, Notizen-Suche, Urlaubsplaner
  const { page, errors } = await open();
  const txt = async () => card(page).locator("ha-card").innerText();
  const ops = () => page.evaluate(() => fake.msgs.filter((m) => m.type === "stundenzettel/apply").flatMap((m) => m.ops));
  const cbox = await card(page).locator(".conflictbox").innerText();
  ok(/Kalender und Stundenzettel passen nicht/.test(cbox) && /27\.10\./.test(cbox) && /Urlaub/.test(cbox) && /Arbeit/.test(cbox), "⚠️ Heute: Hinweis, wenn im Kalender Urlaub steht, aber gestempelt wurde");
  await shot(page, "11-kalender-konflikt");
  await click(page, '[data-a="cfgo"]');
  ok(await card(page).locator('form[data-form="day"][data-d="2026-10-27"]').count() === 1 && /Oktober 2026/.test(await txt()), "⚠️ „Ansehen“ öffnet den Tag im Monat");
  ok(await card(page).locator('.dayrow.conflict').count() === 0, "(Tag ist offen – Formular statt Zeile)");
  await click(page, '[data-a="close"]');
  ok(/Kalender: Urlaub/.test(await card(page).locator('.dayrow[data-d="2026-10-27"]').innerText()), "⚠️ Monat: Tag mit Konflikt hat das Schild „⚠️ Kalender: Urlaub“");
  await click(page, '[data-a="tab"][data-v="heute"]');
  await click(page, '[data-a="cfok"]');
  await page.waitForTimeout(150);
  ok((await ops()).some((o) => o.type === "set" && o.key === "conflict_ok" && o.value.includes("2026-10-27:urlaub:work")) && await card(page).locator(".conflictbox").count() === 0, "⚠️ „Passt so“ blendet den Hinweis aus (für alle Geräte gemerkt)");
  // ✂️ geteilter Tag
  await click(page, '[data-a="tab"][data-v="monat"]');
  await page.evaluate(() => { const c = document.getElementById("c1"); c._month = "2026-10"; c._redraw(); });
  const split = await card(page).locator('.dayrow[data-d="2026-10-28"]').innerText();
  ok(/06:00–11:00 \+ 13:00–17:00/.test(split) && /9,00/.test(split), `✂️ Geteilter Tag: beide Blöcke, 9,00 Std. („${split.replace(/\s+/g, " ").trim()}“)`);
  await click(page, '.dayrow[data-d="2026-10-29"]');
  await click(page, '[data-a="fsplit"][data-v="1"]');
  const f = card(page).locator('form[data-form="day"]');
  ok(await f.locator('input[name="start2"]').count() === 1, "✂️ „Zweiter Zeitblock“ zeigt Von/Bis für Block 2");
  await f.locator('input[name="start"]').fill("06:00"); await f.locator('input[name="end"]').fill("11:00");
  await f.locator('input[name="start2"]').fill("13:00"); await f.locator('input[name="end2"]').fill("17:00");
  await shot(page, "12-geteilter-tag");
  await click(page, 'form[data-form="day"] button[type="submit"]');
  await page.waitForTimeout(150);
  ok((await ops()).some((o) => o.type === "day_set" && o.date === "2026-10-29" && o.start2 === "13:00" && o.end2 === "17:00"), "✂️ Speichern schickt beide Blöcke");
  const half = await card(page).locator('.dayrow[data-d="2026-10-30"]').innerText();
  ok(/½ Urlaub/.test(half) && /7,75/.test(half), `½ Urlaub mit gearbeiteter Hälfte: 4 + 3,75 = 7,75 („${half.replace(/\s+/g, " ").trim()}“)`);
  const chips = await card(page).locator(".zchips").innerText();
  ok(/Kind krank/.test(chips) && /0,5\s*Urlaub/.test(chips), `🧒 Kind krank getrennt, ½ Urlaub zählt halb („${chips.replace(/\s+/g, " ")}“)`);
  // 🔍 Notizen-Suche
  await click(page, '[data-a="search"]');
  await card(page).locator(".nsearch").fill("zahnarzt");
  await page.waitForTimeout(100);
  const res = await card(page).locator(".nsres").innerText();
  ok(/1 Tag/.test(res) && await card(page).locator(".nsres mark").count() >= 1 && await card(page).locator(".nsearch").evaluate((el) => el.getRootNode().activeElement === el), "🔍 Notizen-Suche: Treffer sofort beim Tippen, Tastatur bleibt");
  await card(page).locator(".nsearch").fill("Musterstadt");
  await page.waitForTimeout(100);
  ok(await card(page).locator(".nsres .dayrow").count() >= 5, "🔍 Viele Treffer, das Neueste oben");
  await shot(page, "13-notizen-suche");
  await card(page).locator(".nsres .dayrow").first().click(); await page.waitForTimeout(150);
  ok(/Monat|Oktober|November/.test(await txt()) && await card(page).locator(".dayrow .notetext").count() === 1, "🔍 Treffer antippen springt zum Tag und zeigt die Notiz");
  // 🏖️ Urlaubsplaner
  await click(page, '[data-a="tab"][data-v="heute"]');
  await click(page, '.quick [data-a="vplan"], [data-a="vplan"]');
  ok(/Urlaub planen/.test(await txt()), "🏖️ „Mehrere Tage“ öffnet den Urlaubsplaner");
  const vp = card(page).locator('form[data-form="vplan"]');
  await vp.locator('input[name="from"]').fill("2026-12-21"); await vp.locator('input[name="from"]').dispatchEvent("change"); await page.waitForTimeout(120);
  await vp.locator('input[name="to"]').fill("2027-01-08"); await vp.locator('input[name="to"]').dispatchEvent("change"); await page.waitForTimeout(120);
  const pt = await card(page).locator(".pagehost").innerText();
  ok(/13 Tage/.test(pt) && /1\. Weihnachtstag/.test(pt) && /Neujahr/.test(pt) && /Wochenende/.test(pt), "🏖️ 21.12.–08.01.: 13 Arbeitstage, Wochenenden und Feiertage übersprungen");
  ok(/für 2026/.test(pt) && /für 2027/.test(pt), "🏖️ Über Silvester: Resturlaub für beide Jahre");
  const br = await card(page).locator('[data-a="vpick"]').allInnerTexts();
  ok(br.some((t) => /07\.05\./.test(t) && /4 Tage frei/.test(t)) && br.some((t) => /28\.05\./.test(t)), `🌉 Brückentage: Fr nach Himmelfahrt und Fronleichnam (${br.length} Tipps)`);
  await shot(page, "14-urlaubsplaner");
  await card(page).locator('[data-a="vpick"]').filter({ hasText: "07.05." }).first().click(); await page.waitForTimeout(150);
  ok(/1 Tag/.test(await card(page).locator(".vplan .hero").innerText()), "🌉 Brückentag antippen trägt ihn oben ein");
  await vp.locator('input[name="from"]').fill("2026-12-21"); await vp.locator('input[name="from"]').dispatchEvent("change"); await page.waitForTimeout(120);
  await vp.locator('input[name="to"]').fill("2026-12-31"); await vp.locator('input[name="to"]').dispatchEvent("change"); await page.waitForTimeout(120);
  await click(page, 'form[data-form="vplan"] button[type="submit"]');
  await page.waitForTimeout(150);
  const rs = (await ops()).find((o) => o.type === "range_set");
  ok(rs && rs.kind === "urlaub" && rs.dates.length === 8 && !rs.dates.includes("2026-12-25") && !rs.dates.includes("2026-12-26"), `🏖️ Eintragen schickt einen Zeitraum ohne Wochenenden/Feiertage (${rs?.dates.length} Tage)`);
  ok(await card(page).locator(".undobar").count() === 1, "🏖️ Danach 8 Sekunden „Rückgängig“");
  // 📱 Offline: Zeitraum wirkt sofort (Postausgang)
  await page.evaluate(() => window.setOnline(false));
  await click(page, '[data-a="tab"][data-v="heute"]');
  await click(page, '[data-a="vplan"]');
  await vp.locator('input[name="from"]').fill("2027-02-01"); await vp.locator('input[name="from"]').dispatchEvent("change"); await page.waitForTimeout(120);
  await vp.locator('input[name="to"]').fill("2027-02-05"); await vp.locator('input[name="to"]').dispatchEvent("change"); await page.waitForTimeout(120);
  await click(page, 'form[data-form="vplan"] button[type="submit"]');
  ok(await card(page).evaluate((el) => el._d.days["2027-02-03"]?.kind === "urlaub" && el._d.days["2027-02-03"]?.waiting), "📴 Ohne Netz: Zeitraum landet im Postausgang und wirkt sofort");
  await page.evaluate(() => window.setOnline(true)); await page.waitForTimeout(300);
  ok(!errors.length, "1.0.2-beta.5: keine Fehler" + (errors.length ? ": " + errors.join(" | ") : ""));
  await page.close();
}
{ // 🔒 PIN fürs Zahnrad
  const { page, errors } = await open("#pin");
  await click(page, '[data-a="tab"][data-v="set"]');
  ok(/PIN eingeben/.test(await card(page).locator("ha-card").innerText()), "PIN an: ⚙️ fragt nach der PIN");
  await shot(page, "9-pin");
  for (const k of ["1", "1", "1", "1", "✔"]) await click(page, `[data-a="pkey"][data-v="${k}"]`);
  await page.waitForTimeout(150);
  ok(/PIN eingeben/.test(await card(page).locator("ha-card").innerText()), "Falsche PIN: bleibt zu");
  for (const k of ["1", "2", "3", "4", "✔"]) await click(page, `[data-a="pkey"][data-v="${k}"]`);
  await page.waitForTimeout(150);
  ok(await card(page).locator(".lgbox").count() > 0, "Richtige PIN: ⚙️ geht auf");
  await click(page, '[data-a="lock"]');
  await click(page, '[data-a="tab"][data-v="set"]');
  ok(/PIN eingeben/.test(await card(page).locator("ha-card").innerText()), "Schloss angetippt: wieder zu");
  ok(!errors.length, "PIN: keine Fehler" + (errors.length ? ": " + errors.join(" | ") : ""));
  await page.close();
}
{ // 🔒 Ändern nur mit PIN – nur im Monat und für ältere Tage, Heute (heute + gestern) frei
  const { page, errors } = await open("#pin-lockedit");
  const t0 = await card(page).locator("ha-card").innerText();
  ok(/Überstunden-Konto/.test(t0) && !/PIN eingeben/.test(t0), "Ändern nur mit PIN: Ansehen geht ohne PIN");
  await click(page, '.dayrow[data-a="open"]');
  ok(await card(page).locator('form[data-form="day"]').count() === 1 && await card(page).locator(".pinpad").count() === 0, "Heute: heutigen Tag ändern geht ohne PIN");
  await click(page, '[data-a="close"]');
  await click(page, '[data-a="tday"][data-v="-1"]');
  ok(/Gestern/.test(await card(page).locator(".hero").innerText()), "‹ springt auf gestern");
  await click(page, '.dayrow[data-a="open"]');
  ok(await card(page).locator(".pinpad").count() === 0, "Heute: gestern ändern geht ohne PIN");
  await click(page, '[data-a="close"]');
  await click(page, '[data-a="tday"][data-v="-1"]');
  await click(page, '.dayrow[data-a="open"]');
  ok(/Zum Ändern brauchst du die PIN/.test(await card(page).locator("ha-card").innerText()), "Heute: ältere Tage nur ansehen – Ändern fragt nach der PIN");
  await click(page, '[data-a="back"]');
  ok(await card(page).locator(".pinpad").count() === 0 && await card(page).locator(".hero").count() === 1, "Abbrechen: zurück in Heute, nichts geändert");
  await click(page, '.hero .hday');
  ok(/Heute,/.test(await card(page).locator(".hero").innerText()), "Datum antippen: zurück zu heute");
  await click(page, '[data-a="tab"][data-v="monat"]');
  await click(page, '.dayrow[data-a="open"]');
  ok(/Zum Ändern brauchst du die PIN/.test(await card(page).locator("ha-card").innerText()), "Monat: Tag antippen fragt nach der PIN");
  await shot(page, "9b-aendern-pin");
  const n0 = await page.evaluate(() => fake.msgs.filter((m) => m.type === "stundenzettel/apply").length);
  for (const k of ["1", "2", "3", "4", "✔"]) await click(page, `[data-a="pkey"][data-v="${k}"]`);
  await page.waitForTimeout(150);
  ok(await card(page).locator(".pinpad").count() === 0 && n0 === 0, "Richtige PIN: Tastenfeld weg, vorher wurde nichts geschickt");
  ok(await card(page).locator('form[data-form="day"]').count() === 1, "🔒 Nach der PIN geht der angetippte Tag sofort auf (nicht nochmal tippen)");
  ok(!errors.length, "Ändern nur mit PIN: keine Fehler" + (errors.length ? ": " + errors.join(" | ") : ""));
  await page.close();
}
{ // 📅 Heute: Tage blättern + 📝 Notiz-Schnellwähler + 🧪 Was ist neu sortiert
  const { page, errors } = await open("");
  await click(page, '[data-a="tday"][data-v="-1"]');
  await click(page, '[data-a="tday"][data-v="-1"]');
  const h = await card(page).locator(".hero").innerText();
  ok(!/Heute|Gestern/.test(h.split("\n")[0]) && /\d\d\.\d\d\./.test(h) && await card(page).locator('[data-a="kgnow"]').count() === 0, `Heute: zwei Tage zurück zeigt den Tag, ohne ⏱️ jetzt („${h.split("\n")[0]}“)`);
  await click(page, '[data-a="tday"][data-v="1"]');
  await click(page, '[data-a="tday"][data-v="1"]');
  ok(/Heute,/.test(await card(page).locator(".hero").innerText()), "› zurück bis heute");
  await click(page, '[data-a="tab"][data-v="monat"]');
  await click(page, '.dayrow[data-a="open"]');
  const chips = await card(page).locator('[data-a="nplace"]').count();
  ok(chips >= 2 && await card(page).locator('[data-a="nact"]').count() >= 2, `Notiz: Schnellwähler mit Orten (${chips}) und Tätigkeiten`);
  { const acts = await card(page).locator('[data-a="nact"]').count(); ok(chips <= 6 && acts <= 6, `Schnellauswahl schlank: höchstens 6 Orte (${chips}) und 6 Tätigkeiten (${acts})`); }
  const ta = card(page).locator('textarea[name="note"]');
  await ta.fill("");
  const p1 = await card(page).locator('[data-a="nplace"]').first().getAttribute("data-v");
  await click(page, '[data-a="nplace"]');
  await click(page, '[data-a="nact"]');
  await card(page).locator('[data-a="nplace"]').nth(1).click(); await page.waitForTimeout(120);
  const v = await ta.inputValue();
  ok(await card(page).evaluate((el) => el.shadowRoot.activeElement?.name !== "note"), "Notiz: Schnellknöpfe holen keine Tastatur (Feld bekommt keinen Fokus)");
  ok(v.split("\n").length === 2 && v.startsWith(p1 + " - ") && /^.+ - .+$/.test(v.split("\n")[0]), `Notiz: jeder Ort in eigener Zeile, Tätigkeit dahinter („${v.replace(/\n/g, " ⏎ ")}“)`);
  await shot(page, "3b-notiz-schnellwahl");
  ok(!errors.length, "Blättern & Schnellwähler: keine Fehler" + (errors.length ? ": " + errors.join(" | ") : ""));
  await page.close();
}

{ // 📝 1.0.3: Notiz-Leiste unter Kommen/Gehen, Platzhalter, Art-Auswahl aufgeräumt, „Bis“ im Formular, 8,00
  const { page, errors } = await open("");
  const ops = async () => page.evaluate(() => fake.msgs.filter((m) => m.type === "stundenzettel/apply").flatMap((m) => m.ops));
  ok(await card(page).locator(".notebar").count() === 1 && await card(page).locator('.notebar [data-a="nbplace"]').count() >= 2, "📝 Heute (eingestempelt): Notiz-Leiste mit Orten unter Kommen/Gehen");
  await page.evaluate(() => { const c = document.getElementById("c1"); c._d.stamp = { ...c._d.stamp, note: "Baustelle" }; c._redraw(); });
  const p1 = await card(page).locator('.notebar [data-a="nbplace"]').first().getAttribute("data-v");
  await click(page, '.notebar [data-a="nbplace"]'); await page.waitForTimeout(150);
  let ns = (await ops()).filter((o) => o.type === "note_set").pop();
  ok(ns && ns.date === "2026-11-04" && ns.note === `${p1} - `, `📝 1 Tipp auf einen Ort speichert sofort – „Baustelle“ wird ersetzt („${ns?.note}“)`);
  const a1 = await card(page).locator('.notebar [data-a="nbact"]').first().getAttribute("data-v");
  await click(page, '.notebar [data-a="nbact"]'); await page.waitForTimeout(150);
  ns = (await ops()).filter((o) => o.type === "note_set").pop();
  ok(ns?.note === `${p1} - ${a1}`, `📝 Tätigkeit hängt sich an („${ns?.note}“)`);
  ok(await card(page).locator(".undobar").count() === 1 && /Rückgängig/.test(await card(page).locator(".undobar").innerText()), "📝 Danach „↩️ Rückgängig“");
  ok((await card(page).locator(".notebar .notetext").innerText()).includes(`${p1} - ${a1}`), "📝 Leiste zeigt die neue Notiz");
  await shot(page, "15-notiz-leiste");
  await click(page, '.notebar [data-a="nbplace"] >> nth=1'); await page.waitForTimeout(150);
  ns = (await ops()).filter((o) => o.type === "note_set").pop();
  ok(ns?.note.split("\n").length === 2, "📝 Schon Text drin → zweiter Ort kommt in eine neue Zeile");
  await click(page, '[data-a="undo"]'); await page.waitForTimeout(150);
  ns = (await ops()).filter((o) => o.type === "note_set").pop();
  ok(ns?.note === `${p1} - ${a1}`, "↩️ Rückgängig nimmt die letzte Zeile wieder raus");
  // 📴 ohne Netz: wirkt sofort am Stempel
  await page.evaluate(() => window.setOnline(false));
  await click(page, '.notebar [data-a="nbact"] >> nth=1');
  ok(await card(page).evaluate((el) => /,/.test(el._d.stamp?.note || "")), "📴 Ohne Netz: Notiz-Leiste wirkt sofort (Postausgang)");
  await page.evaluate(() => window.setOnline(true)); await page.waitForTimeout(300);
  // 🧹 Art-Auswahl + Notizfeld je nach Art
  await click(page, '[data-a="tab"][data-v="monat"]');
  await click(page, '.dayrow[data-d="2026-11-02"]');
  const kinds = await card(page).locator('form[data-form="day"] .kinds button').allInnerTexts();
  ok(kinds.length === 6 && !kinds.some((t) => /½|Kind/.test(t)), `🧹 Art-Auswahl: 6 Arten, ohne ½ Urlaub und Kind krank (${kinds.join(", ")})`);
  ok(/Notiz \(z\. B\. Baustelle\)/.test(await card(page).locator('form[data-form="day"]').innerText()) && await card(page).locator('[data-a="nplace"]').count() > 0, "📝 Arbeit: „Notiz (z. B. Baustelle)“ mit Orten");
  await click(page, '[data-a="fkind"][data-v="krank"]');
  const fk = await card(page).locator('form[data-form="day"]').innerText();
  ok(!/z\. B\. Baustelle/.test(fk) && await card(page).locator('[data-a="nplace"]').count() === 0, "📝 Krank: nur „Notiz“, keine Orte/Tätigkeiten");
  ok(await card(page).locator('.subkind [data-v="kind_krank"]').count() === 1 && await card(page).locator('input[name="to"]').count() === 1, "🤒 Krank: „Ich | Kind“ und „Bis“-Feld");
  await click(page, '[data-a="ftoq"]:has-text("übermorgen")');
  ok(/3 Tage/.test(await card(page).locator('form[data-form="day"]').innerText()), "📆 „bis übermorgen“ → 3 Tage");
  await shot(page, "16-krank-mehrere-tage");
  await click(page, 'form[data-form="day"] button[type="submit"]'); await page.waitForTimeout(150);
  const rs = (await ops()).filter((o) => o.type === "range_set").pop();
  ok(rs && rs.kind === "krank" && rs.dates.join() === "2026-11-02,2026-11-03,2026-11-04", `📆 Speichern trägt alle Tage auf einmal ein (${rs?.dates.join(", ")})`);
  await click(page, '.dayrow[data-d="2026-11-05"]');
  await click(page, '[data-a="fkind"][data-v="urlaub"]');
  ok(await card(page).locator('.subkind [data-v="urlaub_halb"]').count() === 1 && await card(page).locator('form[data-form="day"] [data-a="vplan"]').count() === 1, "🏖️ Urlaub: „Ganzer Tag | ½ Tag“ und „Urlaub planen“");
  await click(page, '.subkind [data-v="urlaub_halb"]');
  ok(await card(page).locator('input[name="start"]').count() === 1 && await card(page).locator('.kinds button.on').innerText().then((t) => /Urlaub/.test(t)), "🏖️ ½ Tag: „Gearbeitet von/bis“, Urlaub bleibt markiert");
  await shot(page, "17-urlaub-halber-tag");
  await click(page, '[data-a="close"]');
  // 🔢 8,00 statt 8
  await page.evaluate(() => { const c = document.getElementById("c1"); c._d.days["2026-11-06"] = { kind: "krank", source: "card", hours: 8 }; c._redraw(); });
  await click(page, '.dayrow[data-d="2026-11-06"]');
  ok(await card(page).locator('input[name="hours"]').inputValue() === "8,00", "🔢 „Zählt Stunden“ zeigt 8,00");
  await click(page, '[data-a="close"]');
  // 🗓️ Jahr ohne „Urlaub planen“
  await click(page, '[data-a="tab"][data-v="jahr"]');
  ok(await card(page).locator('[data-a="vplan"]').count() === 0, "🗓️ Reiter Jahr: kein „Urlaub planen“ mehr");
  // ⚙️ Notizen: Schalter + Wort
  await click(page, '[data-a="tab"][data-v="set"]');
  await click(page, '[data-a="setgrp"][data-v="Arbeitszeit"]');
  await click(page, '[data-a="sheet"][data-v="notes"]');
  ok(await card(page).locator('input[data-v="note_ph_on"]').isChecked() && await card(page).locator('input[data-v="note_ph"]').inputValue() === "Baustelle", "⚙️ Notizen: Platzhalter-Schalter an, Wort „Baustelle“");
  await shot(page, "18-einstellungen-notizen");
  await card(page).locator('input[data-v="note_ph"]').fill("Montage"); await card(page).locator('input[data-v="note_ph"]').dispatchEvent("change"); await page.waitForTimeout(200);
  ok(await page.evaluate(() => window.fake.data.settings.note_ph) === "Montage", "⚙️ Eigenes Platzhalter-Wort gespeichert");
  ok(!errors.length, "1.0.3: keine Fehler" + (errors.length ? ": " + errors.join(" | ") : ""));
  await page.close();
}

// 🕘 Letzter Ort: steht gleich hinter dem 📍 Handy-Ort (vorher Wettringen, jetzt Altenberge → Steinfurt)
{
  const { page, errors } = await open();
  const set = (loc, cur, prev) => page.evaluate(([loc, cur, prev]) => { const c = document.getElementById("c1"); c._d.settings.place_sensor = "sensor.handy_geocoded_location"; c._d.place_cur = cur; c._d.place_prev = prev; c._hass = { ...c._hass, states: { ...c._hass.states, "sensor.handy_geocoded_location": { state: loc, attributes: { locality: loc } } } }; }, [loc, cur, prev]);
  const two = async () => { const l = card(page).locator('[data-a="nplace"]'); return [0, 1].map(async (i) => `${(await l.nth(i).getAttribute("title")) ? "🕘" : /\bon\b/.test(await l.nth(i).getAttribute("class")) ? "📍" : "?"} ${await l.nth(i).getAttribute("data-v")}`); };
  await set("Altenberge", "Altenberge", "Wettringen");
  await click(page, '[data-a="tab"][data-v="monat"]');
  await click(page, '.dayrow[data-a="open"]');
  let t = await Promise.all(await two());
  ok(t[0] === "📍 Altenberge" && t[1] === "🕘 Wettringen", `🕘 Letzter Ort steht neben dem aktuellen („${t.join(" | ")}“)`);
  await shot(page, "3d-letzter-ort");
  await click(page, '[data-a="close"]');
  await set("Steinfurt", "Altenberge", "Wettringen"); // Handy schon in Steinfurt, HA hat noch nicht gespeichert
  await click(page, '.dayrow[data-a="open"]');
  t = await Promise.all(await two());
  ok(t[0] === "📍 Steinfurt" && t[1] === "🕘 Altenberge" && await card(page).locator('[data-a="nplace"][data-v="Wettringen"][title]').count() === 0, `🕘 Weiter nach Steinfurt: Altenberge rückt nach („${t.join(" | ")}“)`);
  const ta = card(page).locator('textarea[name="note"]');
  await ta.fill(""); await card(page).locator('[data-a="nplace"]').nth(1).click(); await page.waitForTimeout(120);
  ok((await ta.inputValue()).startsWith("Altenberge - "), "🕘 Antippen schreibt „Altenberge - “ in die Notiz");
  await click(page, '[data-a="close"]');
  await set("Wettringen", "Wettringen", null); // noch kein letzter Ort
  await click(page, '.dayrow[data-a="open"]');
  ok(await card(page).locator('[data-a="nplace"][title]').count() === 0, "🕘 Noch kein letzter Ort → kein 🕘-Knopf");
  ok(!errors.length, "🕘 Letzter Ort: keine Fehler" + (errors.length ? ": " + errors.join(" | ") : ""));
  await page.close();
}
// 📍 Ort vom Handy: Sensor der HA-App (locality) → Ort steht vorne und ist vorgewählt
{
  const { page, errors } = await open();
  await click(page, '[data-a="tab"][data-v="set"]');
  await click(page, '[data-a="setgrp"][data-v="Kalender & Stempeln"]');
  await click(page, '[data-a="sheet"][data-v="stamp"]');
  const opt = await card(page).locator('select[data-v="place_sensor"] option').allTextContents();
  ok(opt.length === 2 && /geocoded_location/.test(opt[1]), `⚙️ Ort vom Handy: nur passende Sensoren zur Auswahl (${opt.length - 1})`);
  await card(page).locator('select[data-v="place_sensor"]').selectOption("sensor.handy_geocoded_location"); await page.waitForTimeout(300);
  ok(await page.evaluate(() => window.fake.data.settings.place_sensor) === "sensor.handy_geocoded_location", "⚙️ Ort vom Handy gespeichert");
  await shot(page, "5e-ort-vom-handy");
  ok(!errors.length, "⚙️ Ort vom Handy: keine Fehler" + (errors.length ? ": " + errors.join(" | ") : ""));
  await page.close();
}
{
  const { page, errors } = await open();
  await page.evaluate(() => { document.getElementById("c1")._d.settings.place_sensor = "sensor.handy_geocoded_location"; });
  await click(page, '[data-a="tab"][data-v="monat"]');
  await click(page, '.dayrow[data-a="open"]');
  const first = card(page).locator('[data-a="nplace"]').first();
  ok(await first.getAttribute("data-v") === "Neustadt" && /\bon\b/.test(await first.getAttribute("class")), "📍 Ort vom Handy steht vorne und ist vorgewählt (auch wenn er in keiner Notiz vorkommt)");
  ok(await card(page).locator('[data-a="gpsmark"]').count() === 0, "📍 „Hier merken“ ist weg");
  const ta = card(page).locator('textarea[name="note"]');
  await ta.fill(""); await click(page, '[data-a="nplace"]');
  ok((await ta.inputValue()).startsWith("Neustadt - "), "📍 Antippen schreibt „Neustadt - “ in die Notiz");
  await shot(page, "3c-notiz-ort-vom-handy");
  // 📱 Offline-App: kennt keine Sensoren – der Ort kommt von Home Assistant mit den Daten (place_now)
  await click(page, '[data-a="close"]');
  await page.evaluate(() => { const c = document.getElementById("c1"); c._hass = { ...c._hass, states: {} }; c._d.place_now = "Lünen"; });
  await click(page, '.dayrow[data-a="open"]');
  ok(await card(page).locator('[data-a="nplace"]').first().getAttribute("data-v") === "Lünen", "📱 Offline-App: Ort kommt mit den Daten (ohne Sensoren)");
  ok(!errors.length, "Ort vom Handy: keine Fehler" + (errors.length ? ": " + errors.join(" | ") : ""));
  await page.close();
}
{ // 🔒 ganze Karte gesperrt
  const page = await browser.newPage({ viewport: { width: 520, height: 1000 } });
  await page.goto(base + "#pin-lockall");
  await page.waitForFunction(() => window.ready && document.getElementById("c1").shadowRoot?.querySelector(".pinpad"));
  const t = await card(page).locator("ha-card").innerText();
  ok(/gesperrt/.test(t) && !/Überstunden-Konto/.test(t), "Ganze Karte gesperrt: ohne PIN sieht man nichts");
  await page.close();
}
{ // ⏰ Maskottchen + 🌍 Englisch
  const page = await browser.newPage({ viewport: { width: 520, height: 1000 }, deviceScaleFactor: SHOTS ? 2 : 1 });
  const errors = [];
  page.on("pageerror", (e) => errors.push(e.message));
  await page.goto(base + "#en-mascot");
  await page.waitForFunction(() => window.ready && document.getElementById("c1").shadowRoot?.querySelector(".tabs"));
  await page.waitForTimeout(500);
  ok(await card(page).locator(".mascotbox svg.mascot").count() === 1, "Maskottchen: Wecker oben links");
  const t = await card(page).locator("ha-card").innerText();
  ok(/Today, Wednesday/.test(t) && /Overtime balance/.test(t) && /Arrive/.test(t) && /Leave/.test(t), "Englisch: Heute-Ansicht übersetzt");
  ok(!/Überstunden|Kommen|einstempeln/.test(t), "Englisch: keine deutschen Reste auf Heute");
  await shot(page, "10-englisch-maskottchen");
  ok(!errors.length, "Englisch: keine Fehler" + (errors.length ? ": " + errors.join(" | ") : ""));
  await page.close();
}
{
  const { page, errors } = await open("#empty-light", 390);
  ok(/Los geht's/.test(await card(page).locator("ha-card").innerText()), "Leerer Start zeigt die Einrichtungs-Hilfe");
  await shot(page, "7-start-hell-handy");
  ok(!errors.length, "leer & hell: keine Fehler" + (errors.length ? ": " + errors.join(" | ") : ""));
  await page.close();
}
{ // 👥 zweiter Stundenzettel: jede Nachricht sagt, welcher gemeint ist
  const page = await browser.newPage({ viewport: { width: 520, height: 1000 } });
  const errors = []; page.on("pageerror", (e) => errors.push(e.message));
  await page.goto(base + "#entry2");
  await page.waitForFunction(() => window.ready); await page.waitForTimeout(300);
  await click(page, '.dayrow[data-a="open"], [data-a="tab"][data-v="monat"]');
  await click(page, '[data-a="tab"][data-v="monat"]');
  await click(page, '.dayrow[data-a="open"]');
  await card(page).locator('form[data-form="day"] button[type="submit"]').first().click(); await page.waitForTimeout(200);
  const msgs = await page.evaluate(() => fake.msgs);
  ok(msgs.length >= 2 && msgs.every((m) => m.entry_id === "e2"), `Zweiter Stundenzettel: alle ${msgs.length} Nachrichten mit entry_id`);
  ok(msgs.some((m) => m.type === "stundenzettel/apply"), "Zweiter Stundenzettel: Speichern geht an den richtigen");
  ok(!errors.length, "Zweiter Stundenzettel: keine Fehler" + (errors.length ? ": " + errors.join(" | ") : ""));
  await page.close();
}
{ // 🏝️ Urlaubs-Countdown + 📥 Download-Zahl in den Credits
  const { page, errors } = await open();
  ok(await card(page).locator(".szvac").count() === 0, "Urlaubs-Countdown: kein Urlaub eingetragen → keine Zeile");
  await click(page, '.foot [data-v="guide"]');
  ok(await card(page).locator(".szdl").count() === 1 && await card(page).locator(".szdl").isHidden(), "Download-Zahl: Platzhalter 0 → Zeile bleibt versteckt");
  await page.evaluate(() => { for (const iso of ["2026-11-23", "2026-11-24", "2026-11-25"]) fake.data.days[iso] = { kind: "urlaub", source: "card" }; fake.data.days["2026-11-13"] = { kind: "frei", source: "card" }; send(); });
  await page.waitForTimeout(150);
  await click(page, '[data-a="tab"][data-v="heute"]');
  const vac = await card(page).locator(".szvac").innerText().catch(() => "");
  ok(/noch 11 Arbeitstage bis Urlaub \(ab Mo 23\.11\.\)/.test(vac), `Urlaubs-Countdown: zählt ab morgen nur Arbeitstage, Frei zählt nicht („${vac}“)`);
  await shot(page, "11-urlaubs-countdown");
  ok(!errors.length, "Countdown: keine Fehler" + (errors.length ? ": " + errors.join(" | ") : ""));
  await page.close();
}
{
  const page = await browser.newPage({ viewport: { width: 520, height: 1000 }, deviceScaleFactor: SHOTS ? 2 : 1 });
  const errors = []; page.on("pageerror", (e) => errors.push(e.message)); page.on("console", (m) => { if (m.type() === "error") errors.push(m.text()); });
  const asked = [];
  page.on("request", (r) => asked.push(r.url()));
  await page.route("**/stundenzettel/files/downloads.json*", (r) => r.fulfill({ contentType: "application/json", body: '{"downloads": 1234, "stand": "2026-11-27"}' }));
  await page.clock.setFixedTime(new Date("2026-11-04T10:00:00"));
  await page.goto(base);
  await page.waitForFunction(() => window.ready && document.getElementById("c1").shadowRoot?.querySelector(".tabs")); await page.waitForTimeout(300);
  ok(!asked.some((u) => u.includes("downloads.json")), "Download-Zahl: wird erst geholt, wenn die Credits aufgehen");
  await click(page, '.foot [data-v="guide"]'); await page.waitForTimeout(200);
  await card(page).locator("details.elg-sec:has(.elcredits) > summary").click(); await page.waitForTimeout(150);
  const dl = await card(page).locator(".szdl").innerText().catch(() => "");
  ok(/rund 1\.234 Downloads \(Stand letztes Release\)/.test(dl), `Credits: „${dl}“`);
  ok(!asked.some((u) => /github/.test(u)), "Download-Zahl: kein Aufruf an GitHub");
  if (SHOTS) await card(page).locator("details.elg-sec:has(.elcredits)").screenshot({ path: `${SHOTS}/12-credits-downloads.png` });
  ok(!errors.length, "Download-Zahl: keine Fehler" + (errors.length ? ": " + errors.join(" | ") : ""));
  await page.close();
}
{ // ✅ Tag abschließen: Kommen/Gehen + Notiz-Leiste weg, nur der Eintrag bleibt
  const { page, errors } = await open();
  const ops = () => page.evaluate(() => fake.msgs.filter((m) => m.type === "stundenzettel/apply").flatMap((m) => m.ops));
  ok(await card(page).locator('[data-a="dayclose"]').count() === 0, "Tag abschließen: solange eingestempelt, gibt es den Knopf nicht");
  await click(page, '[data-a="tday"][data-v="-1"]');
  ok(await card(page).locator(".kg").count() === 1 && await card(page).locator(".notebar").count() === 1, "Tag abschließen: vorher Kommen/Gehen und Notiz-Leiste da");
  await shot(page, "13-tag-offen");
  await click(page, '[data-a="dayclose"][data-v="2026-11-03"]');
  ok((await ops()).some((o) => o.type === "set" && o.key === "day_closed" && o.value === "2026-11-03"), "Tag abschließen: merkt sich den Tag in Home Assistant");
  ok(await card(page).locator(".kg").count() === 0 && await card(page).locator(".notebar").count() === 0, "Tag abschließen: Kommen/Gehen und Notiz-Leiste sind weg");
  ok(await card(page).locator('.dayrow[data-d="2026-11-03"]').count() >= 1, "Tag abschließen: der Eintrag bleibt sichtbar");
  ok(await card(page).locator('[data-a="dayclose"][data-v=""]').count() === 1, "Tag abschließen: Knopf „Wieder öffnen“ ist da");
  await shot(page, "14-tag-abgeschlossen");
  await click(page, '[data-a="tday"][data-v="-1"]');
  ok(await card(page).locator(".kg").count() === 1, "Tag abschließen: gilt nur für diesen einen Tag (Vortag hat Kommen/Gehen)");
  await click(page, '[data-a="tday"][data-v="1"]');
  await click(page, '[data-a="dayclose"][data-v=""]');
  ok(await card(page).locator(".kg").count() === 1 && await card(page).locator(".notebar").count() === 1 && (await ops()).some((o) => o.type === "set" && o.key === "day_closed" && o.value === ""), "Wieder öffnen: alles ist zurück");
  ok(!errors.length, "Tag abschließen: keine Fehler" + (errors.length ? ": " + errors.join(" | ") : ""));
  await page.close();
}
{ // ✅ Tag abschließen auf Englisch
  const page = await browser.newPage({ viewport: { width: 520, height: 1000 } });
  const errors = []; page.on("pageerror", (e) => errors.push(e.message));
  await page.clock.setFixedTime(new Date("2026-11-04T10:00:00"));
  await page.goto(base + "#en-mascot");
  await page.waitForFunction(() => window.ready && document.getElementById("c1").shadowRoot?.querySelector(".tabs")); await page.waitForTimeout(400);
  await click(page, '[data-a="tday"][data-v="-1"]');
  const b = await card(page).locator('[data-a="dayclose"]').innerText().catch(() => "");
  ok(/Close day/.test(b), `Englisch: Knopf heißt „${b.trim()}“`);
  ok(!errors.length, "Englisch Tag abschließen: keine Fehler" + (errors.length ? ": " + errors.join(" | ") : ""));
  await page.close();
}
await browser.close();
server.close();
console.log(fails ? `\n❌ ${fails} Prüfungen fehlgeschlagen` : "\n🎉 Alles grün");
process.exit(fails ? 1 : 0);
