#!/usr/bin/env python3
"""webseite_erzeugen.py — erzeugt index.html (Landing-Page) für die Lernhelfer-PDFs.

Redesign: beschreibende Titel statt wiederholter Button-Texte ("Prüfung öffnen" / "als PDF öffnen"),
weniger Button-Gewusel:
  - Blätter  -> eine Karte pro Blatt, Untertitel = Themen aus aufgaben/`% titel:`-Metadaten.
  - Prüfungen -> EINE Karte pro Prüfung (Prüfung + Lösungen gruppiert), Titel aus der
    `.tex`-Datei, zwei kleine Aktionen "Prüfung" / "Lösungen".

Aufruf (Repo-Wurzel): python3 werkzeuge/webseite_erzeugen.py   # überschreibt index.html
"""

from __future__ import annotations

import html
import json
import re
from datetime import date, datetime
from pathlib import Path
from zoneinfo import ZoneInfo

WURZEL = Path(__file__).resolve().parent.parent
OUT = WURZEL / "out"
AUFGABEN = WURZEL / "aufgaben"
PRUF_DIR = WURZEL / "pruefungen"

FACH_NAME = {
    "mathe": "Mathematik",
    "physik": "Physik",
    "chemie": "Chemie",
    "programmierung": "Programmierung (GdP)",
}
FACH_BESCHR = {
    "mathe": "Mathematische Methoden I",
    "physik": "Physik I",
    "chemie": "Chemie",
    "programmierung": "Probeprüfungen als Jupyter-Notebooks (Java-Stoff in Python)",
}

# Fach -> Icon-Schlüssel für die Sektions-Köpfe
FACH_ICON = {
    "mathe": "rechner",
    "physik": "atom",
    "chemie": "flasche",
    "programmierung": "laptop",
}

