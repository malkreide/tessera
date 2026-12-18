"""Web-Komponenten des Stadt-Zuerich-Designsystems vor der Text-Extraktion
aufloesen. Nur stdlib.

stadt-zuerich.ch rendert Tabellen und Zwischentitel als Custom Elements, die
erst das JavaScript im Browser zu sichtbarem HTML macht:

* ``<stzh-datatable columns="[JSON]" rows="[JSON]">`` — die Tabelle steht als
  JSON in Attributen. trafilatura sieht kein ``<table>`` und verwirft sie samt
  Inhalt. Im fundsache-Pilot fehlte so die ganze Gebuehrentabelle («Gebuehren
  bei Abholung»), ebenso ein Rechenbeispiel auf kita-platz/faq.html.
* ``<stzh-heading level="2">`` — Zwischentitel; trafilatura verwirft sie als
  unbekannte Elemente, der Abschnittskontext («Gebuehren bei Abholung») ginge
  verloren.

`expand` ersetzt beide durch gewoehnliches HTML, BEVOR trafilatura laeuft:

* jede Tabellenzeile wird ein Absatz «Spaltenkopf: Zelle; Spaltenkopf: Zelle»
  (so liest auch ein Screenreader eine Tabelle vor). Jedes Textstueck stammt
  woertlich von der Seite; nur die Spaltenkoepfe wiederholen sich je Zeile. So
  bleibt eine Zelle mit ihrer Einheit zitierbar («Gebühr in CHF: 10.00») — in
  einer Markdown-Tabelle stuende die Waehrung nur im Kopf, und das Label<->Wert-
  Gate fände im Zitat keinen Betrag.
* ``<stzh-heading level=N>`` wird ``<hN>``.

Unlesbares JSON laesst das Element unveraendert (kein Raten, kein Abbruch).
"""

from __future__ import annotations

import html
import json
import re

# Attribute duerfen ein rohes «>» enthalten (``&lt;strong>`` im JSON) — darum
# werden gequotete Werte als Ganzes uebersprungen statt an «>» zu enden.
_ATTRS = r"""((?:[^>"']|"[^"]*"|'[^']*')*)"""
_DATATABLE = re.compile(rf"<stzh-datatable\b{_ATTRS}>(.*?)</stzh-datatable\s*>", re.S | re.I)
_HEADING = re.compile(rf"<stzh-heading\b{_ATTRS}>(.*?)</stzh-heading\s*>", re.S | re.I)
_ATTR = re.compile(r"""([\w-]+)\s*=\s*(?:"([^"]*)"|'([^']*)')""")
_TAG = re.compile(r"<[^>]+>")
_WS = re.compile(r"\s+")

CELL_SEP = "; "


def _attrs(raw: str) -> dict[str, str]:
    return {m.group(1).lower(): html.unescape(m.group(2) or m.group(3) or "") for m in _ATTR.finditer(raw)}


def _text(fragment: object) -> str:
    """Zelleninhalt (darf HTML wie <strong> tragen) -> reiner, gestauchter Text."""
    if not isinstance(fragment, str):
        return ""
    return _WS.sub(" ", html.unescape(_TAG.sub(" ", fragment))).strip()


def _row_paragraphs(columns: list, rows: list) -> list[str]:
    heads = [_text(c.get("text")) if isinstance(c, dict) else "" for c in columns]
    out: list[str] = []
    for row in rows:
        if not isinstance(row, list):
            continue
        parts = []
        for i, cell in enumerate(row):
            value = _text(cell.get("value")) if isinstance(cell, dict) else _text(cell)
            if not value:
                continue
            head = heads[i] if i < len(heads) else ""
            parts.append(f"{head}: {value}" if head else value)
        if parts:
            out.append(CELL_SEP.join(parts))
    return out


# --- maschinerie-Schreibweise derselben Tabelle --------------------------------
# maschinerie-zuerich liest eine stzh-Datentabelle anders als tessera
# (stadt-zuerich-next/scripts/lib/html-text.mjs, `datatableText`): je Tabellenzeile
# eine Textzeile, die Zellen durch Leerzeichen getrennt, ohne Spaltenkoepfe. Das
# Referenzen-Gate dort prueft Zitate woertlich gegen diesen Text. Die Funktionen
# hier bilden die Regeln von `htmlToText`/`cellText` nach, damit tessera zu jeder
# eigenen Tabellenzeile die Zeile kennt, die maschinerie sieht (`table_rows`).
# Aendert maschinerie seine Regeln, zeigt sich das am roten Referenzen-Gate.

_MS_NAMED = {
    "amp": "&", "lt": "<", "gt": ">", "quot": '"', "apos": "'", "nbsp": "\u00a0", "shy": "",
    "laquo": "«", "raquo": "»", "ndash": "–", "mdash": "—", "hellip": "…", "deg": "°",
    "euro": "€", "rsquo": "’", "lsquo": "‘", "ldquo": "“", "rdquo": "”", "sbquo": "‚",
    "auml": "ä", "ouml": "ö", "uuml": "ü", "Auml": "Ä", "Ouml": "Ö", "Uuml": "Ü", "szlig": "ß",
    "eacute": "é", "egrave": "è", "agrave": "à", "acirc": "â", "ccedil": "ç", "ugrave": "ù",
}  # fmt: skip
_MS_INLINE = re.compile(
    r"</?(?:a|abbr|b|bdi|bdo|cite|code|data|del|dfn|em|font|i|ins|kbd|mark|q|s|samp|small|span|"
    r"strong|sub|sup|time|u|var|wbr|stzh-link)\b(?:[^>\"]|\"[^\"]*\")*>",
    re.I,
)
_MS_STZH_OPEN = re.compile(r'<(stzh-[a-z0-9-]+)\b((?:[^>"]|"[^"]*")*)>', re.I)
_MS_BLOCK_CLOSE = re.compile(
    r"</(p|div|li|ul|ol|h[1-6]|tr|table|section|article|header|footer|main|nav|dd|dt)\s*>", re.I
)
_MS_LINE_WS = re.compile(r"[ \t\f\v]+")


