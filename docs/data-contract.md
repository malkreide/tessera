# Datenvertrag: Tessera → Maschinerie Zürich

> **Status: Abgeglichen auf das kanonische v0-Schema.** Die kanonische Fassung ist
> `docs/process-data-contract.md` im Repo `maschinerie-zuerich` (v0, gemergt). Dieser
> Vertrag hier ist **nicht** kanonisch; er ist darauf abgeglichen. Bei Abweichung
> gilt maschinerie-zuerich – dann stoppen und fragen. Siehe Abschnitt
> «Abgleich mit dem kanonischen Schema» unten.

Dieser Vertrag definiert das Format, das Tessera produziert und die Maschinerie
konsumiert. Er ist die einzige Schnittstelle zwischen den beiden Repos – Änderungen
hier sind Breaking Changes und müssen in beiden Repos nachgezogen und versioniert
werden.

## Grundsätze

1. **«Link, don't assert».** Rechtlich bindende Werte (Fristen, Gebühren,
   Rekursfristen) erscheinen **nur** als `references` (Label + Link), nie als
   gerenderter autoritativer Wert in einem Schritt-Label.
2. **Belegbarkeit.** Jeder Schritt und jede Referenz trägt eine `source_quote`, die
   wörtlich in der Quelle auffindbar sein muss. Nicht belegbare Elemente werden vor
   der Ausgabe verworfen.
3. **Provenienz.** Jeder Prozess trägt Quell-URL, Abrufdatum und einen
   Inoffiziell-Hinweis.
4. **Versionierung.** Jedes Objekt trägt `schema_version` (SemVer).

## Objekt `Process`

