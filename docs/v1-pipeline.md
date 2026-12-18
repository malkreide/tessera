# v1 — Plan ab hier: von der gebauten Mechanik zur Definition of Done

> **Stand: 2026-06-28.** Die Pipeline-Mechanik ist vollstaendig gebaut, getestet
> und in CI; die Haertung (key-/netzfreier Integrationstest + Link-Rot-Cron) ist
> gemergt. Dieses Dokument enthaelt **nur noch, was von hier an zu tun ist**: die
> offenen Gates, die exakten Schritte pro Leistung bis zur Definition of Done und
> den Ausblick danach. Die ausfuehrliche History bereits erledigter Phasen steht
> im Git-Verlauf und im `CHANGELOG.md`.

## Was schon steht (Kontext — nicht mehr zu tun)

- **CLI / Mechanik:** `tessera preflight | crawl | extract | validate | verify |
  eval | pr | run` (`src/tessera/`, schlichte Schleife, kein Orchestrierungs-Framework).
- **Gates im Code:** Grounding-Gate (`grounding.py`), Label↔Wert-Gate
  (`binding.py`), Abgleich statt Merge gegen Handdaten (`merge.py`),
  Hochrisiko-Registry (`risk.py`), tri-state Re-Verifikation (`verify.py`,
  `reach.py`) — alle mit stdlib-Tests in CI (`.github/workflows/contract-check.yml`).
- **Datenvertrag** auf das kanonische v0-Schema in `maschinerie-zuerich`
  abgeglichen (alle live kanonischen JSONs bestehen `scripts/validate_contract.py`).
- **Pre-Flight-Reports** aus echten Abrufen vorhanden:
  `reports/coverage.md`, `reports/scraping-compliance.md` (hund-anmelden,
  umzug-melden, fundsache — alle robots-erlaubt).
- **Haertung gemergt:** `tests/test_pipeline_integration.py` (Strecke
  extract→to_contract→ground→validate, key-/netzfrei) und
  `.github/workflows/link-rot.yml` (woechentliche Beleg-Hygiene).

## Zwei nicht verhandelbare Gates (vor jedem Echtlauf)

1. **Baureihenfolge:** kein echter Extraktions-/PR-Lauf, bevor v0 im Maschinerie-
   Repo gemergt **und** im Vercel-Preview als nuetzlich bestaetigt ist.
2. **Credentials-Grenze:** Keys/Tokens setzt ausschliesslich der Maintainer im
   ENV; nie in Code/Commit/Log.

---

## Phase A — Freigabe & Umgebung (Maintainer)

Alles in Phase A ist Voraussetzung fuer die Echtlaeufe und liegt beim Maintainer
(Credentials-Grenze). Ohne A.1 → **Stopp**, kein echter Lauf.

### A.1 — v0-Baureihenfolge-Gate bestaetigen
- **Aktion:** Link zum gemergten v0-PR + Vercel-Preview bereitstellen; als kurze
  Notiz in `reports/` festhalten (z.B. `reports/v0-freigabe.md`).
- **Erwartetes Resultat:** dokumentierte Freigabe. Ohne sie kein Echtlauf.
- **Prompt (Maintainer):** «v0 ist gemergt: <PR-Link>, Preview nuetzlich
  bestaetigt: <Vercel-Link>. Freigabe fuer tessera-Echtlaeufe erteilt.»

### A.2 — Keys & Netz-Policy bereitstellen
- **LLM-/PR-Keys (ENV, nie im Code):**
  ```
  TESSERA_MODEL=anthropic:claude-opus-4-8     # pydantic-ai-Modellstring (Default)
  ANTHROPIC_API_KEY=…                         # setzt der Maintainer
  GITHUB_TOKEN=…                              # nur fuer den Cross-Repo-Draft-PR
  TARGET_REPO=malkreide/maschinerie-zuerich   # Default
  ```
  Ohne `GITHUB_TOKEN` landet das fertige PR-Bundle in `out/outbox/<id>/`.
  **Token-Scope (Least Privilege):** fine-grained PAT, «Only select
  repositories» → nur das Ziel-Repo; Permissions genau `Contents: Read and
  write` + `Pull requests: Read and write`, mit Ablaufdatum (Details in
  `.env.example`). Klassische PATs mit `repo`-Scope sind ueberprivilegiert.
- **Netz-Policy (ausgehend HTTPS):**
  ```
  i14y.admin.ch          # Pre-Flight-Katalog (ohne Auth)
  www.stadt-zuerich.ch   www.zh.ch   www.amicus.ch   skos.ch
  www.fedlex.admin.ch    www.zhlaw.ch
  pypi.org   files.pythonhosted.org
  ```
