#!/usr/bin/env python3
"""Prüft die Gliederung des Fragenkatalogs (nur Standardbibliothek).

Aufruf: python3 tools/check_catalogue.py [index.adoc] [anchors.txt]

Aufbau: == Gruppe, === Thema, ==== Frage. Vor jeder Überschrift steht ihre feste Kennung
[#kennung], am Ende der Frage stehen die Kennzeichen:

  [#shell-umleiten]
  ==== Ausgabe umleiten [.badge.foundation]#Foundation# [.badge.matura]#Matura 28#

Fehler verhindern die Veröffentlichung (Exit-Code 1). Fehlende Lösungen werden nur
aufgelistet, außer bei den Voraussetzungen.
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PREREQUISITES = "voraussetzungen"
OUTSIDE = "ausserhalb-von-syp"
GROUPS = [PREREQUISITES, "jahrgang-3", "jahrgang-4", "jahrgang-5", OUTSIDE]
MATURA_QUESTIONS = 31  # Ausgabe 2026, siehe catalogue.yaml in curriculum-syp3

BADGE = re.compile(r"\s*\[\.badge\.(\w+)\]#([^#]*)#")
ID = re.compile(r"^\[#([^\],.%]+)\]$")
INLINE_ID = re.compile(r"\[\[([^\],]+)\]\]")
SOLUTION = re.compile(r"^\.Lösung\b")


def parse(text):
    """Liefert (Überschriften, alle Kennungen). Überschriften in Codeblöcken zählen nicht."""
    headings, ids = [], []
    fence = pending = current = None
    in_solution = False
    for no, raw in enumerate(text.splitlines(), start=1):
        line = raw.strip()
        if fence:
            if line == fence:
                fence = None
            elif in_solution and line:
                current["solution"] = True
            continue
        if re.fullmatch(r"-{4,}|\.{4,}", line):
            fence = line
            continue
        ids += INLINE_ID.findall(raw)
        m = ID.match(line)
        if m:
            pending = m.group(1)
            ids.append(pending)
            continue
        m = re.match(r"^(={2,4})\s+(\S.*)$", raw)
        if m:
            title = m.group(2)
            current = {"level": len(m.group(1)), "id": pending, "line": no,
                       "title": BADGE.sub("", title).strip(),
                       "badges": BADGE.findall(title), "solution": False}
            headings.append(current)
            pending, in_solution = None, False
            continue
        if line:
            pending = None
        if SOLUTION.match(line):
            in_solution = True
        elif (in_solution and line and not re.fullmatch(r"={4,}|\[[^\]]*\]", line)
              and not line.startswith("//")):
            current["solution"] = True
    return headings, ids


def check(text, anchors=()):
    """Liefert (Fehler, SYP-Fragen ohne Lösung, Anzahl der Fragen je Gruppe)."""
    headings, ids = parse(text)
    errors, missing, counts = [], [], {g: 0 for g in GROUPS}
    group = topic = None
    order = []
    for h in headings:
        where = f"Zeile {h['line']}: {h['title']}"
        if not h["id"]:
            errors.append(f"{where}: Kennung [#...] fehlt")
        if h["level"] == 2:
            group, topic = (h["id"] if h["id"] in GROUPS else None), None
            if group:
                order.append(group)
            continue
        if h["level"] == 3:
            topic = h
            if h["badges"]:
                errors.append(f"{where}: Fragen stehen auf Ebene ====, nicht ===")
            continue
        if not group or not topic:
            errors.append(f"{where}: Frage steht nicht in einer Gruppe und einem Thema")
            continue
        counts[group] += 1
        levels = [k for k, _ in h["badges"] if k in ("foundation", "advanced")]
        for kind, label in h["badges"]:
            if kind == "matura":
                if not re.fullmatch(r"Matura \d+(, \d+)*", label):
                    errors.append(f"{where}: Matura-Kennzeichen darf nur Nummern enthalten: {label!r}")
                    continue
                bad = [n for n in re.findall(r"\d+", label) if not 1 <= int(n) <= MATURA_QUESTIONS]
                if bad:
                    errors.append(f"{where}: Maturanummer {', '.join(bad)} gibt es nicht")
            elif kind not in ("foundation", "advanced"):
                errors.append(f"{where}: unbekanntes Kennzeichen {kind!r}")
        if "[.badge" in h["title"]:
            errors.append(f"{where}: Kennzeichen ist nicht mit # abgeschlossen")
        if group == OUTSIDE:
            continue
        if len(levels) != 1:
            errors.append(f"{where}: genau eine Stufe nötig (Foundation oder Advanced)")
        if not h["solution"]:
            if group == PREREQUISITES:
                errors.append(f"{where}: Voraussetzungen brauchen eine Lösung")
            else:
                missing.append(where)
    if order != GROUPS:
        errors.append(f"Gruppen müssen genau so aufeinander folgen: {', '.join(GROUPS)}")
    errors += [f"Kennung {i} kommt mehrfach vor" for i in sorted({i for i in ids if ids.count(i) > 1})]
    errors += [f"zugesagte Adresse #{a} fehlt" for a in anchors if a not in ids]
    return errors, missing, counts


def main():
    source = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "asciidocs/docs/index.adoc"
    frozen = Path(sys.argv[2]) if len(sys.argv) > 2 else ROOT / "tools/anchors.txt"
    errors, missing, counts = check(source.read_text(encoding="utf-8"),
                                    frozen.read_text(encoding="utf-8").split())
    print(", ".join(f"{g}: {n}" for g, n in counts.items()), f"(gesamt {sum(counts.values())})")
    if missing:
        print(f"Ohne Lösung ({len(missing)}):")
        for m in missing:
            print("  -", m)
    if errors:
        print(f"FEHLER ({len(errors)}):")
        for e in errors:
            print("  -", e)
        return 1
    print("OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