# Cute Science-Icons (inline SVG, Pink-Palette) — keine externen Bilder nötig.
_SVG = {
    "flasche": """<svg viewBox="0 0 64 64" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="Laborflasche"><rect x="23" y="5" width="18" height="5" rx="2.5" fill="#ff8fab"/><rect x="26" y="8" width="12" height="14" rx="3" fill="#ffc2d1"/><path d="M24 22 h16 l6 24 a14 14 0 0 1 -28 0 z" fill="#ffd6e0" stroke="#fb6f92" stroke-width="2"/><path d="M26 40 h12 l4 8 a10 10 0 0 1 -20 0 z" fill="#fb6f92"/><circle cx="30" cy="34" r="1.6" fill="#fff"/><circle cx="35" cy="30" r="1.2" fill="#fff"/><circle cx="29" cy="46" r="1.8" fill="#5c2a3d"/><circle cx="35" cy="46" r="1.8" fill="#5c2a3d"/><path d="M29 51 q3 2.5 6 0" stroke="#5c2a3d" stroke-width="1.4" fill="none" stroke-linecap="round"/><circle cx="26" cy="49.5" r="2" fill="#ffb3c6"/><circle cx="38" cy="49.5" r="2" fill="#ffb3c6"/></svg>""",
    "atom": """<svg viewBox="0 0 64 64" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="Atom"><ellipse cx="32" cy="32" rx="26" ry="10" fill="none" stroke="#ff8fab" stroke-width="2" transform="rotate(-30 32 32)"/><ellipse cx="32" cy="32" rx="26" ry="10" fill="none" stroke="#fb6f92" stroke-width="2" transform="rotate(30 32 32)"/><ellipse cx="32" cy="32" rx="26" ry="10" fill="none" stroke="#ffc2d1" stroke-width="2"/><circle cx="52" cy="20" r="3" fill="#fb6f92"/><circle cx="14" cy="44" r="3" fill="#ff8fab"/><circle cx="32" cy="22" r="3" fill="#ff5d8f"/><circle cx="32" cy="32" r="9" fill="#ffb3c6" stroke="#fb6f92" stroke-width="2"/><circle cx="29" cy="31" r="1.6" fill="#5c2a3d"/><circle cx="35" cy="31" r="1.6" fill="#5c2a3d"/><path d="M29 35 q3 2.2 6 0" stroke="#5c2a3d" stroke-width="1.3" fill="none" stroke-linecap="round"/><circle cx="26" cy="34" r="1.8" fill="#ffd6e0"/><circle cx="38" cy="34" r="1.8" fill="#ffd6e0"/></svg>""",
    "dna": """<svg viewBox="0 0 64 64" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="DNA"><path d="M20 6 q10 13 0 26 q-10 13 0 26" fill="none" stroke="#fb6f92" stroke-width="3"/><path d="M44 6 q-10 13 0 26 q10 13 0 26" fill="none" stroke="#ff8fab" stroke-width="3"/><g stroke="#ffc2d1" stroke-width="2"><line x1="24" y1="12" x2="40" y2="12"/><line x1="28" y1="22" x2="36" y2="22"/><line x1="30" y1="32" x2="34" y2="32"/><line x1="28" y1="42" x2="36" y2="42"/><line x1="24" y1="52" x2="40" y2="52"/></g><circle cx="50" cy="14" r="2" fill="#ff5d8f"/><circle cx="12" cy="50" r="2" fill="#ff5d8f"/></svg>""",
    "planet": """<svg viewBox="0 0 64 64" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="Planet"><circle cx="32" cy="34" r="16" fill="#ffb3c6" stroke="#fb6f92" stroke-width="2"/><ellipse cx="32" cy="34" rx="26" ry="8" fill="none" stroke="#ff8fab" stroke-width="3" transform="rotate(-18 32 34)"/><circle cx="27" cy="33" r="1.8" fill="#5c2a3d"/><circle cx="37" cy="33" r="1.8" fill="#5c2a3d"/><path d="M28 39 q4 3 8 0" stroke="#5c2a3d" stroke-width="1.4" fill="none" stroke-linecap="round"/><circle cx="23" cy="37" r="2" fill="#ffd6e0"/><circle cx="41" cy="37" r="2" fill="#ffd6e0"/><path d="M10 12 l1.5 3 3 1.5 -3 1.5 -1.5 3 -1.5 -3 -3 -1.5 3 -1.5 z" fill="#ff8fab"/><path d="M52 8 l1.2 2.4 2.4 1.2 -2.4 1.2 -1.2 2.4 -1.2 -2.4 -2.4 -1.2 2.4 -1.2 z" fill="#ffc2d1"/><circle cx="54" cy="26" r="1.5" fill="#ff5d8f"/></svg>""",
    "rechner": """<svg viewBox="0 0 64 64" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="Taschenrechner"><rect x="16" y="8" width="32" height="48" rx="6" fill="#ffc2d1" stroke="#fb6f92" stroke-width="2"/><rect x="20" y="13" width="24" height="12" rx="3" fill="#fff"/><path d="M32 22 c-2.5 -3 -6 -0.5 -6 2 c0 2.5 3 4.5 6 6.5 c3 -2 6 -4 6 -6.5 c0 -2.5 -3.5 -5 -6 -2 z" fill="#fb6f92"/><g fill="#ff8fab"><rect x="21" y="29" width="6" height="6" rx="1.5"/><rect x="29" y="29" width="6" height="6" rx="1.5"/><rect x="37" y="29" width="6" height="6" rx="1.5"/><rect x="21" y="37" width="6" height="6" rx="1.5"/><rect x="29" y="37" width="6" height="6" rx="1.5"/><rect x="37" y="37" width="6" height="6" rx="1.5"/><rect x="21" y="45" width="6" height="6" rx="1.5"/><rect x="29" y="45" width="6" height="6" rx="1.5"/><rect x="37" y="45" width="6" height="6" rx="1.5"/></g></svg>""",
    "mikroskop": """<svg viewBox="0 0 64 64" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="Mikroskop"><rect x="10" y="52" width="44" height="6" rx="3" fill="#ff8fab"/><path d="M44 52 L44 20 Q44 12 36 12 L28 12" fill="none" stroke="#fb6f92" stroke-width="4" stroke-linecap="round"/><rect x="24" y="6" width="10" height="8" rx="3" fill="#ffc2d1" stroke="#fb6f92" stroke-width="2"/><rect x="26" y="12" width="6" height="14" fill="#ffb3c6"/><rect x="26" y="26" width="6" height="6" rx="1" fill="#ff8fab"/><rect x="18" y="34" width="22" height="4" rx="2" fill="#ff8fab"/><rect x="24" y="30" width="10" height="4" rx="1" fill="#fff" stroke="#ffc2d1"/><circle cx="29" cy="32" r="1.5" fill="#fb6f92"/><circle cx="14" cy="49" r="1.5" fill="#fff"/><circle cx="50" cy="46" r="1.5" fill="#fff"/></svg>""",
    "laptop": """<svg viewBox="0 0 64 64" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="Laptop"><rect x="10" y="14" width="44" height="28" rx="4" fill="#ffc2d1" stroke="#fb6f92" stroke-width="2"/><rect x="14" y="18" width="36" height="20" rx="2" fill="#fff"/><g stroke="#fb6f92" stroke-width="2.5" stroke-linecap="round"><line x1="18" y1="23" x2="30" y2="23"/><line x1="18" y1="28" x2="40" y2="28"/><line x1="18" y1="33" x2="26" y2="33"/></g><path d="M32 30 c-1.2 -1.5 -3 -0.3 -3 1 c0 1.2 1.5 2.2 3 3.2 c1.5 -1 3 -2 3 -3.2 c0 -1.3 -1.8 -2.5 -3 -1 z" fill="#fb6f92"/><path d="M8 42 h48 l-4 6 h-40 z" fill="#ff8fab"/></svg>""",
    "sparkle": """<svg viewBox="0 0 24 24" xmlns="http://www.w3.org/2000/svg"><path d="M12 2 l2.2 7.8 L22 12 l-7.8 2.2 L12 22 l-2.2 -7.8 L2 12 l7.8 -2.2 Z" fill="#fff"/></svg>""",
}