- **Test-Setting:** `tessera verify --id hund-anmelden --online` gegen eine
  vorhandene Datei zeigt `ok`/`blockiert` statt `netzfehler` (Erreichbarkeit ohne
  Keys). Key-Praesenz prueft der Extract-Schritt selbst (`extract._require_key`).

### A.3 — Runtime-Deps installieren + Smoke-Test
- **Aktion:** venv anlegen, `pip install -c constraints.txt -e .` (zieht `crawl4ai`, `pydantic`,
  `pydantic-ai`, `httpx`, `pyyaml`, `openpyxl`); optional `playwright install chromium`.
- **Test-Setting:**
  ```bash
  python -m venv .venv && . .venv/bin/activate
  pip install -c constraints.txt -e .   # ohne -c: anthropic 1.x (httpx2) bricht extract
  tessera --help                 # preflight|crawl|extract|validate|verify|pr|run
  python -c "import tessera.crawl, tessera.extract, tessera.verify"   # Import-Smoke
  python tests/run_checks.py && python tests/test_grounding.py \
    && python tests/test_pipeline_integration.py && python tests/test_binding.py \
    && python tests/test_verify.py && python tests/test_merge.py \
    && python tests/test_risk.py        # stdlib-Suite gruen
  ```
- **Erwartetes Resultat:** alles gruen. Ist Chromium n/v: nur der SSR-Pfad laeuft
  (httpx + Trafilatura) — ehrlich dokumentieren, nicht faken.

---

## Phase B — Echtlaeufe pro Leistung (bis zur Definition of Done)

Schlichte Schleife je Leistung: `preflight → crawl → extract → validate → verify
→ pr`, mit menschlichem Review an den markierten Stellen. **Pilot (seit
2026-10-09):** `fundsache` (VBZ Fundbuero; nur Quellen auf stadt-zuerich.ch,
deren Nutzungsbedingungen freigegeben sind; risikoarm; handmodellierte
Zieldatei mit `actors[]` vorhanden → Abgleich statt Merge im PR und Messung mit
`tessera eval`). **Dann:** `umzug-melden` (eUmzug beachten) und
`hund-anmelden` — letzteres erst, wenn auch die Nutzungsbedingungen von
`www.zh.ch` freigegeben sind (eine Quelle liegt dort).

Cardinal Rule durchgehend: keine bindende Zahl in einem Label — Fristen/Gebuehren
nur als `references` (Label ohne Zahl + Deep-Link + woertliche `source_quote`).

### B.1 — Pre-Flight (Gate je Leistung)
- **Aktion:** `tessera preflight --id <id>`.
- **Erwartetes Resultat:** `reports/coverage.md`, `reports/scraping-compliance.md`
  und `reports/raw/preflight-gate.json` mit `allowed: true` (robots) **und**
  `tou_allowed: true` (Nutzungsbedingungen).
- **ToU-Gate (Vorbedingung, Maintainer):** Fuer jede Quell-Domain der Leistung
  steht in `sources.yaml` unter `terms_of_use` eine Pruefung mit
  `verdict: erlaubt`, `reviewed_at`, `basis` (Begruendung/Beleg) und
  `version_marker` (woertliche Kennung der gepruefte Fassung, z.B. die
  Versionszeile). Der Preflight ruft die ToU-Seite ab und gibt nur frei, wenn
  der Marker dort noch steht — geaenderte Bedingungen oder eine umgezogene
  Seite sperren von selbst. `ausstehend`, `verboten`, fehlender Eintrag oder
  unerreichbare Seite: gesperrt. Das Verdikt traegt nur der Maintainer ein.
- **Test-Setting:**
  ```bash
  tessera preflight --id hund-anmelden
  python -c "import json;g=json.load(open('reports/raw/preflight-gate.json'));\
print({k:(v['allowed'],v['tou_allowed'],v['tou_blocked']) for k,v in g.items()})"   # (True, True, {}) erwartet
  ```
- **Stop-Bedingung:** `DISALLOW` (robots) oder ToU nicht freigegeben → nicht
  crawlen (der Crawl verweigert hart), Maintainer fragen.
- **Frische:** Das Gate verfaellt nach 7 Tagen (`preflight.MAX_GATE_AGE_DAYS`) —
  robots.txt kann sich aendern. Ein aelteres, fehlendes oder ungueltiges
  `checked_at` verweigert den Crawl; zuerst `tessera preflight` erneut ausfuehren.

