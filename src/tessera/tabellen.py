"""Tabellenzitate an der Grenze zu maschinerie-zuerich umwandeln. Nur stdlib.

tessera schreibt eine Zeile einer stzh-Datentabelle als «Kopf: Zelle; Kopf: Zelle»
(`webcomponents.expand`): jeder Betrag traegt seinen Spaltenkopf, das
Label<->Wert-Gate findet darin die Einheit. maschinerie-zuerich liest dieselbe
Zeile als «Zelle Zelle» ohne Koepfe, und sein Referenzen-Gate prueft Zitate
woertlich gegen diesen Text. Ein tessera-Tabellenzitat besteht dort darum nie,
und ein Tabellen-Beleg der Handdatei ist fuer den Abgleich nie wiederzufinden.

Darum gilt: **intern bleibt die tessera-Schreibweise** (Grounding-Gate,
Label<->Wert-Gate, `verify`, `out/<id>.json`). Nur was mit einer Handdatei
verglichen oder an maschinerie geliefert wird, bekommt die maschinerie-
Schreibweise.

Umgewandelt wird per **Nachschlagen statt Raten**: `crawl` legt je Seite die
Zeilenpaare (tessera, maschinerie) aus `webcomponents.table_rows` in
`reports/raw/<id>/tabellen.json` ab (lokal, git-ignoriert wie die Seitentexte).
`to_maschinerie` ersetzt jede vollstaendige tessera-Zeile im Zitat durch ihre
maschinerie-Zeile — nur, wenn sie dort bis auf Leerraum unveraendert steht.
Steckt im Zitat nur ein Teil einer Zeile (oder eine Zeile mit anderer
Typografie), wird nichts ersetzt und das Zitat als nicht umwandelbar gemeldet.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urldefrag

from .binding import BINDING_VALUE
from .grounding import normalize

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "reports" / "raw"
FILENAME = "tabellen.json"

# Rows je Seite: {"tessera": str, "maschinerie": str, "teile": [str]}
Rows = list[dict]


def page_key(url: object) -> str:
    """Seite ohne Fragment und Trailing-Slash (wie `merge.ref_key`)."""
    return urldefrag(str(url or "").strip())[0].rstrip("/")


def path_for(proc_id: str, raw_dir: Path = RAW) -> Path:
    return raw_dir / proc_id / FILENAME


def save(proc_id: str, by_url: dict[str, Rows], raw_dir: Path = RAW) -> Path:
    path = path_for(proc_id, raw_dir)
    path.parent.mkdir(parents=True, exist_ok=True)
    data = {page_key(u): rows for u, rows in by_url.items() if rows}
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return path


def load(proc_id: str, raw_dir: Path = RAW) -> dict[str, Rows] | None:
    """Zeilenpaare je Seite, oder None ohne Datei (Crawl vor dieser Funktion)."""
    path = path_for(proc_id, raw_dir)
    if not path.exists():
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except ValueError:
        return None
    if not isinstance(data, dict):
        return None
    return {page_key(k): v for k, v in data.items() if isinstance(v, list)}


@dataclass
class Umwandlung:
    """Ergebnis fuer ein Zitat."""

    quote: str  # maschinerie-Schreibweise (oder unveraendert)
    converted: bool = False  # mindestens eine Tabellenzeile ersetzt
    problem: str = ""  # nicht (vollstaendig) umwandelbar — von Hand pruefen
    unit_lost: bool = False  # Zitat belegte einen Wert, nach der Umwandlung nicht mehr

    @property
    def is_table(self) -> bool:
        return self.converted or bool(self.problem)


def _tolerant(text: str) -> re.Pattern[str]:
    """Muster fuer `text`, das nur beim Leerraum nachgibt."""
    return re.compile(r"\s+".join(re.escape(tok) for tok in text.split()))


def to_maschinerie(quote: str, rows: Rows | None) -> Umwandlung:
    """Tabellenzeilen im Zitat in die maschinerie-Schreibweise bringen.

    Zitate ohne Tabellenzeile bleiben unveraendert (`is_table` False)."""
    if not isinstance(quote, str) or not quote.strip() or not rows:
        return Umwandlung(quote=quote)
    pairs = [
        r
        for r in rows
        if isinstance(r, dict) and isinstance(r.get("tessera"), str) and isinstance(r.get("maschinerie"), str)
    ]
    # Laengste zuerst: eine kurze Zeile kann Teil einer laengeren sein.
    pairs.sort(key=lambda r: len(r["tessera"]), reverse=True)

    spans: list[tuple[int, int, str]] = []
    for r in pairs:
        if not r["tessera"].strip():
            continue
        for m in _tolerant(r["tessera"]).finditer(quote):
            if any(m.start() < e and s < m.end() for s, e, _ in spans):
                continue
            spans.append((m.start(), m.end(), r["maschinerie"]))
    spans.sort()

    out, rest, pos = [], [], 0
    for s, e, repl in spans:
        out.append(quote[pos:s])
        rest.append(quote[pos:s])
        out.append(repl)
        pos = e
    out.append(quote[pos:])
    rest.append(quote[pos:])
    # Leerraum stauchen wie maschinerie (`normWs`): Zeilen einer Tabelle stehen
    # dort durch Leerzeichen getrennt hintereinander.
    converted_quote = re.sub(r"\s+", " ", "".join(out)).strip()

    # Was nach dem Ersetzen bleibt, darf keine Tabellenzeile und keinen Teil
    # «Kopf: Zelle» mehr enthalten — sonst ist das Zitat nur halb umgewandelt.
    leftover = normalize(" ".join(rest))
    problem = ""
    for r in pairs:
        if normalize(r["tessera"]) and normalize(r["tessera"]) in leftover:
            problem = "Tabellenzeile mit abweichender Schreibweise im Zitat"
            break
        if any(normalize(t) and normalize(t) in leftover for t in r.get("teile") or [] if isinstance(t, str)):
            problem = "nur ein Teil einer Tabellenzeile im Zitat"
            break
    if problem:
        return Umwandlung(quote=quote, problem=problem)
    if not spans:
        return Umwandlung(quote=quote)
    unit_lost = bool(BINDING_VALUE.search(quote)) and not BINDING_VALUE.search(converted_quote)
    return Umwandlung(quote=converted_quote, converted=True, unit_lost=unit_lost)