HEADER_ICONS = ["flasche", "atom", "dna", "planet", "rechner", "mikroskop"]

_META = re.compile(
    r"Universität|Universitaet|Basel|Arbeitszeit|Bearbeitungszeit|"
    r"Matrikelnummer|Name:|Punkte|Total:|Datum",
    re.I,
)


def _berabeite_center_zeile(zeile: str) -> str:
    """Bereinigt eine zentrierte Titelzeile: entfernt \\, \\[3pt], \\par, {}-Klammern und Grössen-Makros."""
    z = re.sub(r"\\\\\[[^]]*\]?$", "", zeile)   # angehängtes \\[3pt]
    z = re.sub(r"\\\\\*?$", "", z)              # angehängtes \\
    z = re.sub(r"\\par\s*$", "", z)             # angehängtes \par
    z = re.sub(r"\[[0-9.]+\s*(?:pt|em|cm|ex)\]", "", z)  # optionale Spacing-Werte
    z = re.sub(r"[{}]", "", z)
    z = re.sub(r"\\(?:Large|LARGE|large|textbf|bfseries|itshape|small|\s*)", "", z)
    z = z.replace("--", "–").strip()
    return z


def pruefung_titel(fach: str, pruefung_stem: str, tex_pfad: Path | None, notizbuch: bool) -> str:
    """Beschreibender Titel für eine Prüfungs-Gruppe (Prüfung oder Notebook).

    Bevorzugt den letzten nicht-Metadaten-Titel aus der zugehörigen `.tex`-Datei.
    Wenn dieser keinen Prüfungs-Marker enthält (z. B. nur ein Thema), wird der
    Typ aus dem Dateinamen ausgelesen und vorangestellt ("Themeprüfung P11 · …").
    """
    marker = re.compile(r"Prüfung|Pruefung|Klausur|Aussichtspruefung|Aussichtsprüfung", re.I)

    def typ_label(stem: str) -> str:
        m = re.search(r"thema[-_]?[MP]\d+", stem)
        if m:
            return "Themeprüfung " + m.group(0).split("thema")[-1].lstrip("-").upper()
        m = re.search(r"(?:pruefung|aussichtspruefung)[_-]?(\d+)", stem)
        if m:
            kurz = "Aussichtsprüfung" if "aussichts" in stem.lower() else "Übungsprüfung"
            return f"{kurz} {int(m.group(1))}"
        return FACH_NAME.get(fach, fach.capitalize())

    typ = typ_label(pruefung_stem)

    def norm(s: str) -> str:
        return s.replace("Themeprüfung", "Themenprüfung")

    if tex_pfad and tex_pfad.exists() and not notizbuch:
        txt = tex_pfad.read_text(encoding="utf-8", errors="replace")
        m = re.search(r"\\begin\{center\}(.*?)\\end\{center\}", txt, re.S)
        block = m.group(1) if m else ""
        zeilen = []
        for roh in block.splitlines():
            z = _berabeite_center_zeile(roh)
            if not z or z.startswith(("vspace", "medskip", "hspace", "bigskip", "smallskip")) \
                    or _META.search(z):
                continue
            if z.startswith("Einführung in") and len(zeilen) >= 1:
                continue
            zeilen.append(z)
        if zeilen:
            letzte = zeilen[-1]
            if marker.search(letzte):
                return norm(letzte)
            return norm(f"{typ} · {letzte}")
    return norm(typ)