### B.2 — Crawl (Snapshots)
- **Aktion:** `tessera crawl --id <id>`.
- **Erwartetes Resultat:** `reports/raw/<id>/NN-*.md` + `meta.json` mit pro URL
  `http_status`, `state` (`ok`), `spa_suspected` (stadt-zuerich.ch/zh.ch sind
  SSR → `false`), `chars > 0`.
- **Test-Setting:**
  ```bash
  tessera crawl --id hund-anmelden
  python -c "import json;m=json.load(open('reports/raw/hund-anmelden/meta.json'));\
[print(x['url'],x['state'],x['spa_suspected'],x['chars']) for x in m]"
  ```
- **Ehrliche Degradation:** wird eine Quelle als SPA erkannt und kein Browser ist
  da, App-Shell behalten + in `meta.json` vermerken; Crawl in einer Chromium-
  Umgebung wiederholen — keinen Inhalt faken.
- **stzh-Web-Komponenten:** stadt-zuerich.ch liefert Tabellen als
  `<stzh-datatable columns="[JSON]" rows="[JSON]">` und Zwischentitel als
  `<stzh-heading>`; erst JavaScript macht daraus sichtbares HTML, trafilatura
  verwarf beides. `webcomponents.expand` loest sie vor trafilatura auf (Crawl,
  `fingerprint`/`diff`, `verify --online`): jede Tabellenzeile wird ein Absatz
  «Spaltenkopf: Zelle; Spaltenkopf: Zelle», Zwischentitel werden `<hN>`. So
  bleibt ein Tabellenwert mit seiner Einheit zitierbar («Gebühr in CHF: 10.00»).

### B.3 — Extract + Grounding
- **Vorbedingung:** `ANTHROPIC_API_KEY` gesetzt; brauchbare Snapshots.
- **Aktion:** `tessera extract --id <id>` (deterministisch wo akzeptiert;
  Review-/Repair-Pass an, Opt-out `TESSERA_REVIEW=0`).
- **Erwartetes Resultat:** `out/<id>.json` (struktur-only, kardinalregel-konform)
  + `out/<id>.flags.json`. Soweit belegbar zusätzlich Step-`type` und `documents`
  (speisen Ziel-Indikatoren wie Medienbruch/Online-Schritt/benötigte Unterlagen);
  `documents` durchlaufen dasselbe Grounding-Gate wie Schritte. Nicht belegte
  References → `unverifiziert`; Label↔Wert-Mismatch → Abstinenz-Flag. Das
  Grounding-Gate verwirft jedes nicht woertlich belegte Element. Zwei Schaerfen:
  **per-URL-Grounding** (das Zitat einer Reference muss auf der Seite ihrer
  `source_url` stehen, nicht bloss irgendwo im Korpus — sonst Abstinenz mit
  Flag, das die tatsaechliche Fundseite nennt) und **Mindest-Spezifitaet**
  (Zitate unter `grounding.MIN_QUOTE_CHARS` = 25 normalisierten Zeichen belegen
  nichts → Abstinenz bzw. Verwurf mit Flag). Das Flag eines verworfenen
  Schritts oder Dokuments nennt das abgelehnte Zitat (Zeilenumbrueche als
  Leerzeichen, gekuerzt auf `grounding.REJECTED_QUOTE_CHARS` = 200 Zeichen) —
  so ist ohne neuen Lauf erkennbar, ob umformuliert oder ueber Listenpunkte
  hinweg zitiert wurde. Flags landen im PR-Body, darum maskiert das Flag
  bindende Werte im Zitat als «[Wert]» (strenger Lint); References bleiben
  ganz aussen vor — ihr Zitat ist der Wert.
- **Injection-Screening (Flag, kein Gate):** Der Korpus ist untrusted
  LLM-Input; das Grounding-Gate beweist Herkunft, nicht Legitimitaet —
  injizierter Seitentext wuerde es bestehen. `screening.py` flaggt
  Anweisungs-Muster («ignore previous instructions», «du bist jetzt …»,
  «system prompt», …) je Quell-URL mit Kontext-Snippet. Ein Treffer blockiert
  NICHTS (False Positives duerfen keine Daten kosten); er erscheint in den
  Flags/im PR-Body und schaltet dort einen zusaetzlichen
  Injection-Checklisten-Punkt frei. Menschlicher Review bleibt die
  eigentliche Verteidigung.
- **Ueberbrueckte Kanten:** Verwirft das Gate einen Schritt, erben seine
  Nachfolger dessen Vorgaenger — eine Direktabfolge, die die Quelle nicht
  belegt. Jede so NEU entstandene Kante (und jeder ersatzlos verlorene
  Vorgaenger) wird geflaggt (`grounding.BRIDGE_FLAG_PREFIX`) und erscheint im
  PR-Body in einem eigenen Abschnitt mit Checklisten-Punkt. **Bei
  Hochrisiko-Faellen stoppt die Strecke hart** (`contracts.
  no_bridged_edges_high_risk`, kein `out/`-Artefakt).
