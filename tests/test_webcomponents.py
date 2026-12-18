#!/usr/bin/env python3
"""Tests fuer webcomponents.expand (stzh-Datentabellen/-Zwischentitel) — reine stdlib.

Die Fixture bildet die echte Struktur von stadt-zuerich.ch nach (fundsache-Pilot,
verloren.html): die Tabelle steht als JSON in Attributen, Zellen tragen HTML wie
``&lt;strong>`` — mit einem ROHEN «>» im Attributwert, an dem ein naiver
``[^>]*``-Tag-Regex scheitert.

Aufruf: python tests/test_webcomponents.py — Exit 0 = alle Tests gruen.
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from tessera import tabellen  # noqa: E402
from tessera.binding import label_value_mismatch  # noqa: E402
from tessera.verify import extract_text  # noqa: E402
from tessera.webcomponents import expand, table_rows  # noqa: E402

# Gekuerzt aus verloren.html (Stand 2026-10-13), Struktur unveraendert.
DATATABLE = (
    '<stzh-datatable columns="[{&#34;key&#34;:&#34;HFsKX&#34;,&#34;text&#34;:&#34;&lt;strong>'
    "Verkaufswert (VW) in CHF&lt;/strong>&#34;},{&#34;key&#34;:&#34;haOUq&#34;,&#34;text&#34;:"
    '&#34;&lt;strong>Gebühr in  CHF&lt;/strong>&#34;,&#34;align&#34;:&#34;left&#34;}]" '
    'rows="[[{&#34;value&#34;:&#34;Dokumente/Gegenstände/Bargeld bis 50.00&#34;},{&#34;value&#34;:'
    "&#34;5.00&#34;,&#34;align&#34;:&#34;left&#34;}],[{&#34;value&#34;:&#34;über 50.00&#34;},"
    "{&#34;value&#34;:&#34;10.00&#34;}],[{&#34;value&#34;:&#34;über 2'000.00&#34;},{&#34;value&#34;:"
    "&#34;5% des VW&#34;}],[{&#34;value&#34;:&#34;&lt;strong>Zuschlag für Express-Serviceauftrag"
    '&lt;/strong>&#34;},{&#34;value&#34;:&#34;&lt;strong>50.00&lt;/strong>&#34;}]]" hide-search>\n'
    '    <stzh-heading level="2" slot="heading" id="gebuehren_bei_abholung">Gebühren bei Abholung'
    "</stzh-heading>\n</stzh-datatable>"
)
PAGE = f"<html><body><main><p>Einleitung zum Fundbüro.</p>{DATATABLE}<p>Danach.</p></main></body></html>"


def test_datatable_rows_become_self_describing_paragraphs() -> None:
    out = expand(PAGE)
    assert "<stzh-datatable" not in out, out
    assert (
        "<p>Verkaufswert (VW) in CHF: Dokumente/Gegenstände/Bargeld bis 50.00; Gebühr in CHF: 5.00</p>" in out
    ), out
    assert "<p>Verkaufswert (VW) in CHF: über 50.00; Gebühr in CHF: 10.00</p>" in out, out
    assert "Gebühr in CHF: 5% des VW" in out, out
    # Zellen-HTML (<strong>) ist weg, der Text bleibt; doppelte Leerzeichen gestaucht.
    assert "Zuschlag für Express-Serviceauftrag; Gebühr in CHF: 50.00" in out, out
    assert "<strong>" not in out


def test_slot_heading_survives_as_real_heading() -> None:
    out = expand(PAGE)
    assert "<h2>Gebühren bei Abholung</h2>" in out, out
    assert out.index("Gebühren bei Abholung") < out.index("über 50.00")


def test_heading_levels_and_fallback() -> None:
    assert expand('<stzh-heading level="3">A</stzh-heading>') == "<h3>A</h3>"
    assert expand("<stzh-heading>B</stzh-heading>") == "<h2>B</h2>"
    assert expand('<stzh-heading level="9">C</stzh-heading>') == "<h2>C</h2>"


def test_broken_json_and_plain_pages_stay_untouched() -> None:
    broken = '<stzh-datatable columns="[{" rows="[]"></stzh-datatable>'
    assert expand(broken) == broken
    plain = "<html><body><table><tr><td>A</td></tr></table></body></html>"
    assert expand(plain) == plain


def test_cell_text_is_escaped_not_executed() -> None:
    evil = (
        '<stzh-datatable columns="[{&#34;text&#34;:&#34;Kopf&#34;}]" '
        'rows="[[{&#34;value&#34;:&#34;&lt;img src=x onerror=alert(1)&gt; 5 &amp;lt;b&amp;gt;&#34;}]]">'
        "</stzh-datatable>"
    )
    out = expand(evil)
    # Tags in Zellen werden entfernt, entitaetskodiertes Markup bleibt maskierter Text.
    assert "<p>Kopf: 5 &lt;b&gt;</p>" in out, out
    assert "<img" not in out and "onerror" not in out, out


def test_table_quote_now_substantiates_fee_label() -> None:
    # Die aufgeloeste Zeile traegt die Einheit aus dem Spaltenkopf mit: ein Zitat
    # daraus belegt den Betrag fuer das Label<->Wert-Gate.
    quote = "Verkaufswert (VW) in CHF: über 50.00; Gebühr in CHF: 10.00"
    assert label_value_mismatch("Gebühr bei Abholung eines Fundgegenstandes", quote) is None
    # Auch der Drift-Abgleich (verify --online) sieht die Zeile — mit wie ohne trafilatura.
    assert quote in extract_text(PAGE), extract_text(PAGE)


# --- maschinerie-Schreibweise (Umwandlung an der Grenze, tabellen.py) --------

# Randfaelle der Zell-Umwandlung. Die Erwartungen sind am 2026-12-18 mit
# maschinerie-zuerichs `htmlToText` (stadt-zuerich-next/scripts/lib/html-text.mjs)
# auf genau dieser Seite erzeugt und verglichen worden.
EDGE_TABLE = (
    '<stzh-datatable columns="[{&#34;text&#34;:&#34;A&#34;},{&#34;text&#34;:&#34;B&#34;}]" '
    'rows="[[{&#34;value&#34;:&#34;Fr.&lt;strong>30&lt;/strong>.--&#34;},{&#34;value&#34;:'
    "&#34;&lt;p>x&lt;/p>&lt;p>y&amp;nbsp;z&lt;/p>&#34;}],"
    "[{&#34;value&#34;:5},{&#34;value&#34;:&#34;&amp;shy;Teil&amp;ndash;wort &lt;br>neu&#34;}],"
    "[&#34;nackt&#34;,{&#34;value&#34;:&#34;&lt;a href='x'>Link&lt;/a>text&#34;}]]\">"
    "</stzh-datatable>"
)


def test_table_rows_pair_tessera_and_maschinerie_form() -> None:
    rows = table_rows(PAGE)
    pairs = [(r["tessera"], r["maschinerie"]) for r in rows]
    assert (
        "Verkaufswert (VW) in CHF: über 50.00; Gebühr in CHF: 10.00",
        "über 50.00 10.00",
    ) in pairs, pairs
    # Die tessera-Zeile ist genau die, die expand() schreibt.
    for t, _ in pairs:
        assert f"<p>{t}</p>" in expand(PAGE), t
    first = rows[0]
    assert first["teile"] == [
        "Verkaufswert (VW) in CHF: Dokumente/Gegenstände/Bargeld bis 50.00",
        "Gebühr in CHF: 5.00",
    ], first


def test_maschinerie_cells_follow_html_text_mjs() -> None:
    ms = [r["maschinerie"] for r in table_rows(EDGE_TABLE)]
    # Inline-Tags ohne Leerzeichen, Block-Tags trennen; &nbsp;/&shy;/&ndash;;
    # Zahl als Zellwert; Zelle ohne `value` (nackter String) faellt weg.
    assert ms == ["Fr.30.-- x y z", "5 Teil–wort neu", "Linktext"], ms


def test_table_rows_skip_broken_json_and_plain_pages() -> None:
    assert table_rows('<stzh-datatable columns="[{" rows="[]"></stzh-datatable>') == []
    assert table_rows("<html><body><p>ohne Tabelle</p></body></html>") == []


def test_quote_of_whole_rows_is_converted() -> None:
    rows = table_rows(PAGE)
    one = tabellen.to_maschinerie("Verkaufswert (VW) in CHF: über 50.00; Gebühr in CHF: 10.00", rows)
    assert one.converted and not one.problem, one
    assert one.quote == "über 50.00 10.00", one
    # Zwei Zeilen hintereinander, auch ueber einen Zeilenumbruch, mit Text davor.
    two = tabellen.to_maschinerie(
        "Gebühren bei Abholung Verkaufswert (VW) in CHF: über 50.00; Gebühr in CHF: 10.00\n"
        "Verkaufswert (VW) in CHF: über 2'000.00; Gebühr in CHF: 5% des VW",
        rows,
    )
    assert two.quote == "Gebühren bei Abholung über 50.00 10.00 über 2'000.00 5% des VW", two


def test_partial_row_is_flagged_not_guessed() -> None:
    rows = table_rows(PAGE)
    part = tabellen.to_maschinerie("Gebühr in CHF: 10.00", rows)
    assert not part.converted and part.problem, part
    assert part.quote == "Gebühr in CHF: 10.00"  # unveraendert
    # Andere Typografie als auf der Seite: nicht ersetzen, melden.
    typo = tabellen.to_maschinerie("Verkaufswert (VW) in CHF: über 50.00;  Gebühr in CHF:  10.00", rows)
    assert typo.converted, typo  # nur Leerraum weicht ab -> umwandelbar
    other = tabellen.to_maschinerie("Verkaufswert (VW) in CHF: über 50.00, Gebühr in CHF: 10.00", rows)
    assert other.problem and not other.converted, other


def test_non_table_quote_untouched() -> None:
    rows = table_rows(PAGE)
    plain = tabellen.to_maschinerie("Einleitung zum Fundbüro.", rows)
    assert not plain.is_table and plain.quote == "Einleitung zum Fundbüro."
    assert not tabellen.to_maschinerie(
        "Verkaufswert (VW) in CHF: über 50.00; Gebühr in CHF: 10.00", None
    ).is_table


def test_lost_unit_is_reported() -> None:
    rows = table_rows(PAGE)
    # «CHF» stand nur im Spaltenkopf: nach der Umwandlung belegt das Zitat keinen Betrag mehr.
    res = tabellen.to_maschinerie("Verkaufswert (VW) in CHF: über 50.00; Gebühr in CHF: 10.00", rows)
    assert res.unit_lost, res
    with_unit = [
        {
            "tessera": "Herkunft: EU/EFTA; Erwachsene: Fr. 72.--",
            "maschinerie": "EU/EFTA Fr. 72.--",
            "teile": [],
        }
    ]
    assert not tabellen.to_maschinerie("Herkunft: EU/EFTA; Erwachsene: Fr. 72.--", with_unit).unit_lost


def test_sidecar_roundtrip() -> None:
    import tempfile

    with tempfile.TemporaryDirectory() as tmp:
        raw = Path(tmp)
        assert tabellen.load("x", raw) is None  # alter Crawl: keine Datei
        url = "https://www.stadt-zuerich.ch/a/b.html"
        tabellen.save("x", {url: table_rows(PAGE), "https://www.stadt-zuerich.ch/leer.html": []}, raw)
        data = tabellen.load("x", raw)
        assert data is not None and list(data) == [url], data
        assert tabellen.page_key(url + "#anker") in data


def main() -> int:
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_")]
    failed = 0
    for t in tests:
        try:
            t()
            print(f"[PASS] {t.__name__}")
        except AssertionError as exc:
            failed += 1
            print(f"[FAIL] {t.__name__}: {exc}")
    print(f"\n{len(tests) - failed}/{len(tests)} Tests gruen.")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