def blatt_themen(fach: str, nummer: int) -> str:
    """Kurzfassung der Blatt-Themen (max. 2, auf Wortgrenze gekürzt) aus den `% titel:`-Metadaten."""
    base = AUFGABEN / fach / f"blatt{nummer:02d}"
    if not base.is_dir():
        return ""
    themen = []
    for tf in sorted(base.glob("*/theorie.tex")):
        erste = Path(tf).read_text(encoding="utf-8", errors="replace").splitlines() or [""]
        zeile = erste[0].strip()
        if not zeile.startswith("%"):
            continue
        wert = zeile.lstrip("%").strip()
        wert = re.sub(r"^titel:\s*", "", wert, flags=re.I)
        wert = re.sub(r"^Blatt\s+\d+,\s*A\S*\s*:?\s*", "", wert, flags=re.I)
        wert = re.sub(r"^A\d+\s*(?:/\s*A\d+\s*)?[:.]?\s*", "", wert, flags=re.I)
        # kompakt: nach "/" oder ":" abschneiden ("Monoisotopische Elemente / A7: Isotope" -> erster Teil)
        wert = re.split(r"[ /]", wert)[0].strip().rstrip(".,;")
        # auf Wortgrenze kürzen
        if len(wert) > 34:
            wert = wert[:34].rsplit(" ", 1)[0].rstrip(" ,-") + "…"
        if wert and wert not in themen:
            themen.append(wert)
        if len(themen) >= 2:
            break
    return " · ".join(themen)


def pruefung_gruppen() -> dict[str, list[dict]]:
    """fach -> gruppierte Prüfungen/Notizbücher (Prüfung+Lösung in eine Gruppe)."""
    erg: dict[str, list[dict]] = {}
    if not PRUF_DIR.is_dir():
        return erg
    gruppen: dict[tuple, dict] = {}
    for q in sorted(PRUF_DIR.rglob("*")):
        if not q.is_file() or q.suffix.lower() not in (".pdf", ".ipynb"):
            continue
        fach = q.parent.name
        stem = q.stem
        kind = "loesung" if "-loesung" in q.name else "pruefung"
        # Basis ohne das Suffix -pruefung/-loesung, aber MIT der laufenden Nummer:
        #  chemie-pruefung-01 -> chemie-01   |  mathe-thema-M1-pruefung -> mathe-thema-M1
        base = re.sub(r"-(?:pruefung|loesung)(-\d+)?$", lambda m: m.group(1) or "", stem)
        schluessel = (fach, base)
        g = gruppen.setdefault(schluessel, {"fach": fach, "base": base, "kind": set()})
        if q.suffix.lower() == ".pdf":
            g.setdefault("pdfs", []).append((kind, q.relative_to(WURZEL).as_posix()))
        else:
            g.setdefault("nbs", []).append((kind, q.relative_to(WURZEL).as_posix()))
    for (fach, base), g in gruppen.items():
        erg.setdefault(fach, []).append(g)
    return erg


def _pruefaktion_label(kind: str, notizbuch: bool) -> str:
    if kind == "loesung":
        return "Lösung" if notizbuch else "Lösungen"
    return "Notebook" if notizbuch else "Prüfung"