- **Plausibilitaet (Flag, kein Gate):** Was das Gate nicht prueft, wird
  mechanisch gegengeprueft (`plausibility.py`): eine Kante, deren
  Vorgaenger-Zitat auf JEDER gemeinsamen Seite hinter dem Nachfolger-Zitat
  steht (Reihenfolge), und eine Rolle, die in keiner Schreibweise im Korpus
  vorkommt (Akteur). Der Prozess bleibt unveraendert. FAQ-Seiten (`faq` /
  `haeufige-fragen` im URL-Pfad) zaehlen fuer die Reihenfolge nicht: ihr Text
  folgt den Fragen, nicht dem Prozess.
- **Abbrueche und veraltete Ausgaben (`runguard.py`):** Vor jedem Versuch
  verschiebt `extract` die vorige `out/<id>.json` samt Flags nach `*.prev`.
  Scheitert der Versuch, gibt es keine Ausgabe, und die Folgeschritte melden
  «fehlt» statt auf altem Stand zu arbeiten. Ein gewoehnlicher Fehler (z.B.
  Token-Limit, HTTP 429/529, Netz) beendet nur diese Leistung, die Schleife
  laeuft weiter (Exit 1 mit Zusammenfassung). Lehnt der Anbieter die Anmeldung
  ab (HTTP 401/403) oder fehlt der Key, endet der ganze Lauf sofort: Jede
  weitere Leistung scheiterte am selben Key. `validate`, `verify`, `eval` und
  `pr` verweigern zudem eine `out/<id>.json`, die aelter ist als der letzte
  Crawl (`reports/raw/<id>/meta.json`). Anlass: Lauf L5, Pilotbericht.
- **Keine Leichte Sprache:** Die Extraktion erzeugt kein `ls` (in v1
  ausgeschlossen, `CLAUDE.md`); ein geliefertes `ls` ist ein Schemafehler bzw.
  ein Bruch von `contracts.struktur_only`. `ls` fuellt die Maschinerie von Hand.
- **Test-Setting:**
  ```bash
  tessera extract --id hund-anmelden
  cat out/hund-anmelden.flags.json
  python scripts/validate_contract.py out/hund-anmelden.json   # Exit 0
  ```
- **Review (Mensch):** Schritte/Reihenfolge gegen die Originalseite; Geflaggtes
  bleibt offen, nicht von Hand „reparieren".

### B.3a — Messen (Pilot-Kennzahlen, vor dem PR)
- **Aktion:** `tessera eval --id <id>` — misst `out/<id>.json` gegen die
  handmodellierte Zieldatei in `maschinerie-zuerich` (lesend; `GITHUB_TOKEN`
  optional) oder lokal mit `--against PFAD`. Schreibt nur
  `reports/eval/<id>.md`, nie `out/`, nie einen PR.
- **Paarung:** Belastbar nur mit der von Hand gepflegten Paarungsdatei
  `reports/eval/<id>.pairs.yaml` (Gruppen n Extraktions- zu m Handschritten,
  einseitige Gruppen fuer bewusst Ungepaartes, `nicht_belegbar` fuer Start-/
  Entscheidungs-/Endknoten ohne woertliche Quelle). `tessera eval --id <id>
  --propose-pairs` legt sie aus der Heuristik als Vorschlag an (ueberschreibt
  nie); der Mensch korrigiert und setzt `status: bestaetigt`. Fehlende, doppelte,
  unbekannte oder veraltete Schritte (Label weicht von der aktuellen Datei ab)
  brechen `eval` mit allen Befunden ab. Ohne Datei paart eine Wortueberlappungs-
  Heuristik 1:1 — im fundsache-Pilot lag sie bei 5 von 7 Paaren daneben.
  Optional `akteure:` in derselben Datei: Rollennamen aus der Quelle, die weder
  ID noch Label der Handdatei-`actors[]` treffen («Schul- und Sportdepartement»
  vs. `schulamt`), ausdruecklich zuordnen (`Name: id`), bewusst ausnehmen
  (`Name: null`) oder offen lassen (`Name: ""`). Erst mit der Zuordnung greift
  der Abgleich «Akteur falsch zugeordnet» fuer diese Schritte.