def _ms_decode(s: str) -> str:
    """`decodeEntities` aus html-text.mjs: numerische Entitaeten und eine feste
    Liste benannter; unbekannte bleiben stehen (anders als html.unescape)."""
    s = re.sub(r"&#x([0-9a-f]+);", lambda m: chr(int(m.group(1), 16)), s, flags=re.I)
    s = re.sub(r"&#(\d+);", lambda m: chr(int(m.group(1))), s)

    def named(m: re.Match) -> str:
        n = m.group(1)
        return _MS_NAMED.get(n, _MS_NAMED.get(n.lower(), m.group(0)))

    return re.sub(r"&([a-zA-Z]+);", named, s)


def _ms_cell(value: object) -> str:
    """`cellText` aus html-text.mjs: Zellinhalt als HTML lesen, Leerraum stauchen."""
    if value is None:
        s = ""
    elif isinstance(value, bool):
        s = "true" if value else "false"
    elif isinstance(value, float) and value.is_integer():
        s = str(int(value))
    else:
        s = str(value)
    s = re.sub(r"<!--[\s\S]*?-->", " ", s)
    s = re.sub(r"<(script|style|noscript|template|svg)\b[\s\S]*?</\1>", " ", s, flags=re.I)
    s = _MS_INLINE.sub("", s)
    s = _MS_STZH_OPEN.sub(" ", s)
    s = _MS_BLOCK_CLOSE.sub("\n", s)
    s = re.sub(r"<br\s*/?>", "\n", s, flags=re.I)
    s = re.sub(r"<[^>]+>", " ", s)
    s = _ms_decode(s)
    lines = [_MS_LINE_WS.sub(" ", line).strip() for line in s.split("\n")]
    return _WS.sub(" ", " ".join(line for line in lines if line)).strip()


def _ms_json_attr(raw_attrs: str, name: str) -> object:
    m = re.search(rf'(?:^|\s){name}="([^"]*)"', raw_attrs, re.I)
    if not m:
        return None
    try:
        return json.loads(_ms_decode(m.group(1)))
    except ValueError:
        return None


def table_rows(raw_html: str) -> list[dict]:
    """Je Tabellenzeile aller stzh-Datentabellen: die tessera-Zeile (wie `expand`
    sie schreibt), die maschinerie-Zeile derselben Zellen und die Teile mit
    Spaltenkopf («Kopf: Zelle») — fuer `tabellen.to_maschinerie`.

    Zeilen, die eine der beiden Schreibweisen leer liesse, fehlen; unlesbares
    JSON ueberspringt die Tabelle (kein Raten)."""
    out: list[dict] = []
    for m in _DATATABLE.finditer(raw_html):
        attrs = _attrs(m.group(1))
        try:
            columns = json.loads(attrs.get("columns", "[]"))
            rows = json.loads(attrs.get("rows", "[]"))
        except ValueError:
            continue
        ms_rows = _ms_json_attr(m.group(1), "rows")
        if not isinstance(columns, list) or not isinstance(rows, list) or not isinstance(ms_rows, list):
            continue
        heads = [_text(c.get("text")) if isinstance(c, dict) else "" for c in columns]
        for row, ms_row in zip(rows, ms_rows, strict=False):
            if not isinstance(row, list) or not isinstance(ms_row, list):
                continue
            parts, headed = [], []
            for i, cell in enumerate(row):
                value = _text(cell.get("value")) if isinstance(cell, dict) else _text(cell)
                if not value:
                    continue
                head = heads[i] if i < len(heads) else ""
                parts.append(f"{head}: {value}" if head else value)
                if head:
                    headed.append(f"{head}: {value}")
            ms_cells = [_ms_cell(c.get("value")) if isinstance(c, dict) else "" for c in ms_row]
            tessera, maschinerie = CELL_SEP.join(parts), " ".join(c for c in ms_cells if c)
            if tessera and maschinerie:
                out.append({"tessera": tessera, "maschinerie": maschinerie, "teile": headed})
    return out


def _expand_datatable(m: re.Match) -> str:
    attrs = _attrs(m.group(1))
    try:
        columns = json.loads(attrs.get("columns", "[]"))
        rows = json.loads(attrs.get("rows", "[]"))
    except ValueError:
        return m.group(0)
    if not isinstance(columns, list) or not isinstance(rows, list):
        return m.group(0)
    paragraphs = "".join(f"<p>{html.escape(p, quote=False)}</p>" for p in _row_paragraphs(columns, rows))
    # Slot-Inhalt (typisch die Tabellen-Ueberschrift) bleibt vor der Tabelle stehen.
    return f"{m.group(2)}<div>{paragraphs}</div>"


def _expand_heading(m: re.Match) -> str:
    level = _attrs(m.group(1)).get("level", "2")
    n = int(level) if level.isdigit() and 1 <= int(level) <= 6 else 2
    return f"<h{n}>{m.group(2)}</h{n}>"


def expand(raw_html: str) -> str:
    """stzh-Datentabellen und -Zwischentitel in gewoehnliches HTML aufloesen."""
    if "stzh-" not in raw_html:
        return raw_html
    # Tabellen zuerst: ihre Ueberschrift steckt als stzh-heading im Slot.
    return _HEADING.sub(_expand_heading, _DATATABLE.sub(_expand_datatable, raw_html))