def _pruefungen_html(gruppen: dict[str, list[dict]]) -> str:
    if not gruppen:
        return ""
    secs = []
    for fach in sorted(gruppen):
        name = FACH_NAME.get(fach, fach.capitalize())
        karten = []
        for g in gruppen[fach]:
            notizbuch = bool(g.get("nbs")) and not g.get("pdfs")
            quellen = g.get("nbs") if notizbuch else g.get("pdfs", [])
            pruefung = next((p for k, p in quellen if k == "pruefung"), None)
            loesung = next((p for k, p in quellen if k == "loesung"), None)
            pruefung_stem = Path(pruefung).stem if pruefung else g["base"]
            tex = PRUF_DIR / fach / (pruefung_stem + ".tex")
            titel = pruefung_titel(fach, pruefung_stem, tex, notizbuch)
            href = html.escape(pruefung or "")
            # Prüfung zuerst, dann Lösungen (stabile Reihenfolge)
            geordnet = [p for k, p in quellen if k == "pruefung"] + [p for k, p in quellen if k == "loesung"]
            aktionen = "".join(
                f'<a class="pill" href="{html.escape(pfad)}" target="_blank" rel="noopener">'
                f'{_pruefaktion_label("loesung" if "loesung" in pfad else "pruefung", notizbuch)}</a>'
                for pfad in geordnet
            )
            karten.append(
                f'<article class="pruef-card">'
                f'<a class="pruef-title" href="{href}" target="_blank" rel="noopener">{html.escape(titel)}</a>'
                f'<div class="pruef-actions">{aktionen}</div>'
                f'</article>'
            )
        beschr = FACH_BESCHR.get(fach, "")
        beschr_html = f'<p class="beschr">{html.escape(beschr)}</p>' if beschr else ""
        icon = _SVG.get(FACH_ICON.get(fach, "flasche"), "")
        secs.append(
            f'<section class="fach pruefung"><h2><span class="fach-icon">{icon}</span>'
            f'<span class="badge">{html.escape(name)}</span>'
            f'<span class="anz">{len(karten)}</span></h2>{beschr_html}'
            f'<div class="pruef-list">{"".join(karten)}</div></section>'
        )
    return ('<section id="pruefungen"><h2 class="meta-title">Prüfungen &amp; Probeprüfungen</h2>'
            + "".join(secs) + "</section>")


def blatt_sammlung() -> dict[str, dict[int, str]]:
    erg: dict[str, dict[int, str]] = {}
    if not OUT.is_dir():
        return erg
    for f in sorted(OUT.iterdir()):
        if not f.is_dir():
            continue
        subs = {}
        for p in sorted(f.glob("blatt*-lernhelfer.pdf")):
            m = re.match(r"blatt(\d+)-lernhelfer\.pdf", p.name)
            if m:
                subs[int(m.group(1))] = p.relative_to(WURZEL).as_posix()
        if subs:
            erg[f.name] = subs
    return erg


# Prüfungstermine Herbstsemester 2026 — Philosophisch-Naturwissenschaftliche
# Fakultät, „Examenstermine HS 2026 (Stand 04.12.2026)“. Nur die Fächer
# Chemie, GdP, Physik und Mathematik; die beiden Mathematik-I-Termine
# (10548/10551) sind derselbe Prüfungstermin und werden zusammengefasst.
# Zeiten sind Ortszeit Basel (Europe/Zurich).
EXAMEN = [
    ("Physik", "Introduction to Physics I", "2027-01-06", "09:00"),
    ("GdP", "Grundlagen der Programmierung", "2027-01-07", "08:15"),
    ("Physik", "Einführung in die Physik I: Mechanik und Thermodynamik", "2027-01-11", "09:00"),
    ("Chemie", "Grundlagen der organischen Chemie", "2027-01-12", "09:00"),
    ("Mathematik", "Mathematik I für Naturwissenschaften", "2027-01-14", "09:00"),
    ("Chemie", "Einführung in die Chemie", "2027-01-19", "09:00"),
    ("Mathematik", "Mathematische Methoden I", "2027-01-21", "09:00"),
]

_PRUFZEIT_ZONE = ZoneInfo("Europe/Zurich")