- **Kennzahlen:** Schritt-Recall/-Precision (ueber die Gruppen; zusaetzlich
  Recall ohne nicht belegbare Handschritte, alle Paare im Report ausgewiesen), ungepaarte
  Handschritte als moegliche **Luecken**, Kanten **exakt / Abkuerzung /
  umgekehrt / unbelegt**, References, Akteure gegen `actors[]`, Gate-Ausfall
  aus der Flags-Datei, strenger Lint auf **beiden** Seiten (Treffer in der
  Handdatei = Fehlalarm-Basis).
- **Zweck:** Erst diese Zahlen entscheiden, ob die Extraktion brauchbar ist
  und welche weitere Massnahme dringend ist — insbesondere, ob `veranstaltung`
  (gesperrt) freigeschaltet wird. Report als Pilot-Beleg
  bewusst committen. Erster Pilot (fundsache, kita-platz, Oktober 2026):
  `reports/pilot-2026-10.md`.
- **Ohne Handdatei** (404) oder bei 401/403/Netzfehler: Umgebungsbefund,
  Leistung uebersprungen — kein Traceback, kein Raten.

### B.4 — Validate (Eingangs-Gate)
- **Aktion:** `python scripts/validate_contract.py out/<id>.json`; optional
  `--strict-label-value` fuer gemergte/handnahe Dateien.
- **Erwartetes Resultat:** Exit 0 = Publikations-Voraussetzung. Hinweise
  (i18n-ausstehend, Label↔Wert) bewusst ok.
  ```bash
  python scripts/validate_contract.py out/hund-anmelden.json; echo "exit=$?"
  TESSERA_STRICT_LABEL_VALUE=1 python scripts/validate_contract.py out/hund-anmelden.json
  ```

### B.5 — Re-Verifikation (online, vor dem PR)
- **Aktion:** `tessera verify --id <id> --online` (propose-only, schreibt nie in
  `out/`; Report nach `reports/verify/<id>.md`).
- **Tri-State (Kern):** nur **`tot`** (404/410) und echter **Drift** sind
  Datenprobleme (Exit 1, Stopp). `blockiert`/`netzfehler`/SPA-`ungeprueft` sind
  **Umgebungsbefunde** und lassen den Lauf bewusst nicht scheitern.
- **Gate:** `--online` steht hinter dem robots-/ToU-Gate (B.1). Eine gesperrte
  Leistung wird nur netzfrei geprueft (Hinweis, kein Fehler). Fuer eine
  freigegebene werden nur die Domains ihrer `official_urls` abgerufen; ein
  Reference-Deep-Link auf eine andere Domain bleibt unangefragt
  (`nicht-freigegeben` — Policy, kein Datenproblem).
  ```bash
  tessera verify --id hund-anmelden --online; echo "exit=$?"   # 0 erwartet
  ```
- **Bei `tot`:** neue offizielle URL vorschlagen (nicht still ersetzen). **Bei
  Drift:** altes vs. aktuelles Zitat zeigen.

### B.6 — Draft-PR emittieren
- **Vorbedingung:** `GITHUB_TOKEN`; Validator Exit 0.
- **Aktion:** `tessera pr --id <id>`. (Ohne Token: Bundle in `out/outbox/<id>/`.)
- **Abgleich statt Merge:** existiert die Zieldatei
  (`stadt-zuerich-next/data/prozesse/zh/<id>.json`), ist sie kanonisch
  (`merge.sync_existing`). `step_id`/`reference_id` vergibt das Modell bei
  jedem Lauf neu — keine Schluessel gegenueber der Handdatei (Merge-Probe
  hund-anmelden: fremder Schritt gemergt, Beleg falsch verlinkt; kita-platz:
  alle 14 ID-Paare fremd). Der PR aendert darum **nur `retrieved_at`**: fuer
  den Prozess und fuer jede Hand-Reference, deren Zitat die Extraktion auf
  derselben Seite woertlich wiedergefunden hat (Schluessel: Seite ohne
  Fragment + normalisiertes Zitat). Schritte, Akteure, Texte, `status` und
  `meta.herkunft` bleiben unveraendert; es gibt keinen Folge-Commit und kein
  Label `quelle:tessera`. Alles Weitere steht als **Abgleich-Bericht** im
  PR-Body: wiedergefundene / nicht wiedergefundene Belege, wiedergefundene
  `unverifiziert`e Belege (Status setzt ein Mensch), Schritte und
  Belegstellen der Extraktion ohne Partner als Vorschlag. Eine bestaetigte,
  aktuelle Paarung (`reports/eval/<id>.pairs.yaml`) zeigt die Zuordnung und
  beschraenkt die Vorschlaege auf Ungepaartes — Lesehilfe, kein Gate. Aendert
  der Abgleich nichts, wird kein PR geoeffnet (Bericht nur im Bundle). Ohne
  Token liest `pr` die oeffentliche Zieldatei trotzdem, damit das Bundle den
  Abgleich zeigt und nie die rohe Extraktion ueber eine Handdatei legt.
  Nicht abgleichbar (id-Mismatch, kaputtes JSON) oder Zieldatei nicht
  abrufbar (HTTP 403, Netzfehler) → kein PR, kein Bundle. `check:regression` besteht ohne
  `ALLOW_PROZESS_SHRINK`, weil nichts verarmt.