| Feld | Typ | Pflicht | Anmerkung |
|---|---|---|---|
| `schema_version` | string (SemVer) | ja | z.B. `"0.2.0"` (kanonisch seit maschinerie-zuerich#333) |
| `id` | string (kebab-case) | ja | z.B. `"hund-anmelden"` |
| `lebenslage_ref` | string | ja | Schlüssel der bestehenden Lebenslage in der Maschinerie |
| `title` | i18n-Objekt | ja | `{de, en, fr, it, ls}` – `ls` = Leichte Sprache; `de` Pflicht |
| `target_audience` | enum | ja | eCH-0073: `bevoelkerung` \| `wirtschaft` \| `behoerden` |
| `preconditions` | `i18n[]` | nein | Liste von i18n-Objekten – Vorbedingungen (eCH-0073) |
| `steps` | `Step[]` | ja | siehe unten |
| `references` | `Reference[]` | nein | bindende Werte als Links (siehe unten) |
| `source_url` | string (URL) | ja | Originalseite der Behörde |
| `retrieved_at` | string (ISO 8601) | ja | tagesgenaues Datum (z.B. `"2026-06-09"`) oder Zeitstempel |
| `disclaimer_key` | string | ja | i18n-Key des Inoffiziell-Hinweises |

## Objekt `Step`

| Feld | Typ | Pflicht | Anmerkung |
|---|---|---|---|
| `step_id` | integer | ja | eindeutig je Prozess (Knoten im Graph) |
| `actor` | string | ja | handelnde Behörde oder Bürger:in |
| `label` | i18n-Objekt | ja | Schritt-Bezeichnung; **keine bindenden Zahlen** |
| `depends_on` | `(integer \| {step_id, condition?})[]` | ja | Vorgänger (Kanten); leer = Start. `condition` ist ein i18n-Objekt |
| `reference_ids` | integer[] | nein | Verweise auf `references` (z.B. zugehörige Frist) |

Additive Step-Felder (optional, siehe «Additive kanonische Felder»):
`type`, `description` (i18n, Kardinalregel-Lint), `documents`, `source_id`, `loops_back_to`.

## Objekt `Reference` (hier liegen Fristen, Gebühren, Rekursfristen)

| Feld | Typ | Pflicht | Anmerkung |
|---|---|---|---|
| `reference_id` | integer | ja | eindeutig je Prozess |
| `label` | i18n-Objekt | ja | z.B. «Rekursfrist» – **ohne** die Zahl als behaupteten Fakt |
| `source_url` | string (URL) | ja | Deep-Link auf die exakte Stelle der Originalseite |
| `source_quote` | string | ja* | wörtliche Belegstelle; *Pflicht bei `status: verifiziert` (Grounding-Gate), bei `unverifiziert` optional |
| `retrieved_at` | string (ISO 8601) | ja | tagesgenaues Datum oder Zeitstempel |
| `status` | enum | nein | `verifiziert` (Default) \| `unverifiziert` – steuert das Grounding-Gate |

### Zitate aus Tabellen

`stadt-zuerich.ch` rendert Tabellen als Web-Komponente (`<stzh-datatable>`).
Die beiden Repos lesen sie unterschiedlich:

- **tessera** schreibt jede Zeile mit Spaltenköpfen: `Kopf: Zelle; Kopf: Zelle`.
  In dieser Form laufen Grounding-Gate, Label↔Wert-Gate, `verify` und
  `out/<id>.json`.
- **maschinerie-zuerich** (`scripts/lib/html-text.mjs`, Gate `check:refs`)
  schreibt die Zellen einer Zeile durch Leerzeichen getrennt, ohne Spaltenköpfe.

Massgeblich für alles, was an maschinerie geht, ist deren Schreibweise. tessera
wandelt darum erst an der Grenze um: beim Abgleich mit einer Handdatei und bei
der Ausgabe (Beleg-Vorschläge im Abgleich-PR, `source_quote` einer neuen
Leistungsdatei). Grundlage ist `reports/raw/<id>/tabellen.json`, das der Crawl
mit beiden Formen je Zeile schreibt (lokal, nicht im Repo).

- Ganze Zeilen werden ersetzt; mehrere Zeilen stehen durch ein Leerzeichen getrennt.
- Ein Zitat mit nur einem Teil einer Zeile oder abweichender Schreibweise wird
  **nicht** umgewandelt, sondern im PR zur Prüfung von Hand markiert.
- Stand die Einheit nur im Spaltenkopf (`CHF: 30.--` → `30.--`), markiert der PR
  das ebenfalls: Zitat und Label müssen den Wert noch eindeutig belegen.
- Ohne `tabellen.json` (Crawl vor dieser Funktion) bleibt alles in tessera-Form;
  ein neuer `crawl` schreibt die Datei.

## Beispiel (gekürzt)

```json
{
  "schema_version": "0.2.0",
  "id": "hund-anmelden",
  "lebenslage_ref": "hund-anmelden",
  "title": { "de": "Hund anmelden", "en": "", "fr": "", "it": "", "ls": "" },
  "target_audience": "bevoelkerung",
  "preconditions": [{ "de": "Wohnsitz in der Stadt Zürich" }],
  "steps": [
    { "step_id": 1, "actor": "Halter:in", "label": { "de": "Hund online anmelden" }, "depends_on": [], "reference_ids": [1] },
    { "step_id": 2, "actor": "Steueramt", "label": { "de": "Veranlagung der Hundeabgabe" }, "depends_on": [{ "step_id": 1, "condition": { "de": "Registrierung bestätigt" } }], "reference_ids": [2] }
  ],
  "references": [
    { "reference_id": 1, "label": { "de": "Anmeldefrist" }, "source_url": "https://www.stadt-zuerich.ch/...", "source_quote": "innert ...", "status": "verifiziert", "retrieved_at": "2026-06-09" },
    { "reference_id": 2, "label": { "de": "Höhe der Hundeabgabe" }, "source_url": "https://www.stadt-zuerich.ch/...", "source_quote": "...", "status": "verifiziert", "retrieved_at": "2026-06-09" }
  ],
  "source_url": "https://www.stadt-zuerich.ch/...",
  "retrieved_at": "2026-06-09",
  "disclaimer_key": "process.disclaimer.unofficial"
}
```

## Maschinenlesbar & Validierung

- Eine maschinenlesbare Fassung dieses Entwurfs liegt als JSON Schema in
  `docs/process.schema.json`. Sie ist **abgeleitet und nicht-kanonisch** – bei
  Abweichung gilt das v0-Schema im Repo `maschinerie-zuerich`.
- Der Check `scripts/validate_contract.py` (nur Python-stdlib, keine Dependency)
  prueft Prozess-JSONs gegen den Vertrag, inklusive Graph-Integritaet (DAG),
  Referenz-Integritaet, Grounding-Gate (`source_quote` vorhanden) und der
  Kardinalregel (bindende Zahl im Step-Label = Fehler). Beispiele in `examples/`.

```bash
python scripts/validate_contract.py            # prueft examples/*.json
python scripts/validate_contract.py pfad/zu/prozess.json
```

## Abgleich mit dem kanonischen Schema (maschinerie-zuerich)

Kanonisch ist `docs/process-data-contract.md` im Repo `maschinerie-zuerich` (v0,
gemergt). Dieser Entwurf und der Validator wurden darauf abgeglichen – **bewiesen**
dadurch, dass alle echten kanonischen Prozess-JSONs den Validator **und** das JSON
Schema 1:1 bestehen.

Kern-Angleichungen:

| Punkt | Kanonisch | Hier nachgezogen |
|---|---|---|
| Leichte Sprache | Locale-Key `ls` | `title.ls` / `label.ls` statt `leichte_sprache` |
| `depends_on` | `(integer \| {step_id, condition?})[]` | Objektform; `condition` ist i18n |
| `retrieved_at` | tagesgenaues Datum | Datum **und** Zeitstempel akzeptiert |
| `preconditions` | `i18n[]` | Liste von i18n-Objekten (statt `{de:[…]}`) |

### Additive kanonische Felder (alle optional)

Diese Felder existieren im kanonischen Schema und werden hier akzeptiert/validiert,
damit Tessera reale kanonische Dateien 1:1 prüfen kann. Tessera **produziert** in v1
primär die Kernfelder; zusätzlich werden – soweit **wörtlich belegbar** – Step-`type`
und Step-`documents` extrahiert (sie speisen im Ziel-Dashboard Indikatoren wie
Medienbruch, Online-Schritt und benötigte Unterlagen). `documents` durchlaufen
dasselbe Grounding-Gate wie Schritte: ohne wörtlichen Beleg werden sie verworfen und
geflaggt, nie geraten. Die übrigen additiven Felder bleiben für reine Konsumenten
ignorierbar.

| Ebene | Feld | Typ / Werte |
|---|---|---|
| Process | `$schema` | string |
| Process | `city` | string (z.B. `zh`) |
| Process | `description` | i18n (Kardinalregel-Lint) |
| Process | `actors` | `{id, label(i18n), type, einheit_ref?}[]`; `type` ∈ antragsteller·behoerde·fachstelle·gericht·dritte |
| Process | `legal_basis` | `{label(string), url?}[]` |
| Process | `sources` | `{id, title, url, retrieved_at}[]` |
| Process | `reife` | object (experimentell, passthrough) |
| Process | `meta` | `{erstellt?, aktualisiert?, maintainer?, lizenz?, herkunft?}`; `herkunft` siehe unten (ab 0.2.0) |
| Step | `type` | start·input·prozess·entscheidung·loop·warten·ende |
| Step | `description` | i18n (Kardinalregel-Lint) |
| Step | `documents` | `{label(i18n), url?, required?}[]` |
| Step | `source_id` | string → `sources[].id` |
| Step | `loops_back_to` | integer[]; nur bei `type: loop`, **nicht** Teil des DAG |
| Reference | `status` | `verifiziert` (Default) \| `unverifiziert` |

## `meta.herkunft` (kanonisch ab 0.2.0)

Hält je Prozess fest, auf welchem Weg er entstanden ist; die Maschinerie zeigt
es öffentlich auf `/belege`. Kanonisch: «Herkunft & Pflege» in
`docs/process-data-contract.md` (maschinerie-zuerich).

| Feld | Typ | Regel |
|---|---|---|
| `art` | `redaktion` \| `tessera` \| `gemischt` | Pflicht, wenn `herkunft` gesetzt ist |
| `tessera_prs` | integer[] | Pflicht bei `tessera`/`gemischt`, leer bei `redaktion` |
| `geprueft_am` | ISO-Datum | optional; setzt nur ein Mensch, nicht in der Zukunft, nicht vor `meta.erstellt` |

Wer `herkunft` nutzt, deklariert `schema_version` ≥ 0.2.0. Der Vertrags-Validator
prüft dieselben Regeln wie die Ziel-CI (Gate-Parität).

**Was tessera setzt** (`merge.apply_herkunft`, Folge-Commit in `pr.open_draft_pr`):
nur bei einer **neuen** Datei. Die PR-Nummer steht erst nach dem Öffnen fest.
Deshalb trägt der erste Commit die Extraktion, ein zweiter Commit auf denselben
Branch `{"art": "tessera", "tessera_prs": [<PR>]}`. `geprueft_am` wird nie
gesetzt. Scheitert der Folge-Commit, bleibt der PR mit dem ersten Stand stehen;
die Reviewer-Checkliste verlangt dann das Nachtragen von Hand. Der PR erhält
das Label `quelle:tessera` (best effort).

**Bestehende Datei:** tessera gleicht nur ab (`merge.sync_existing`) und
ändert keine Inhalte, nur `retrieved_at`. `meta.herkunft` bleibt deshalb
unverändert, es gibt keinen Folge-Commit und kein Label `quelle:tessera` (ein
gemergter PR mit dem Label gehört laut Ziel-Repo in `tessera_prs`). Wer
Vorschläge aus dem Abgleich-Bericht von Hand übernimmt, führt die Herkunft
selbst nach.

## Was bewusst NICHT im Vertrag steht

- Keine Klartext-Felder für Fristen/Gebühren als Zahl. Wer eine Frist sehen will,
  folgt dem Link in `references`. Das ist Absicht, kein fehlendes Feld.
- Keine BPMN-/XML-Repräsentation (optionaler Export erst in v3).
- Kein `confidence_score`. Belegbarkeit (`source_quote`) ersetzt Selbsteinschätzung.