def _prufung_termine() -> list[dict]:
    """Prüfungen mit Timestamp und deutschem Datum, nach Termin sortiert."""
    out = []
    for fach, titel, tag, uhr in EXAMEN:
        d = date.fromisoformat(tag)
        hh, mm = (int(x) for x in uhr.split(":"))
        wann = datetime(d.year, d.month, d.day, hh, mm, tzinfo=_PRUFZEIT_ZONE)
        out.append({
            "fach": fach,
            "titel": titel,
            "ts": int(wann.timestamp()),
            "datum": f"{d.day:02d}.{d.month:02d}.{d.year}",
            "uhr": uhr,
        })
    return sorted(out, key=lambda e: e["ts"])


def timer_html() -> str:
    """Kleinen Countdown im Footer: nächste Prüfung + alle anderen."""
    termine = _prufung_termine()
    li = "".join(
        f'<li data-label="{html.escape(e["fach"] + " · " + e["titel"] + " — " + e["datum"] + ", " + e["uhr"], quote=True)}" data-ts="{e["ts"]}">'
        f'<span class="timer-fach">{html.escape(e["fach"])}</span>'
        f'<span class="timer-titel">{html.escape(e["titel"])}</span>'
        f'<span class="timer-rest">–</span></li>'
        for e in termine
    )
    return (
        '<div class="timer" id="timer">'
        '<div class="timer-kopf">Countdown bis zur nächsten Prüfung</div>'
        '<div class="timer-zeit" id="timer-zeit">–</div>'
        '<div class="timer-sub" id="timer-sub"></div>'
        f'<ul class="timer-liste" id="timer-liste">{li}</ul>'
        '</div>'
        '<script>'
        + _timer_js()
        + '</script>'
    )


def _timer_js() -> str:
    return r"""
(function () {
  var zeit = document.getElementById("timer-zeit");
  var sub = document.getElementById("timer-sub");
  var liste = document.getElementById("timer-liste");
  if (!zeit || !sub || !liste) return;
  var items = Array.prototype.slice.call(liste.children);
  function ts(el) { return parseFloat(el.getAttribute("data-ts")) * 1000; }
  var naechste = items.slice().sort(function (a, b) { return ts(a) - ts(b); })[0];
  if (!naechste) return;

  function pad(n) { return (n < 10 ? "0" : "") + n; }

  function tick() {
    var jetzt = Date.now();
    var rest = Math.max(0, Math.ceil((ts(naechste) - jetzt) / 1000));
    var t = Math.floor(rest / 86400);
    var h = Math.floor(rest % 86400 / 3600);
    var m = Math.floor(rest % 3600 / 60);
    var s = rest % 60;
    zeit.textContent = (t > 0 ? t + " T " : "") + pad(h) + ":" + pad(m) + ":" + pad(s);
    sub.textContent = naechste.getAttribute("data-label") || "";

    items.forEach(function (el) {
      var r = Math.max(0, Math.ceil((ts(el) - jetzt) / 1000));
      var d = Math.floor(r / 86400);
      el.querySelector(".timer-rest").textContent = d > 0 ? d + " T" : "heute";
    });
  }

  tick();
  setInterval(tick, 1000);
})();
"""