- **Erwartetes Resultat:** Draft-PR (`draft: true`, Branch
  `tessera/<id>-<datum>`) mit Reviewer-Checkliste; Ziel-CI `validate:prozesse`,
  `check:regression`, `check:links` gruen.
- **PR-Body als Reviewer-UI:** Reference-Tabelle (Label | Deep-Link | Zitat |
  Status) fuer die Kernpruefung «steht das Zitat woertlich auf der verlinkten
  Seite?», LLM-Text stets
  markdown-neutralisiert (kein Mention/Checklist/Link aus extrahiertem Text),
  JSON-Block faellt ueber `pr.MAX_BODY_CHARS` auf einen Hinweis zurueck
  (GitHub-Limit 65 536). Ein bestehender Tagesbranch wird nur zurueckgesetzt,
  wenn sein Head ein tessera-Commit ist — menschliche Nacharbeit bricht ab
  statt ueberschrieben zu werden.
- **Regel:** tessera merged **nie** und pusht **nie** nach `main` (hier wie im Ziel-Repo).

### Hochrisiko (erhoehter Review)
`baugesuch`, `sozialhilfe`, `veranstaltung` (Registry `src/tessera/risk.py`)
tragen das hoechste Reputationsrisiko. Ab v2 ist als **bewusste Ausnahme** genau
EIN Fall — `veranstaltung` — in `sources.yaml` fuer die automatische Extraktion
vorgesehen, mit maximalem Gate: nur als **Draft-PR**, Merge ausschliesslich
durch einen Menschen. **Derzeit gesperrt** (`paused`, nach dem Pilot: Bewilligung,
Gebuehr und Rekurs nur in PDF-Erlassen, siehe `reports/pilot-2026-10.md`): `crawl`,
`extract` und `pr` verweigern die Leistung (ohne `--id` uebersprungen, mit
`--id` Abbruch); `preflight`, `verify`, `fingerprint`, `diff` und `eval`
ueberwachen sie weiter. Freischalten = die `paused`-Zeile entfernen, nach
Auswertung von B.3a. `baugesuch` und `sozialhilfe` bleiben ausgeschlossen.
Unabhaengig von der Freischaltung greift fuer alle drei der erhoehte Gate, wo
immer sie die Pipeline beruehren: jede bindende Reference muss `verifiziert`
**und** woertlich belegt sein (sonst Validator-**Fehler**), plus sichtbarer
Hochrisiko-Disclaimer (`Prozesse.disclaimerHochrisiko`) und verschaerfte
PR-Checkliste. Zusaetzlich gilt der **strenge Kardinalregel-Lint**
(`binding.BINDING_VALUE_STRICT`): auch ausgeschriebene Fristen («innert
vierzehn Tagen») und Datumsformen («31. Maerz») in gerendertem Text sind bei
Hochrisiko ein Validator-Fehler — im Normalfall nur ein Hinweis.

---

## Definition of Done (v1)

Erfüllt am 2026-12-12; Belege im Pilotbericht (`reports/pilot-2026-10.md`).

- [x] `reports/coverage.md` + `reports/scraping-compliance.md` aus echten Abrufen ✅ (vorhanden)
- [x] 2–3 Leistungen extrahiert, jede besteht `validate_contract.py` (Exit 0) —
  Pilot mit `fundsache` und `kita-platz`, im Lauf L5 (2026-11-27) acht
  Leistungen, alle gültig
- [x] jeder rechtlich relevante Wert ist belegter Link (`source_quote`), keine Zahl im Label —
  Grounding-Gate; strenger Kardinalregel-Lint im Pilot (L1–L4) ohne Treffer; nicht belegte
  bindende Werte bleiben `unverifiziert` ohne Zitat
- [x] ein Draft-PR pro Leistung gegen `maschinerie-zuerich`, mit Reviewer-Checkliste —
  maschinerie-zuerich#404–#411 (2026-12-11), je ein Abgleich-PR, alle vom
  Maintainer bzw. auf seine Anweisung gemergt
- [x] kein Merge / kein main-Push; keine Keys in Code/Commits/Logs; neue Deps bestaetigt —
  die Pipeline merged nie (`pr` öffnet nur Drafts); Tokens nur über ENV

