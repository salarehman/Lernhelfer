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
import re
from pathlib import Path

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
        secs.append(
            f'<section class="fach pruefung"><h2><span class="badge">{html.escape(name)}</span>'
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


def baue(blaetter, pruefungen) -> str:
    fach_html = []
    for fach, subs in blaetter.items():
        name = FACH_NAME.get(fach, fach)
        beschr = FACH_BESCHR.get(fach, "")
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
            f'<section class="fach"><h2><span class="badge">{html.escape(name)}</span></h2>'
            f'{f"<p class=\\u0022beschr\\u0022>{html.escape(beschr)}</p>" if beschr else ""}'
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
  :root {{ --akzent:#2a6df4; --bg:#f4f6fb; --karte:#fff; --text:#1a2333; }}
  * {{ box-sizing:border-box; }}
  body {{ margin:0; font-family:-apple-system,Segoe UI,Roboto,Helvetica,Arial,sans-serif;
          background:var(--bg); color:var(--text); line-height:1.5; -webkit-text-size-adjust:100%; }}
  header {{ background:linear-gradient(135deg,#1e3a8a,#2a6df4); color:#fff; padding:2.4rem 1.2rem; text-align:center; }}
  header h1 {{ margin:0 0 .4rem; font-size:1.75rem; }}
  header p {{ margin:0 auto; opacity:.94; font-size:1.05rem; max-width:560px; }}
  main {{ max-width:820px; margin:0 auto; padding:1.4rem 1.2rem; }}
  .fach {{ margin:1.9rem 0; }}
  .fach > h2 {{ font-size:1.25rem; margin:0 0 .1rem; color:#23304d; display:flex; align-items:center; gap:.5rem; }}
  .badge {{ background:var(--akzent); color:#fff; font-size:.72rem; letter-spacing:.04em;
           padding:.18rem .55rem; border-radius:999px; text-transform:uppercase; }}
  .anz {{ color:#8a97ad; font-weight:600; font-size:.82rem; }}
  .beschr {{ color:#5b6b82; font-size:.94rem; margin:0 0 .9rem; }}
  .blatt-list {{ display:grid; grid-template-columns:repeat(auto-fill,minmax(170px,1fr)); gap:.6rem; }}
  a.blatt {{ display:block; background:var(--karte); border:1px solid #e2e8f2; border-radius:.7rem;
             padding:.55rem .7rem; text-decoration:none; color:var(--text); font-weight:600;
             box-shadow:0 1px 2px rgb(0 0 0/4%); transition:transform .06s,box-shadow .15s,border-color .15s; }}
  a.blatt:hover, a.blatt:focus {{ transform:translateY(-2px); box-shadow:0 4px 12px rgb(18 52 120/12%); border-color:var(--akzent); }}
  .card-title {{ display:block; font-size:.96rem; }}
  a.blatt .card-sub {{ display:block; font-weight:400; color:#5b6b82; font-size:.72rem; line-height:1.3; margin-top:.18rem; }}
  .meta-title {{ margin:2.4rem 0 .2rem; font-size:1.2rem; color:#23304d; }}
  .pruef-list {{ display:grid; grid-template-columns:repeat(auto-fill,minmax(240px,1fr)); gap:.65rem; }}
  .pruef-card {{ background:var(--karte); border:1px solid #e2e8f2; border-radius:.8rem; padding:.7rem .85rem;
                 box-shadow:0 1px 2px rgb(0 0 0/4%); display:flex; flex-direction:column; gap:.5rem; }}
  .pruef-title {{ color:var(--text); font-weight:700; text-decoration:none; line-height:1.3; }}
  .pruef-title:hover {{ color:var(--akzent); text-decoration:underline; }}
  .pruef-actions {{ display:flex; gap:.4rem; }}
  .pill {{ background:#eef3fc; color:#1c4ed8; border:1px solid #d6e2f5; border-radius:999px;
          padding:.22rem .62rem; font-size:.78rem; font-weight:600; text-decoration:none; }}
  .pill:hover {{ background:#e0eafe; }}
  footer {{ text-align:center; color:#71809a; font-size:.84rem; padding:1.8rem 1rem 2.6rem; }}
</style>
</head>
<body>
<header>
  <h1>Lernhelfer</h1>
  <p>Vollständig gerechnete Übungsblätter und Prüfungen von Mathe, Physik und Chemie — einfach antippen, PDF öffnet direkt.</p>
</header>
<main>
{faecher}
{pruf_html}
</main>
<footer>Neu aufgetauchte Blätter landen automatisch hier.</footer>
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