def baue(blaetter, pruefungen) -> str:
    header_icons = "".join(_SVG[k] for k in HEADER_ICONS)
    fach_html = []
    for fach, subs in blaetter.items():
        name = FACH_NAME.get(fach, fach)
        beschr = FACH_BESCHR.get(fach, "")
        icon = _SVG.get(FACH_ICON.get(fach, "flasche"), "")
        eintraege = ""
        for num in sorted(subs):
            href = html.escape(subs[num])
            themen = blatt_themen(fach, num)
            sub = f'<span class="card-sub">{html.escape(themen)}</span>' if themen else ""
            eintraege += (
                f'<a class="blatt" href="{href}" target="_blank" rel="noopener">'
                f'<span class="card-title">Blatt {num}</span>{sub}</a>\n'
            )
        fach_html.append(
            f'<section class="fach"><h2><span class="fach-icon">{icon}</span>'
            f'<span class="badge">{html.escape(name)}</span></h2>'
            f'{f"<p class=\'beschr\'>{html.escape(beschr)}</p>" if beschr else ""}'
            f'<div class="blatt-list">{eintraege}</div></section>'
        )
    faecher = "\n".join(fach_html)
    pruf_html = _pruefungen_html(pruefungen)
    return f"""<!DOCTYPE html>
<html lang="de-CH">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Lernhelfer — Mathe, Physik, Chemie</title>
<style>
  :root {{ --akzent:#fb6f92; --akzent2:#ff8fab; --bg:#fff0f3; --karte:#fff; --text:#4a2b3a; --muted:#9d6b80; --rand:#ffd6e0; }}
    * {{ box-sizing:border-box; }}
    body {{ margin:0; font-family:-apple-system,Segoe UI,Roboto,Helvetica,Arial,sans-serif;
            background:var(--bg); color:var(--text); line-height:1.5; -webkit-text-size-adjust:100%; }}
    header {{ background:linear-gradient(135deg,#ffb3c6,#fb6f92 55%,#ff8fab); color:#fff;
             padding:2.6rem 1.2rem 2.2rem; text-align:center; position:relative; overflow:hidden; }}
    header h1 {{ margin:0 0 .4rem; font-size:1.9rem; letter-spacing:.01em; }}
    header p {{ margin:0 auto; opacity:.95; font-size:1.05rem; max-width:560px; }}
    .icons {{ display:flex; justify-content:center; gap:1.1rem; margin:1.1rem 0 .3rem; flex-wrap:wrap; }}
    .icons svg {{ width:50px; height:50px; filter:drop-shadow(0 3px 6px rgb(214 51 108/30%)); }}
    .sparkle {{ position:absolute; width:26px; height:26px; opacity:.85; }}
    .s1 {{ top:1.1rem; left:7%; }} .s2 {{ top:2.3rem; right:9%; width:18px; height:18px; }}
    .s3 {{ bottom:1.3rem; left:15%; width:16px; height:16px; opacity:.65; }}
    .s4 {{ bottom:1.9rem; right:15%; width:22px; height:22px; }}
    main {{ max-width:820px; margin:0 auto; padding:1.4rem 1.2rem; }}
    .fach {{ margin:1.9rem 0; }}
    .fach > h2 {{ font-size:1.25rem; margin:0 0 .1rem; color:#6b2d4a; display:flex; align-items:center; gap:.55rem; }}
    .fach-icon {{ display:inline-flex; }}
    .fach-icon svg {{ width:30px; height:30px; }}
    .badge {{ background:linear-gradient(135deg,#fb6f92,#ff8fab); color:#fff; font-size:.72rem; letter-spacing:.04em;
             padding:.18rem .55rem; border-radius:999px; text-transform:uppercase;
             box-shadow:0 2px 6px rgb(251 111 146/35%); }}
    .anz {{ color:#c98aa3; font-weight:600; font-size:.82rem; }}
    .beschr {{ color:var(--muted); font-size:.94rem; margin:0 0 .9rem; }}
    .blatt-list {{ display:grid; grid-template-columns:repeat(auto-fill,minmax(170px,1fr)); gap:.6rem; }}
    a.blatt {{ display:block; background:var(--karte); border:1px solid var(--rand); border-radius:1rem;
               padding:.6rem .75rem; text-decoration:none; color:var(--text); font-weight:600;
               box-shadow:0 2px 6px rgb(251 111 146/8%); transition:transform .06s,box-shadow .15s,border-color .15s; }}
    a.blatt:hover, a.blatt:focus {{ transform:translateY(-2px); box-shadow:0 6px 16px rgb(251 111 146/22%); border-color:var(--akzent); }}
    .card-title {{ display:block; font-size:.96rem; }}
    a.blatt .card-sub {{ display:block; font-weight:400; color:var(--muted); font-size:.72rem; line-height:1.3; margin-top:.18rem; }}
    .meta-title {{ margin:2.4rem 0 .2rem; font-size:1.2rem; color:#6b2d4a; }}
    .pruef-list {{ display:grid; grid-template-columns:repeat(auto-fill,minmax(240px,1fr)); gap:.65rem; }}
    .pruef-card {{ background:var(--karte); border:1px solid var(--rand); border-radius:1rem; padding:.75rem .9rem;
                   box-shadow:0 2px 6px rgb(251 111 146/8%); display:flex; flex-direction:column; gap:.5rem; }}
    .pruef-title {{ color:var(--text); font-weight:700; text-decoration:none; line-height:1.3; }}
    .pruef-title:hover {{ color:var(--akzent); text-decoration:underline; }}
    .pruef-actions {{ display:flex; gap:.4rem; }}
    .pill {{ background:#ffe5ec; color:#d6336c; border:1px solid #ffc2d1; border-radius:999px;
            padding:.22rem .62rem; font-size:.78rem; font-weight:600; text-decoration:none; }}
    .pill:hover {{ background:#ffd6e0; }}
    .timer {{ max-width:640px; margin:0 auto 1rem; background:rgba(255,255,255,.78);
                 border:1px solid var(--rand); border-radius:1rem; padding:.9rem 1rem 1rem; }}
    .timer-kopf {{ font-size:.7rem; letter-spacing:.08em; text-transform:uppercase;
                  color:#c98aa3; font-weight:700; }}
    .timer-zeit {{ font-size:1.7rem; font-weight:700; color:#6b2d4a; margin:.15rem 0 .1rem;
                  font-variant-numeric:tabular-nums; }}
    .timer-sub {{ font-size:.86rem; color:var(--text); }}
    .timer-liste {{ list-style:none; margin:.6rem 0 0; padding:.5rem 0 0; border-top:1px dashed var(--rand);
                  display:grid; gap:.2rem; }}
    .timer-liste li {{ display:flex; gap:.5rem; font-size:.78rem; color:var(--muted); line-height:1.35; }}
    .timer-fach {{ color:#6b2d4a; font-weight:700; min-width:4.6rem; flex:0 0 auto; }}
    .timer-titel {{ flex:1 1 auto; }}
    .timer-rest {{ color:#c98aa3; font-weight:600; white-space:nowrap; font-variant-numeric:tabular-nums; }}
    .timer-foot {{ text-align:center; color:#c98aa3; font-size:.8rem; }}
    footer {{ text-align:center; color:#c98aa3; font-size:.84rem; padding:1.8rem 1rem 2.6rem; }}
</style>
</head>
<body>
<header>
  <svg class="sparkle s1" viewBox="0 0 24 24" xmlns="http://www.w3.org/2000/svg"><path d="M12 2 l2.2 7.8 L22 12 l-7.8 2.2 L12 22 l-2.2 -7.8 L2 12 l7.8 -2.2 Z" fill="#fff"/></svg>
  <svg class="sparkle s2" viewBox="0 0 24 24" xmlns="http://www.w3.org/2000/svg"><path d="M12 2 l2.2 7.8 L22 12 l-7.8 2.2 L12 22 l-2.2 -7.8 L2 12 l7.8 -2.2 Z" fill="#fff"/></svg>
  <svg class="sparkle s3" viewBox="0 0 24 24" xmlns="http://www.w3.org/2000/svg"><path d="M12 2 l2.2 7.8 L22 12 l-7.8 2.2 L12 22 l-2.2 -7.8 L2 12 l7.8 -2.2 Z" fill="#fff"/></svg>
  <svg class="sparkle s4" viewBox="0 0 24 24" xmlns="http://www.w3.org/2000/svg"><path d="M12 2 l2.2 7.8 L22 12 l-7.8 2.2 L12 22 l-2.2 -7.8 L2 12 l7.8 -2.2 Z" fill="#fff"/></svg>
  <div class="icons">{header_icons}</div>
  <h1>Lernhelfer</h1>
  <p>Vollständig gerechnete Übungsblätter und Prüfungen von Mathe, Physik und Chemie — einfach antippen, PDF öffnet direkt.</p>
</header>
<main>
{faecher}
{pruf_html}
</main>
<footer>
  {timer_html()}
  <div class="timer-foot">Neu aufgetauchte Blätter landen automatisch hier.</div>
</footer>
</body>
</html>
"""


def main() -> int:
    blaetter = blatt_sammlung()
    pruefungen = pruefung_gruppen()
    if not blaetter and not pruefungen:
        print("Warnung: keine PDFs/Prüfungen gefunden — Seite wird leer.", file=__import__("sys").stderr)
    (WURZEL / "index.html").write_text(baue(blaetter, pruefungen), encoding="utf-8")
    print(f"index.html geschrieben: {len(blaetter)} Fächer-Blöcke, "
          f"{sum(len(v) for v in blaetter.values())} Blätter, "
          f"{sum(len(v) for v in pruefungen.values())} Prüfungs-/Notebook-Gruppen.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