---

## Phase C — Kuratiertes Set erweitern (~10 Leistungen)
- **Aktion:** `sources.yaml` um gepruefte, risikoarme, kommunale Leistungen (SSR-
  Quellen bevorzugt) ergaenzen; Kandidaten-URLs vorab auf HTTP 200 pruefen
  (tri-state, Subagent-Fan-out moeglich); je Leistung Phase B.
- **Akzeptanz:** wie B (Validator Exit 0, `verify` sauber, Ziel-CI gruen).
  **`baugesuch` und `sozialhilfe` bleiben ausgeschlossen** (`risk.py`);
  `veranstaltung` ist die einzige vorgesehene Hochrisiko-Ausnahme (Draft-PR,
  Merge nur durch Menschen), derzeit gesperrt (Quellen nur als PDF, siehe Pilot-Bericht).
- **Vorgehen:** Auswahl begruenden, mit dem Crawl auf Maintainer-Freigabe warten.

## Phase D — v2-Ausblick (nur bei Bedarf, nach Rueckfrage)
Bewusst **nicht** in v1 (`CLAUDE.md`):
1. **Struktur-Artikel-Fetcher fuer Recht** (Erlass + §/Art-Nummer/Anker,
   Akoma-Ntoso/PDF) statt Bag-of-Words.
2. **Tabellarische Bindewerte** (Gebuehren-Widgets) mit explizitem Feld→Label-
   Mapping, sonst Abstinenz — ggf. Datenvertrag erweitern.
3. **Discovery-Agent / RAG-Gesetzesabgleich / BPMN-Export** — nur bei belegtem Nutzen.

---

## Stop-Bedingungen (sofort fragen)
- robots.txt/ToU verbietet eine Quelle, oder die ToU-Pruefung einer Domain ist
  ausstehend bzw. ihre gepruefte Fassung steht nicht mehr live (ToU-Gate)
- Schema-Konflikt mit dem kanonischen Vertrag
- eine Reference laesst sich nicht woertlich belegen
- `crawl4ai`/Chromium nicht installierbar

## Test-Setting (Uebersicht)

| Ebene | Wann | Werkzeug | Erfolgskriterium |
|---|---|---|---|
| Unit (stdlib, key-frei) | jeder Commit / CI | `tests/*.py`, `run_checks.py` | alle gruen |
| Integration (key-frei) | jeder Commit / CI | `test_pipeline_integration.py` | Gate-Verhalten korrekt |
| Vertrags-Gate | vor jedem PR | `validate_contract.py` (Exit 0) | gueltig |
| Messung gegen Handdatei | Pilot / vor PR | `tessera eval` -> `reports/eval/<id>.md` | Kennzahlen dokumentiert (kein Schwellwert vorab) |
| Beleg-Hygiene | vor PR + woechentlich (`link-rot.yml`) | `tessera verify --online` | keine tot/Drift |
| Aenderungs-Diff (v2) | woechentlich (`change-diff.yml`) | `tessera diff` vs. `reports/fingerprints/<id>.json` | keine inhaltliche Aenderung |
| Ziel-Repo-CI | im Draft-PR | `validate:prozesse`, `check:regression`, `check:links` | gruen |
| Mensch | vor Merge | Reviewer-Checkliste im PR-Body | freigegeben |

### v2 Aenderungs-Diff (re-crawlen + diffen)

`tessera fingerprint` schreibt nach einem Lauf eine committete Baseline
(`reports/fingerprints/<id>.json`): je Quell-URL ein SHA-256 ueber den
**normalisierten** Seitentext (`grounding.normalize`) plus Zeichenzahl — **kein
Seitentext** (Nutzungsbedingungen der Quellen: nur Eigengebrauch; siehe README
dort). `tessera diff` re-crawlt die Live-Seiten und vergleicht: rein kosmetische
Aenderungen (Whitespace, Typografie) loesen NICHTS aus, nur inhaltliche. Den
zeilenweise normalisierten Seitentext legt `fingerprint` nur **lokal** ab
(`reports/raw/fingerprints/<id>/NN-slug.txt`, git-ignoriert); liegt er vor,
liefert ein lokaler `diff` bei einer Aenderung einen **unified-diff-Auszug**
baseline vs. live (gekappt auf `diff.MAX_EXCERPT_LINES`). Im CI-Cron fehlt der
lokale Text: die Aenderung wird gemeldet, das Issue zeigt aber keinen Auszug.
`.gitignore` und `tests/test_diff.py` verhindern, dass Seitentext unter
`reports/fingerprints/` eingecheckt wird. `tessera diff --json`
gibt eine maschinenlesbare Zusammenfassung aus (menschliche Zeilen dann nach
stderr).

Der woechentliche `change-diff.yml`-Cron faehrt `tessera diff --json` ueber alle
Leistungen mit Baseline und **oeffnet/aktualisiert daraus EIN rollendes
GitHub-Issue** (Label `source-change`), statt nur einen roten Job zu
hinterlassen — so bleibt die Aenderung sichtbar und nachverfolgbar. Sind beim
naechsten Lauf keine Befunde mehr offen, schliesst sich das Issue selbst. Nur
inhaltliche Aenderung oder toter Link erzeugen einen Befund; Block/Netzfehler/SPA
und neu/entfernt sind Hinweise (kein Issue). Ergaenzt `verify`: jenes prueft
Drift einzelner zitierter Belege, dieses jede Seitenaenderung (auch noch nicht
zitierte, z.B. ein neuer Schritt).

**Gate:** `diff` und `fingerprint` stehen hinter dem robots-/ToU-Gate (B.1).
`diff` ruft eine gesperrte Leistung nicht ab und meldet sie in `--json` als
`{"id", "gated": grund}`; der Cron behandelt das als «nicht geprueft» — er
schliesst ein offenes Issue dann **nicht** als erledigt und listet die
gesperrten Leistungen im Issue. `fingerprint` schreibt fuer eine gesperrte
Leistung keine Baseline (Exit 1). Weil das Gate-File git-ignoriert ist, laeuft
in allen drei Workflows (`change-diff`, `link-rot`, `fingerprint`) zuerst
`tessera preflight`.

**Blinder Lauf:** `diff --json` meldet je Leistung `checked`, die Zahl der
tatsaechlich verglichenen Seiten (gesperrte Leistungen: 0). Ist die Summe 0,
obwohl es Baselines gibt — etwa weil der Runner die Quelldomain oder ihre
ToU-Seite nicht erreicht, oder weil `diff.json` leer bzw. kaputt ist —, hat der
Lauf nichts geprueft. Das ist keine Entwarnung: der Cron schreibt eine Warnung
in Log und Job-Zusammenfassung, oeffnet bzw. aktualisiert ein eigenes Issue
(Label `source-change-blind`, «Änderungsprüfung ohne Ergebnis — lokal prüfen»)
mit dem Ersatzweg (lokal `tessera preflight` + `tessera diff`) und vermerkt
einmalig im offenen Befund-Issue, dass dessen Stand nicht mehr geprueft wird.
Das Befund-Issue bleibt sonst unveraendert. Vergleicht ein spaeterer Lauf
wieder Seiten, schliesst sich das Blind-Issue selbst. Auch lokal warnt
`tessera diff`, wenn keine einzige Seite geprueft wurde.

Eine Baseline setzen oder erneuern geht auch ohne lokale Session: der manuell
gestartete Workflow `fingerprint.yml` (`workflow_dispatch`, Eingabe `ids`)
faehrt `tessera fingerprint` auf demselben Runner wie `change-diff.yml`, bricht
ohne Commit ab, wenn eine Leistung keine einzige erreichbare URL liefert
(Umgebungsbefunde werden nicht eingefroren) oder vom Gate gesperrt ist, und
reicht das Ergebnis als Draft-PR auf einem Branch `fingerprint/run-<id>` ein —
nie nach `main`.

### Schema-Versionierung

`SCHEMA_VERSION` liegt zentral in `src/tessera/contract.py` (eine Wahrheitsquelle)
und wird von `schema.to_contract` (Ausgabe) und `validate_contract.py` (Pruefung)
gemeinsam genutzt. Der Validator behandelt eine **abweichende** (aber SemVer-
gueltige) `schema_version` als **Hinweis**, nicht als Fehler — eine kanonische
Datei aus dem Ziel-Repo darf einer anderen Contract-Generation angehoeren, ohne
faelschlich abgelehnt zu werden (Gate-Paritaet). Ein nicht-SemVer-Wert bleibt ein
Fehler. Bump-Prozess (wenn das Ziel-Repo die Version anhebt): `SCHEMA_VERSION`
nachziehen, betroffene Felder in `schema.py`/`validate_contract.py` anpassen,
Fixtures/Doku abgleichen; bei Unsicherheit ueber die kanonische Bedeutung stoppen
und fragen (Cross-Repo-Grenze).

**Leitprinzipien (gelten fuer jeden Schritt):** propose-don't-write, Default =
Abstinenz bei bindenden Werten, Tri-State (Umgebung ≠ Daten), kleine Commits +
frueher Draft-PR, bei Unsicherheit ueber Schema/Quelle/Recht stoppen und fragen.
