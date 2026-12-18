# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Fixed
- **change-diff no longer stays silently green when it checked nothing** (#PRNR).
  In the run of 2026-12-15 the GitHub runner could not reach `stadt-zuerich.ch`. The gate
  then blocked every service, the run passed, and the findings issue (#44) kept
  its stale state without notice. `tessera diff --json` now reports `checked`
  (pages actually compared) per service. A run with 0 compared pages despite
  baselines (unreachable sources, or an empty/broken `diff.json`) writes a
  warning and a job summary, and opens a rolling issue
  «Änderungsprüfung ohne Ergebnis — lokal prüfen» (label `source-change-blind`)
  with the local fallback. When that issue is opened, the open findings issue
  gets a one-time note. The blind issue closes itself once a run compares pages
  again. A broken `diff.json` can no longer close the findings issue as resolved.

### Added
- **Table quotes in maschinerie's spelling at the boundary** (#125). The crawl
  writes `reports/raw/<id>/tabellen.json` with each table row in both forms:
  tessera's «Kopf: Zelle; …» and maschinerie's `html-text.mjs` form, cells
  separated by spaces and without headers. The reconciliation also finds hand
  references quoted in maschinerie's form, including partial quotes. Reference
  proposals and the `source_quote`s of a new service file go out in that form.
  `out/<id>.json` and all gates stay in tessera's form. The PR body flags quotes
  it cannot convert (partial row) and values whose unit was only in the column
  header. Pilot report open item 11 is done.
- **Change baselines after run L6** for `abfall`, `heiraten`, `umzug-melden`,
  `fundsache` and `kita-platz` (#123): written locally on 2026-12-14 with
  `tessera fingerprint`, because the GitHub runners cannot reach the source
  pages. Pilot report open item 10 is done.
- **Pilot report: addendum «Lauf L6 nach Quellenänderungen».** Five services
  re-run after `diff` found changed pages (2026-12-14). Metrics with the
  confirmed L6 pairings, the cp1252 crash (#117), partial-quote matching
  (#118), the wrong check named in the PR text (#121), the `umzug-melden`
  hand-file fixes (maschinerie-zuerich#417, #418), five reconciliation PRs
  (maschinerie-zuerich#419–#423, all merged 2026-12-17), two adopted
  references for `kita-platz` (#425) and the evidence-workflow gaps fixed in
  maschinerie-zuerich#424. New open items 10 (commit the L6 fingerprint
  baseline) and 11 (table quote format).

### Changed
- **Step pairings for run L6.** `reports/eval/*.pairs.yaml` for
  `abfall`, `fundsache`, `heiraten`, `kita-platz` and `umzug-melden` follow
  the re-extraction of 2026-12-14 (pages changed after 2026-11-27); confirmed
  by the maintainer on 2026-12-15 (status `bestaetigt`, incl. `akteure:`). Extraction labels are taken from
  the `--propose-pairs` output, hand labels from `maschinerie-zuerich` main;
  `out/*.json` and the source pages were not read. `betreibung`, `parkplatz`
  and `umwelt` keep their confirmed L5 files.

### Added
- **Reconciliation recognises a hand quote inside a longer extracted quote.**
  The extraction often merges two sentences into one quote (e.g. deadline and
  earliest notification). If a hand-file quote of at least
  `MIN_QUOTE_CHARS` (25) normalised characters appears in full inside an
  extracted quote from the same page, it now counts as found again (it is
  verbatim, because the extracted quote passed the grounding gate), its
  `retrieved_at` is refreshed, and the PR body lists it as a partial quote.
  Replayed on `umzug-melden` from run L6: 6 instead of 3 references found
  (6, 7, 8 as partial quotes).
- **No more crash on «⚠»/«❌» in a Windows pipe.** Piped through
  `Tee-Object`, Python on Windows writes cp1252; a flag with «⚠» aborted
  `extract` (and «❌» `verify`) with `UnicodeEncodeError` after the first
  service, so the rest were never tried. `runguard.safe_console()` now sets
  `errors="replace"` on stdout/stderr at CLI start: such a character prints
  as «?» and the run goes on. Found in run L6 (2026-12-14).
- **v1 Definition of Done checked off** in `docs/v1-pipeline.md`, each item
  with its evidence (pilot report, run L5, maschinerie-zuerich#404–#411).
- **Pilot report: open item 9 done.** maschinerie-zuerich#413 adds
  `.github/workflows/tessera-belege.yml`, which regenerates the evidence
  aggregate on `tessera/*` branches and brings open tessera PRs up to date
  after each merge to `main` (variant a). The optional secret
  `TESSERA_BELEGE_TOKEN` is left to the maintainer.
- **Pilot report: addendum «Erster `pr`-Lauf mit Token».** Eight reconciliation
  PRs (maschinerie-zuerich#404–#411), one per service, each changing only
  `retrieved_at`; all merged after review on 2026-12-12. The DoD item «one
  draft PR per service» is met. New finding: every reconciliation PR makes
  the derived evidence aggregate (`data/belege/zh.json`) stale, so its
  `check:belege` gate fails until `npm run build:belege` is run. The PRs went
  through one by one; a proposal for automating this is open for the
  maintainer. Open items 6 and 8 are done, item 9 is new.
- **`pr` stops cleanly when GitHub rejects the token.** HTTP 401/403 from the
  GitHub API now ends the run with a clear message (token invalid, expired,
  revoked or without access to the target repo) and names the services not
  tried, instead of a traceback. Any other error ends only that service.
  Found in the first `pr` run with a token (2026-12-04).
- **`umzug-melden` pairing follows the corrected hand file.** Hand label 18
  now reads «Abmeldung über das Online-Formular einreichen»
  (maschinerie-zuerich#399). The pairing itself is unchanged and stays
  confirmed.
- **`extract` no longer leaves stale output behind, and a bad key stops the run
  at once** (`runguard.py`). Before each attempt the previous
  `out/<id>.json` and its flags move to `*.prev`. A failed attempt therefore
  leaves no output, and later steps report «fehlt» instead of working on an
  old extraction. An ordinary error (token limit, HTTP 429/529, network) ends
  only that service; the loop goes on and exits 1 with a summary. A rejected
  login (HTTP 401/403) or a missing key ends the whole run with a clear
  message and lists the services not tried. `validate`, `verify`, `eval` and
  `pr` also refuse an `out/<id>.json` older than the last crawl. Found in run
  L5, where an expired key aborted `extract` for all services with a
  traceback.
- **Step pairings for run L5 (2026-11-27), all eight services.** Curated from
  the `--propose-pairs` drafts against the hand files in maschinerie-zuerich
  (`reports/eval/*.pairs.yaml`), confirmed by the maintainer on 2026-11-27,
  `akteure:` included. They replace the L2/L4
  pairings for `fundsache` and `kita-platz`. Six files are new: `abfall`,
  `betreibung`, `umwelt`, `parkplatz`, `umzug-melden` and `heiraten`. Only
  start, decision and end nodes are marked `nicht_belegbar`; whether a
  missing content step is on the source pages has not been checked.
- **Pilot report: addendum «Lauf L5 und Phase C».** Metrics for all eight
  services. Low recall at `parkplatz`/`heiraten` measures the narrowed crawl
  (#106, #109), not the extraction. Low precision marks content the hand file
  does not model. Also covers the reconciliation without a token, two
  source/hand-file discrepancies (`umzug-melden`, `parkplatz`) and the 401
  abort as an operational finding. Open items 6–8 updated.
- **Phase C: four more services in `sources.yaml`.** `abfall`, `betreibung`,
  `umwelt` (noise reporting) and `heiraten` — low-risk, each with an existing,
  editorially maintained hand file in maschinerie-zuerich and sources only on
  `www.stadt-zuerich.ch` (ToU verdict in place). For them `pr` produces a
  reconciliation PR and `eval` measures against the hand file. All official
  URLs were checked on 2026-11-26 (HTTP 200, robots allowed, tessera user
  agent, 2 s delay). Not crawled yet. `heiraten` is marked medium risk: two of
  its hand references sit only in a Fedlex PDF.

### Fixed
- **Reconciliation PR names the right check for unmatched hand quotes.** The
  body and the reviewer checklist said `tessera verify --online` would check
  hand references the extraction did not find again. It does not: `verify`
  only reads `out/<id>.json`. Both now point to the drift check in
  `maschinerie-zuerich` (`npm run check:quotes:drift -- --file <id>.json` in
  `stadt-zuerich-next/`), which checks every reference of the hand file live,
  PDF sources included, and say to run it locally because the GitHub runners
  cannot reach the source pages. Found in the `kita-platz` dry run of L6.
- **Merge no longer links a step to a foreign reference.** `reference_ids` a
  step takes over from the extraction (new step, or a gap in a merged pair)
  name the extraction's references. They are now kept only if that reference
  was merged under the same number or appended as new; otherwise the link is
  removed and flagged as `dropped_reference_links` in the PR body. Found in a
  merge probe of `hund-anmelden`, where a step ended up pointing at a hand
  reference with different content and the contract validator stayed green.
- **Label guard counts content words only.** The guard now compares content
  words (same word or same stem), without stop words and without character
  similarity. Character similarity is around 0.5 for many German labels and let
  «Hund angeschafft oder mit Hund zugezogen» merge into «Hund online oder am
  Schalter anmelden». `evaluate`'s pairing heuristic is unchanged.

### Changed
- **`parkplatz` and `umzug-melden` without pages that yield no process text.**
  Their fingerprints held a 52-character entry, like `abfall` and `heiraten`
  before #106. `antragsformular-ap-privatpersonen.html` is an online form whose
  fields trafilatura drops; `umziehen-melden.html` is an overview of entry cards
  (now 380 characters, which is why issue #44 lists it as changed). Both are
  removed from `official_urls`; the process text is on the remaining pages.
- **`abfall` and `heiraten` without their overview pages.** The fingerprint
  run of 2026-11-26 (#105) extracted only 52 characters of skip links from
  `entsorgung.html` and `heiraten.html`: both are navigation hubs (cards and
  news teasers), not process pages. They are removed from `official_urls`;
  the hand files keep them as `source_url` (the reconciliation does not touch
  it).
- **Pilot report: from merge to reconciliation.** New addendum on the merge
  probe of `hund-anmelden` (a foreign step merged, a reference linked wrongly,
  validator green), the ID-pair analysis for `kita-platz` and `fundsache`, and
  the switch to reconciliation (#102, #103, maschinerie-zuerich #394) with the
  three maintainer decisions. Open item 6: the first real `pr` run. The
  rejected-quote proposal is marked as implemented (#88).
- **`tessera pr` reconciles against an existing hand file instead of merging.**
  `step_id` and `reference_id` are assigned anew by the model on every run, so
  they are no keys against an independently maintained hand file (merge probe
  of `hund-anmelden`: a foreign step merged, a reference linked wrongly; the
  `kita-platz` pilot: all 14 ID pairs foreign; `fundsache`: steps 13–15 would
  have been appended with edges to foreign numbers). `merge.sync_existing`
  replaces `merge_process`: the PR now changes only `retrieved_at` — of the
  process and of each hand reference whose quote the extraction found again
  verbatim on the same page (key: page without fragment + normalised quote).
  Steps, actors, texts, `status` and `meta.herkunft` stay untouched; no
  follow-up commit, no `quelle:tessera` label. The PR body carries a
  reconciliation report instead of the merge warning: references found / not
  found, found `unverifiziert` references (status is set by a human),
  unpaired extraction steps and quotes as proposals. A confirmed, current
  pairing file shows the mapping and limits proposals to unpaired steps
  (reading aid, not a gate). No change → no PR (report only in the bundle).
  Without a token, `pr` still reads the public target file, so the outbox
  bundle never lays the raw extraction over a hand file; `cmd_pr` no longer
  pre-writes that bundle. If the target file cannot be read (HTTP 403,
  network error), no PR and no bundle. The bundle is validated in both modes. The label guard
  and reference-link filter from the previous fix are gone with the ID merge.
- **`kita-platz` review notes follow the split appeal step.** The curated
  `review_notes` in `sources.yaml` (shown in the PR body, never in the prompt)
  still named the Bezirksrat as the appeal body. They now name the objections
  to the School Office and the Social Welfare Department (maschinerie-zuerich
  #382) and note that `bezirksrat` is in `actors[]` but on no step. The pilot
  report marks open items 4 (#77) and 5 (Actions may open PRs) as done.
- **Pilot report: `fundsache` step 9 no longer open.** maschinerie-zuerich #390
  removed the unsourced «… und Finderlohn nach OR» from the hand-file
  description of step 9 (all languages). The pairing compares labels only and
  is unchanged; the pilot report marks the item as done.
- **`kita-platz` pairing follows the split appeal step.** maschinerie-zuerich #382
  replaced the unsourced `bezirksrat` actor: hand step 15 is now the objection
  to the School Office, new hand step 21 the objection to the Social Welfare
  Department. The confirmed pairing carries the new label for 15 and a group
  for 21; both stay `nicht_belegbar` (evidence only in PDFs). Recall belegbar is
  unchanged (10/11).
- **`kita-platz` appeal step now sourced in the hand file.** maschinerie-zuerich
  #379 added two references to hand step 15 (objection to the contribution-factor
  confirmation and to the SBU decision), quoted from PDFs linked on `faq.html`.
  tessera v1 does not read PDFs, so the step stays `nicht_belegbar` for `eval`;
  the pairing note and the pilot report say where the evidence is.
- **`fundsache` pairing follows the corrected hand-file label.** maschinerie-zuerich
  #357 renamed hand step 5 to «Fund gemeldet» (the old «ggf. Finderlohn-Anspruch»
  rested on a quote that denies a finder's reward). The confirmed pairing
  carries the new label so `tessera eval` does not report it as stale; groups
  and status are unchanged. The pilot report marks the proposal as done.
- **Data contract 0.2.0 (`meta.herkunft`).** The canonical repo added the
  optional field `meta.herkunft` (maschinerie-zuerich#333). `SCHEMA_VERSION`
  is now `0.2.0`; examples and test fixtures follow. The contract validator
  accepts `meta.herkunft` and checks it with the same rules as the target CI:
  `art` in `redaktion|tessera|gemischt`, `tessera_prs` required for
  `tessera`/`gemischt` and empty for `redaktion`, `geprueft_am` a date that is
  neither in the future nor before `meta.erstellt`, and `schema_version`
  at least `0.2.0`. Before, the validator rejected every target file carrying
  the field, so tessera would have opened no PR for existing processes (#94).
- **`kita-platz` L4 pairing confirmed.** The maintainer confirmed the curated
  pairing for run L4 (incl. `akteure:`); `status` is now `bestaetigt`. Groups,
  notes and metrics are unchanged.
- **`kita-platz` run L4 recorded in the pilot report.** First run after #88/#89:
  0 % gate dropout (L1–L3: 7–15 %), recall belegbar 91 % (10/11), precision
  86 %. The "systematic" drop of "find a daycare place" was the link bug fixed
  in #89, not the model; the L3 addendum's guess is corrected in place.
- **`kita-platz` pairing for run L4 (after the link fix #89).** The first run
  with the fixed normalization dropped nothing (14 steps, 0 flags); "find a
  daycare place" (hand 2) is now extracted and grounded. The `--propose-pairs`
  draft is curated by the L3 rules; status `vorschlag`. Recall belegbar 10/11,
  precision 12/14. The L3 pairing stays in history.
- **`kita-platz` L3 pairing confirmed.** The maintainer confirmed the curated
  pairing for run L3 (incl. `akteure:`); `status` is now `bestaetigt`. Groups,
  notes and metrics are unchanged.
- **`kita-platz` run L3 recorded in the pilot report.** With the fourth source
  page the run finds the KiBEA financing application and its approval; recall
  belegbar 82 % (9/11, L2: 73 %), precision 82 %, 0 unverified binding
  references. The gate dropped "find a daycare place" for the third time and,
  this run, the main SBU channel via "Mein Konto"; the pairing notes now say
  so (the earlier guess that the dropped step was hand 10 was wrong).
- **`kita-platz` pairing for run L3 (four source pages).** The re-run after #83
  made the confirmed L2 pairing stale (new step ids). The `--propose-pairs` draft
  is curated by the L2 rules (grouped SBU channels, `nicht_belegbar`, actor
  map); status `vorschlag` until the maintainer confirms. The run now finds the
  KiBEA financing application and its approval (hand 20 and 11) from the new
  page; recall belegbar 9/11, precision 9/11. The L2 pairing stays in history.
- **Unquoted hand steps marked `nicht_belegbar` in the eval pairings.** After
  the source check, hand steps that no source page names are excluded from
  "recall belegbar" like start, decision and end nodes: `kita-platz` 4, 13, 15
  (waiting list, rejection, appeal) and `fundsache` 5, 7 (finder's reward,
  matching). L2 recall belegbar: `kita-platz` 57 % -> 73 %, `fundsache`
  57 % -> 80 %. Safekeeping (`fundsache` 4) stays countable — the source names it.
- **`kita-platz` now also crawls `fuer-kitas/subventionen.html`.** The page
  addresses daycare centres but is the only source for the financing
  application via KiBEA and for how the parental contribution is set (hand
  steps 11 and 20). Same domain, so the existing ToU verdict covers it;
  robots.txt allows it. `tessera diff` reports it as a new URL until the next
  `fingerprint` run; `reports/scraping-compliance.md` picks it up on the next
  `preflight`.
- **Missing branches checked against the sources.** For every hand-file step
  without a counterpart in the pilot's second run, the source pages were checked
  (2026-10-14). Waiting list, rejection and appeal (`kita-platz`) as well as
  finder's reward and matching (`fundsache`) are not on the pages, so their
  absence is not an extraction error; only safekeeping (`fundsache`) is a real
  gap. Two `kita-platz` steps live on a page outside `official_urls`. Recorded as
  an addendum to `reports/pilot-2026-10.md` and in the pairing-file notes;
  status and pairings are unchanged.
- **Eval pairings for `fundsache` and `kita-platz` confirmed.** The maintainer
  confirmed both curated pairing files (`reports/eval/*.pairs.yaml`, incl. the
  `akteure:` mapping); `status` is now `bestaetigt`, so `tessera eval` no longer
  marks the step pairing as "noch zu bestaetigen". Groups and mappings are
  unchanged; the pilot report notes the confirmation.
- **`kita-platz` reversed edge checked against the source.** The one reversed
  edge in the pilot (contract before handing in the subsidy documents) is not an
  extraction error: both steps appear only on `faq.html`, in separate questions,
  and no source page fixes their order — the model followed the FAQ order. The
  hand file's order is plausible but unquoted too. Recorded as an addendum to
  `reports/pilot-2026-10.md` and as a note in the pairing file.
- **`veranstaltung` stays paused after the pilot, with a new reason.** A local
  test run (2026-10-14, no `pr`) verified all 3 binding references (incl. the
  application lead time) and passed the high-risk validator, but produced only
  5 steps: permit decision, fee, rejection and appeal are not on the three
  source pages — they live in PDF ordinances of the Amtliche Sammlung
  (551.210/214/280), and v1 does not parse PDFs. The `paused` reason in
  `sources.yaml`, `CLAUDE.md`, README and `docs/v1-pipeline.md` now say so; the
  run is recorded as an addendum to `reports/pilot-2026-10.md`.
- **Order-plausibility check ignores FAQ pages.** On an FAQ page the text
  follows the questions, not the process. In the `kita-platz` pilot all 4
  order hints came from `faq.html`, while `tessera eval` found 0 reversed
  edges (5 exact, 1 shortcut) — pure false alarms. Pages whose URL path has
  `faq` or `haeufige-fragen` as a word of its own (`faq.html`, `/faq/`,
  `kita-faq.html`) no longer count as an order source; a quote that also
  stands on a normal page is still judged there. The actor check is
  unchanged.
- **`review_notes` in `sources.yaml`: hints for humans that never reach the
  prompt.** `notes` were labelled "for reviewers" but went verbatim into the
  extraction prompt, and they named the hand-modelled target file's actor ids
  (and, for some services, its expected references). In both pilots the model
  copied those ids although the sources never use them, so `tessera eval`
  partly measured the target against itself (`kita-platz`: actor flags for
  `schulamt`/`sozialdept`; `fundsache`: the listed fees/deadlines reappeared as
  references). Everything taken from the target file moved to `review_notes`,
  which the PR body shows to reviewers; `notes` keep general rules, sensitivity
  and scope. A config validator rejects `notes` that mention the target file
  (`Zieldatei`, `Handdatei`, `handmodell…`, `actors[]`). Pilot numbers from
  2026-10-12/13 for actors and references are marked as affected. Not changed:
  the `veranstaltung` extractor hint deliberately names the target's actors
  (merge consistency) — its eval actor/structure figures stay non-independent.
- **Pilot extended to `kita-platz`** (maintainer decision 2026-10-13). The
  first run (`fundsache`, 2026-10-12) showed no reversed or unsupported
  edges, no gate dropout and no invented steps, but it is a single service
  and its pairing is still a proposal. `veranstaltung` stays `paused` until a
  second low-risk run is measured; the pause reason in `sources.yaml` now
  names both services.

### Added
- **Follow-up commit with the own PR number in `meta.herkunft`.** The PR
  number exists only after the PR is opened, so `open_draft_pr` pushes a
  second commit to the same branch (`merge.apply_herkunft`): a new file
  becomes `tessera`, an existing `redaktion` file becomes `gemischt`, and the
  number joins `tessera_prs`. `geprueft_am` is never set. A target file
  without `herkunft` is left alone and flagged for the reviewer instead of
  guessed. Best effort: if the commit fails, the PR keeps its first state and
  the reviewer checklist asks for the manual entry. PRs also get the label
  `quelle:tessera` (#94).
- **Gate flags show the rejected quote of a dropped step or document.** In the
  `kita-platz` pilot (L3) the gate dropped "find a daycare place" for the third
  time and the main SBU channel, but the flags did not say what the model had
  quoted, so the cause (paraphrase? quote across list items?) needed a new run.
  The flag now ends with `Abgelehntes Zitat: «…»` — whitespace flattened, cut at
  `grounding.REJECTED_QUOTE_CHARS` (200). Flags are rendered (Markdown-
  neutralized) into the public PR body, so binding values in the quote are
  masked as `[Wert]` (strict lint); references are left out entirely — their
  quote is the value.
- **Pilot report** `reports/pilot-2026-10.md`: the first live pilot
  (`fundsache`, `kita-platz`, 2026-10-12 to 2026-10-14) — measured runs with
  their figures, the twelve findings with cause and fixing PR (#64–#77), what
  holds (nothing invented, cardinal rule, order, actors, binding references
  after #74–#76), what does not (decision/rejection/appeal branches, run-to-run
  variance, kita references), the limits of the measurement (pairings are
  unconfirmed proposals) and the open maintainer items. Recommends a
  `veranstaltung` test run without `pr`, which only the maintainer can unlock.
- **Actor mapping for `tessera eval`** (`akteure:` in
  `reports/eval/<id>.pairs.yaml`). Since `notes` no longer leak the target
  file's actor ids (#70), the model names roles as the source does
  ("Schul- und Sportdepartement", "Finder:in"); `eval` matched only the
  `actors[]` id and label, so 12 (`fundsache`) and 4 (`kita-platz`) actors
  counted as unmapped and their steps were never checked for a wrong actor.
  The new section maps a source name to an `actors[]` id (`Name: id`),
  excludes it on purpose (`Name: null`, e.g. a website as "actor") or leaves
  it open (`Name: ""`). Stale names (not in the extraction) and unknown ids
  abort `eval` with every problem listed. The report separates unmapped from
  deliberately excluded actors and lists the target file's `actors[]` as a
  lookup; `--propose-pairs` pre-fills unmatched names as open. Both pilot
  pairing files carry a proposed mapping taken from their `review_notes`.
- **Hand-kept step pairing for `tessera eval`** (`reports/eval/<id>.pairs.yaml`).
  The label heuristic pairs 1:1 by word overlap; in the `fundsache` pilot at
  least 5 of its 7 pairs were wrong (e.g. "hand in to tram staff" <-> "get the
  item back"), which also skewed the edge and actor figures. The file holds
  groups of n extracted to m hand steps, one-sided groups for steps
  deliberately left unpaired, and `nicht_belegbar` for start/decision/end nodes
  the source does not state verbatim (the report then adds recall without
  them). When the file exists it alone decides; `eval` rejects a file with
  missing, duplicate, unknown or stale steps (label differs from the current
  file) and lists every problem. `tessera eval --propose-pairs` drafts the file
  from the heuristic and never overwrites. The report states which pairing it
  used and its status (`vorschlag`/`bestaetigt`). First file:
  `reports/eval/fundsache.pairs.yaml`, a proposal derived from the pilot
  report's labels, to be confirmed by the maintainer.

### Fixed
- **Grounding: Markdown links whose URL contains parentheses.** `normalize`
  reduces `[text](url)` to `text`, but the pattern ended at the first `)`. The
  city-map link on `kitaplatz-finden.html` carries `…Basiskarte+(…ansicht)&map=…`,
  so the rest of the URL landed mid-sentence and a verbatim quote failed the
  gate: «Kita-Platz suchen» was dropped in all four `kita-platz` runs. The
  rejected quote in the new flag (#88) showed it. The pattern now allows one
  level of nested parentheses. Because `diff` hashes the normalized text, the
  `kita-platz` fingerprints of `faq.html` and `kitaplatz-finden.html` change
  once (checked: `fundsache`, `parkplatz`, `umzug-melden` unchanged) — re-run
  the `fingerprint` workflow for `kita-platz` after merging.
- **Fee references quoted the sentence that merely mentions the fee.** After
  the fee table reached the corpus (#75), the model still quoted "Bei Abholung
  eines Fundgegenstandes wird eine Gebühr erhoben" (with a link to the table)
  instead of a table row, so the label/value gate rightly kept the reference
  `unverifiziert`. Both extraction passes now require the quote of a
  value-bearing reference to contain the value itself, to quote where the
  value stands (another page if need be) and, for a table, a whole row in the
  "header: cell; header: cell" form `webcomponents.expand` produces. A test
  keeps prompt and row format in sync.
- **Genitive time units were invisible to the binding-value checks.**
  "nach Ablauf eines Monats", "innert eines Jahres" or "des Tages" did not
  count as a deadline (units knew only `Monat/Monate/Monaten`). In the
  `fundsache` pilot the verbatim legal sentence "… dürfen bereits nach Ablauf
  eines Monats versteigert … werden" was therefore judged value-free and the
  reference «Verkürzte Versteigerungsfrist» downgraded in every run. Units now
  include the genitive (`Tages`, `Monats`, `Jahres`, `Werktages`) in the gate
  and the lint; compounds such as "Tagesstruktur" still do not match.
- **Tables and section headings from stadt-zuerich.ch were lost in the crawl.**
  The city's design system ships tables as `<stzh-datatable columns="[JSON]"
  rows="[JSON]">` and headings as `<stzh-heading>`; only JavaScript turns them
  into visible HTML, so trafilatura dropped them. In the `fundsache` pilot the
  whole fee table ("Gebühren bei Abholung", CHF 5.00–50.00, 5 % above
  2'000) was missing, so the fee reference could never be verified; a
  7-row example on `kita-platz/faq.html` was missing too. New
  `webcomponents.expand` resolves both before trafilatura in every HTML-to-text
  path (crawl, `fingerprint`/`diff`, `verify --online`): each table row becomes
  a paragraph "header: cell; header: cell" (every fragment verbatim from the
  page, headers repeated per row, as a screen reader reads tables), headings
  become `<hN>`. A row quote now carries its unit ("Gebühr in CHF: 10.00"), and
  the binding checks accept "CHF: 10.00". Unreadable JSON leaves the element
  untouched. **Page fingerprints of affected pages change once** — re-run
  `tessera fingerprint` for `fundsache` and `kita-platz` after merging.
- **Swiss franc amounts were invisible to the binding-value checks.** The
  money patterns knew `CHF`, `Fr.` and `Franken`, but not "Schweizer
  Franken", "Rappen" or written-out amounts ("fünfzig Franken"). Two effects,
  found in the `fundsache` pilot: (1) the label/value gate judged the verbatim
  quote "… einen Express-Zuschlag von 50 Schweizer Franken" as carrying no
  value, so the reference was downgraded to `unverifiziert` and its quote
  discarded in every run; (2) the cardinal-rule lint would have let a step
  label like "Zuschlag von 50 Schweizer Franken" through. Both now match
  (digits + "Schweizer Franken"/"Rappen" in the lint; written-out amounts in
  the gate and the strict high-risk lint only, like written-out deadlines).
  The lint only gets stricter.
- **`scripts/tessera.ps1` failed in every new PowerShell window** with
  `CommandNotFoundException` unless the venv was activated first: it loaded
  `.env` but then called `tessera` from `PATH`. It now runs
  `.venv\Scripts\tessera.exe` (or `.venv/bin/tessera`) from the repo when that
  exists, falls back to `PATH` otherwise, and passes `tessera`'s exit code on.
  Checked with PowerShell 7.4 on Linux: fake `tessera` in `.venv/bin` is found
  without activation, `.env` is loaded, exit code 3 comes through; without
  `.venv` the `PATH` fallback applies.
- **`tessera extract` failed with `XProcess steps: Field required` /
  `Exceeded maximum output retries (1)`.** pydantic-ai sends Anthropic
  `max_tokens=4096` unless told otherwise; an XProcess with verbatim quotes
  from several pages is longer. The API closes the truncated tool input into
  valid but incomplete JSON, so validation sees a missing `steps` instead of
  a length error, and the retry hits the same limit. Both passes now send
  `max_tokens=32000` for `anthropic:` models (override: `TESSERA_MAX_TOKENS`;
  other providers keep their default). If a pass still returns no valid
  XProcess, the run ends with a short message naming the limit instead of a
  pydantic-ai traceback. Reproduced against a local fake of the Messages API:
  `main` sent `max_tokens=4096`; a truncated reply produces exactly the pilot's
  error; with the fix the request carries 32000 (streamed).
- **`tessera extract` failed on a fresh install with `TypeError: Invalid
  http_client argument ... this SDK uses httpx2`.** `anthropic` 1.0+ is built
  on `httpx2` and rejects the `httpx.AsyncClient` that pydantic-ai 2.13 passes
  in; nothing pinned the transitive `anthropic`, so pip took 1.13. Now pinned
  to `anthropic==0.125.0` (last 0.x, `httpx<1`) in `constraints.txt`, verified
  with `pip check` and an Agent construction + request against a closed port.
  README and `docs/v1-pipeline.md` install with `-c constraints.txt`;
  `tests/test_reproducibility.py` fails if the pin moves to 1.x.
- **`scripts/tessera.ps1` failed to parse under Windows PowerShell 5.1.** PS 5.1
  reads a `.ps1` file without BOM as Windows-1252; the UTF-8 em dash (`E2 80
  94`) became `â€”`, and `0x94` is a typographic quote there, which ends the
  string -> `TerminatorExpectedAtEndOfString`. The script is now pure ASCII,
  and `tests/test_scripts_ascii.py` (in `contract-check.yml`) fails on any
  non-ASCII byte in `scripts/*.ps1` (verified red against the old script).

### Removed
- **Full page text of official sources removed from the public repo.**
  `reports/fingerprints/<id>/*.txt` held the whole normalised text of 22
  pages from stadt-zuerich.ch and zh.ch (~64 KB). Both sites' terms of use
  allow only viewing, downloading for personal use and printing; any further
  use needs the rights holders' consent. The text files are deleted; the
  baselines (`*.json`) keep only `sha256` and `chars` (hashes and counts
  unchanged, `text_file` references dropped), so `change-diff` detects changes
  exactly as before. `tessera fingerprint` now writes the page text only
  locally to the git-ignored `reports/raw/fingerprints/`, so a local `diff`
  still shows excerpts; the CI cron has no text and reports changed URLs
  without an excerpt. Guarded twice: `.gitignore` blocks
  `reports/fingerprints/*/`, and `tests/test_diff.py` fails if anything but the
  JSON baselines and the README sits there (verified red against the 22 files
  first). The files remain reachable in git history; purging them would need a
  rewrite of `main` (maintainer decision).

### Changed
- **`fingerprint`, `diff` and `verify --online` are behind the robots/ToU
  gate too.** Until now only `crawl` was gated; the monitoring commands fetched
  the source pages without either check, and `fingerprint` even committed their
  full text. `preflight.crawl_gate_reason` is now the one gate for every
  automated fetch (freshness, robots, terms of use; `paused` deliberately not
  included — it stops extraction, not monitoring). `diff` reports a gated
  service as `{"id", "gated": reason}` without fetching it (notice, no error
  exit); `fingerprint` writes no baseline and exits 1; `verify --online` checks
  a gated service offline only, and for a released one fetches only the
  domains of its `official_urls` (`verify.restrict_hosts`) — a reference deep
  link to any other domain is never requested and reported as the new state
  `nicht-freigegeben` (policy, not a data problem). The three workflows run
  `tessera preflight` first (the gate file is git-ignored). The `change-diff`
  issue script treats gated services as "not checked": it no longer closes an
  open issue as resolved when nothing was checked, and lists gated services in
  the issue (script exercised with Node against a fake GitHub API).
  `link-rot` installs `trafilatura` (already pinned) for the same page text as
  locally; the `extract_text` fallback now decodes HTML entities.

### Added
- **Terms of use are a crawl gate (ToU gate).** Until now the preflight only
  listed one terms-of-use link per domain with the note "manual review
  maintainer", with no effect on crawling. Now `sources.yaml` has a
  `terms_of_use` section (domain → `url`, `verdict`
  `ausstehend|erlaubt|verboten`, `reviewed_at`, `version_marker`, `basis`) that
  only the maintainer fills in. `preflight.tou_check` releases a domain only
  for `erlaubt` with a date, a stated basis and a `version_marker` that still
  appears verbatim on the live terms page — changed terms, a moved page (404)
  or a network error block it again on their own. The gate file carries
  `tou_allowed` / `tou_blocked` per service; `require_allowed` refuses the
  crawl unless *every* domain of the service is released, and treats a gate
  file without the field as not released. The compliance report shows the
  review and gate per domain and the crawl gate per service. Both domains are
  entered with `verdict: ausstehend`, so **every crawl is blocked until the
  maintainer records the reviews**. Verified against the live pages (release
  with the correct version line, block with a wrong one, every-domain rule).

### Fixed
- **Dead terms-of-use links.** The documented links
  (`stadt-zuerich.ch/de/impressum.html`, `zh.ch/de/impressum-rechtliches.html`)
  returned HTTP 404; `KNOWN_TERMS` is removed, the current footer links
  (`/de/service/rechtliche-hinweise.html`, `/de/nutzungshinweise.html`) live
  in `terms_of_use`. `reports/` regenerated by a real `tessera preflight` run.

### Changed
- **`veranstaltung` paused until the pilot** (maintainer decision). The
  high-risk case is no longer extracted automatically until a low-risk service
  (`hund-anmelden`) has run live and been measured with `tessera eval`. New
  optional per-service field `paused: "<reason>"` in `sources.yaml` (instead of
  removing the service, which would also have stopped the weekly `change-diff`
  monitoring and orphaned its fresh fingerprint baseline): `crawl`, `extract`
  and `pr` refuse a paused service — skipped with a notice without `--id`, a
  hard stop with `--id` — and `crawl_process` / `steps.run_extract` enforce it
  again so neither a direct call nor stale snapshots trigger anything.
  `preflight`, `verify`, `fingerprint`, `diff` and `eval` keep reading and
  monitoring it; `validate` does not count a paused service's missing output
  as an error. Gate logic in `preflight.paused_reason` /
  `require_extraction_enabled` (stdlib, `tests/test_preflight_gate.py`).
  Re-enabling = removing the `paused` line.

### Added
- **`fingerprint.yml`** — manually dispatched workflow (`workflow_dispatch`,
  input `ids`) that runs `tessera fingerprint` on the same GitHub runner as the
  weekly `change-diff.yml` (same SSR path, same pinned deps, so baseline and
  diff hashes come from one environment) and files the result as a **draft PR**
  on a branch `fingerprint/run-<id>` — never to `main`. Aborts without a commit
  if a requested service yields no reachable URL (environment findings are not
  frozen into a baseline); IDs are validated as kebab-case and passed via ENV.
  Covered by `tests/test_reproducibility.py`. Motivation: `kita-platz` and
  `veranstaltung` had no baseline, so `change-diff` skipped them silently — for
  `veranstaltung` (high risk) a source change would have gone unnoticed.
- **`tessera eval` — measure the extraction against the hand-modelled target
  file** (`src/tessera/evaluate.py`, `cli.cmd_eval`; covered by
  `tests/test_evaluate.py`, wired into `contract-check.yml`). Until now every
  gate was verified against fixtures only; how good a real extraction is was
  unknown. The human-reviewed v0 files in `maschinerie-zuerich` are a ready
  yardstick. `eval` pairs steps (and references) greedily by the merge guard's
  label similarity — every pair is listed in the report — and reports step
  recall/precision, unpaired hand steps as **possible gaps** (the omission the
  grounding gate does not treat as an error), edges between paired steps as
  **exact / shortcut / reversed / unsupported** plus missed hand edges,
  reference pairing and `source_url` differences, actors against the hand
  file's `actors[]`, gate dropout from the flags file, and the strict
  cardinal-rule lint on **both** sides (hits in the hand file are the
  false-positive baseline). Reads the hand file read-only from `TARGET_REPO`
  (`GITHUB_TOKEN` optional) or locally via `--against PATH`; 401/403/network
  errors are reported as environment findings, not tracebacks. Writes only
  `reports/eval/<id>.md` — never `out/`, never a PR.
- **Bridged edges are visible; hard stop for high-risk cases.** When the
  grounding gate drops a step, its successors inherit its predecessors — a
  direct sequence the source does not back. `grounding.apply_gate` now flags
  every edge the rewiring *creates* (edges that already existed directly do
  not count) and every predecessor lost without replacement
  (`BRIDGE_FLAG_PREFIX`). The PR body lists them in their own section with a
  checklist item; for high-risk cases `contracts.no_bridged_edges_high_risk`
  at the `ground` boundary stops the pipeline (no `out/` artifact).
- **Plausibility hints for what the gate does not check**
  (`src/tessera/plausibility.py`, new `plausibility` component between
  `ground` and `screen`; `tests/test_plausibility.py`). Order: an edge whose
  predecessor quote stands behind the successor quote on *every* shared page
  is flagged. Actor: a role whose normalised form (as in the merge's actor
  reconciliation) appears nowhere in the corpus is flagged. Flag, not gate —
  the process is never changed; the PR body unlocks a checklist item.
  `grounding.Corpus.find` added for comparable quote positions.

### Removed
- **No more Leichte Sprache from the extraction.** `CLAUDE.md` excludes
  automatic Leichte-Sprache generation for v1, yet the prompts asked the LLM to
  fill `ls` — the only LLM free text without any mechanical gate. `XText` now
  carries `de` only (`extra="forbid"` rejects `ls`), `_i18n` never writes
  `ls`, the prompts and the `veranstaltung` hint no longer mention it, and
  `contracts.struktur_only` treats a non-empty `ls` as a contract violation.
  The PR body's `ls` review section and checklist item are gone. The data
  contract is unchanged: `ls` stays a canonical locale key, filled by hand in
  the Maschinerie and preserved by the merge.

### Fixed
- **High-risk governance note in the PR body.** It claimed tessera does
  "**not** extract [the process] automatically in v1" — false since
  `veranstaltung` was enabled. A tessera PR is by definition automatically
  extracted; the note now says so.

### Changed
- **ruff cleanup, and the first lint gate** (`.github/workflows/lint.yml`).
  Until now no linter ran in this repository. Four parts:
  - **Pin:** `ruff==0.16.9` in `constraints.txt` — the repo's single source
    for exact pins; the `dev` extra carries the range `>=0.16,<0.17` like the
    other dependencies. `tests/test_reproducibility.py` now covers `lint.yml`
    too, so the workflow cannot install an unpinned ruff. A version gate holds
    the pin against the running binary before the gates run; it was checked
    against a ruff 0.15.8 earlier on `PATH` and fired.
  - **Findings:** all 21 under the rule set pinned in #50 fixed — 13
    automatically (import order, unused imports `sys`, `copy`,
    `HIGH_RISK_RATIONALE`, placeholder-less f-strings), 7× `E741` renamed
    (`l` → `link`; the `TypeVar`s `I`/`O` in `component.py` → `InT`/`OutT`,
    used only inside that module), 1× `E731` (a lambda redefined on every loop
    pass in `preflight.py` → one local function, same precedence).
  - **Format:** first `ruff format` pass over 39 files at `line-length = 110`,
    now explicit. Measured, not chosen: the pass changed 1269 lines at 88,
    717 at 100, **638 at 110** and 691 at 120.
  - **Proof it is behaviour-neutral:** 27 of the 39 changed Python files have
    an identical AST before and after; 4 differ only in import order (same set
    of imports, rest of the AST identical); the remaining 8 are the intended
    edits above. All 16 test scripts of `contract-check.yml` pass before and
    after.
- **ruff rule set pinned explicitly** (`[tool.ruff.lint]`: `E, F, W, I, UP`,
  without `E501` — the set the portfolio's servers use). Without `select`,
  ruff's default applied, and that default grew from 59 rules (0.15.8:
  E4/E7/E9/F) to 413 in 0.16 (adding B, SIM, RUF, PL, DTZ and more). With
  `ruff` unpinned in the `dev` extra, whichever version happened to be
  installed decided what "clean" meant — 95+ findings under 0.16's default,
  21 under the pinned set. Configuration only: no code was changed, and no CI
  workflow runs ruff in this repository, so nothing turns red. The 21 findings
  (13 auto-fixable: import order, unused imports, placeholder-less f-strings;
  7× `E741` ambiguous names `l`/`I`/`O`, 1× `E731`) are left for a separate
  change together with a first `ruff format` pass and a lint gate.

### Added
- **Specialized `veranstaltung` extractor via the registry**
  (`src/tessera/extractors/veranstaltung.py`, `extractors/__init__.py`;
  covered by `tests/test_extractors_veranstaltung.py`, wired into
  `contract-check.yml`): a first specialized extractor demonstrates the
  zoo-style registry (step 2) — it is added *without touching* existing
  extractors or the pipeline (`steps.py`). It claims exactly the high-risk
  `veranstaltung` service via `handles(proc)` and falls back to the generic
  two-pass extractor for every other service. Its only difference is a
  curated **domain hint** (canonical actors `veranstalter/stapo-bew/
  fachstellen/statthalter`, the typical Gesuch → Prüfung → Fachstellen →
  Auflagen → Entscheid shape, a sharpened cardinal-rule reminder) threaded
  into the existing LLM path through a new backward-compatible
  `domain_hint=""` parameter on `extract.build_extract_prompt` /
  `build_review_prompt` / `extract_process` (empty hint → byte-identical
  prompt as before). The hint changes only the *instruction*: grounding,
  the cardinal rule, struktur-only, and the high-risk disclaimer
  (`schema.to_contract`) stay centrally enforced downstream, so the hint can
  never force ungrounded output — and the hint itself carries no binding
  value (guarded by `BINDING_VALUE_STRICT` in the test). Built-in extractors
  self-register on import of `tessera.registry`.
- **Diff excerpts for source changes** (`src/tessera/diff.py`,
  `change-diff.yml`; review package 6b, maintainer-approved full-text
  baselines): `tessera fingerprint` now also commits the line-wise normalised
  page text per URL (`reports/fingerprints/<id>/NN-slug.txt`, provenance
  README added) alongside the hash. When `tessera diff` detects a content
  change it emits a capped unified-diff excerpt baseline vs. live
  (`MAX_EXCERPT_LINES` = 20, long lines truncated) — in the CLI output, in
  `--json` (`excerpts` map), and rendered as a ```diff block in the rolling
  `source-change` issue, which now shows *what* changed instead of only which
  URL. The change hash is still computed over the whole-text normalisation,
  so existing hash-only baselines stay valid — they simply yield no excerpt
  until the next `fingerprint` run adds the texts; stale text files of
  removed URLs are pruned. The issue body falls back to excerpt-less
  rendering above ~60k chars (GitHub limit). Covered by four new cases in
  `tests/test_diff.py`.
- **Injection screening** on the crawled corpus (`src/tessera/screening.py`,
  wired in `cli.cmd_extract`): the corpus is untrusted LLM input, and the
  grounding gate fundamentally cannot defend against prompt injection —
  injected page text is verbatim in the corpus and passes the gate (it proves
  provenance, not legitimacy). A small, deliberately high-precision heuristic
  now flags instruction-shaped patterns («ignore previous instructions»,
  «du bist jetzt …», «system prompt», output steering, «as a language
  model», the meta term «prompt injection») per source URL, with a context
  snippet. Policy: **flag, no gate** — a hit never blocks or discards
  anything (false positives must not cost data); findings land in the flags
  file and PR body, and any injection flag unlocks an extra reviewer
  checklist item («flagged passages did not steer the extraction»). Benign
  administrative phrasing («Den Anweisungen der Polizei ist Folge zu
  leisten») stays clean. Covered by `tests/test_screening.py` (stdlib, in
  `contract-check.yml`).
- Enabled the first high-risk case for automated extraction as a **deliberate
  exception**: `veranstaltung` (event permit on public ground) is now curated into
  `sources.yaml` (three stadt-zuerich.ch pages, HTTP 200 verified 2026-07-03; first
  URL = canonical `source_url`). Maximal gate: output only as a **draft PR**, merged
  by a human alone. `baugesuch` and `sozialhilfe` stay excluded. All three remain in
  `HIGH_RISK_IDS` (`src/tessera/risk.py`) — enablement is controlled solely by
  `sources.yaml`, so the heightened validator gate (ungrounded binding reference =
  error) fires regardless. `schema.to_contract` now emits the high-risk disclaimer
  key for high-risk ids; `HIGH_RISK_DISCLAIMER_KEY` is aligned to the canonical
  `Prozesse.disclaimerHochrisiko` carried by the hand-modelled target file. The
  fingerprint baseline for `veranstaltung` is seeded on the first `tessera run`
  (SSR-markdown, not reproducible offline); until then `tessera diff` reports
  `no_baseline` and skips it. Policy docs updated (`risk.py`, `CLAUDE.md`,
  `README*.md`, `docs/v1-pipeline.md`).
- v2 change-diff now files a GitHub issue instead of just going red: the weekly
  `change-diff.yml` runs `tessera diff --json` and an `actions/github-script` step
  opens/updates **one rolling issue** (label `source-change`) listing the changed
  pages / dead links per service, and auto-closes it when the next run is clean.
  `tessera diff --json` prints a machine-readable summary to stdout (human lines to
  stderr) via `diff.report_to_dict`; covered by `tests/test_diff.py`.
- Schema versioning: `SCHEMA_VERSION` is now a single source of truth in
  `src/tessera/contract.py`, shared by `schema.to_contract` (output) and the
  contract validator (check). A **differing** but SemVer-valid `schema_version` is
  a hint, not an error (a canonical file may belong to another contract
  generation — gate parity); a non-SemVer value stays a hard error. Bump procedure
  documented in `contract.py` and `docs/v1-pipeline.md`. Covered by
  `tests/test_contract_fields.py`.
- Curated `kita-platz` (Betreuungsgutschein / subsidised childcare) into the v1
  set (`sources.yaml`): three citizen-facing pages (costs & subsidies, finding a
  place, FAQ), all robots-allowed and HTTP 200 (verified 2026-06-28); pre-flight
  reports regenerated. **Income-dependent → sensitive**: structure-only stays
  mandatory (no personal data; income thresholds / subsidy amounts only as
  references — label without the number + deep-link + verbatim quote). Canonical
  target file carries `actors[]` (`eltern`, `kita`, `schulamt`, `sozialdept`,
  `bezirksrat`), so actor reconciliation applies on merge. Not a high-risk id per
  the registry (unlike `sozialhilfe`), but flagged for extra cardinal-rule care on
  review. This exhausts the risk-light v1 set (`hund-anmelden`, `umzug-melden`,
  `fundsache`, `parkplatz`, `kita-platz`).
- v2 change-detection: `tessera fingerprint` + `tessera diff` and the weekly
  `change-diff.yml` cron (`src/tessera/diff.py`). Fingerprint writes a committed
  baseline `reports/fingerprints/<id>.json` — per source URL a SHA-256 over the
  **normalized** page text (`grounding.normalize`), so cosmetic changes
  (whitespace/typography/markdown) do **not** trigger, only content changes. Diff
  re-crawls the live pages (same SSR path as crawl) and reports per URL:
  `geaendert` / `tot` / env (`blockiert`/`netzfehler`) / `neu` / `entfernt` /
  unchanged. Exit 1 on a dead link always; with `--fail-on-change` also on a
  content change (so the cron goes red and the maintainer re-extracts). Complements
  `tessera verify`: verify drifts the individual *cited quotes*, diff catches *any*
  page change (incl. a not-yet-cited new step). Fetch is injectable → tested
  without httpx (`tests/test_diff.py`, in CI). Seeded baselines committed for the
  current services (hund-anmelden, umzug-melden, fundsache, parkplatz).
- Richer grounded extraction to feed the target dashboard's indicators
  (digitalization & user-orientation) and reduce "unknown" cells: the extractor
  now also produces the additive canonical step fields **`type`**
  (start/input/prozess/entscheidung/loop/warten/ende, only when unambiguous) and
  **`documents`** (required papers per step). Documents are factual claims, so
  they pass the **same grounding gate** as steps — each carries an internal
  verbatim `source_quote` (stripped before output); an unverifiable document is
  dropped and flagged, never guessed (`src/tessera/schema.py`,
  `src/tessera/grounding.py`; `apply_gate` takes an optional `doc_quotes` map and
  stays backward compatible). Extraction instructions now also nudge consistent
  actor labels (so actor handoffs/media breaks are derivable) and filling
  `preconditions`/`ls` where source-backed. Covered by `tests/test_grounding.py`.
- Allowed the canonical additive top-level field `bewertung` in the contract
  validator (`scripts/validate_contract.py`). It lives in hand-maintained target
  files in `maschinerie-zuerich` and is preserved verbatim by the loss-free merge;
  tessera never generates it. Without it on the allowlist, a merged `parkplatz`
  state failed the contract validator (`Unbekanntes Feld: bewertung`) and no PR was
  opened, even though the target CI accepts the file — a gate-parity gap. tessera
  treats `bewertung`'s internal shape as opaque (validated canonically in the
  target repo). New stdlib test `tests/test_contract_fields.py` (wired into
  `contract-check.yml`): asserts `bewertung` is accepted and that a genuine foreign
  field is still rejected.
- Curated `parkplatz` (Anwohnerparkkarte) into the v1 set (`sources.yaml`): four
  citizen-facing pages (Parkbewilligungen overview, Anwohnerparkkarte, the
  private-person application form, and the AGB/legal page for fees + appeal), all
  robots-allowed and HTTP 200 (verified 2026-06-28); pre-flight reports
  regenerated. Parking fee and appeal deadline are references only (label without
  the number + deep-link + verbatim quote). The canonical target file carries
  `actors[]` (`halter`, `dav`, `stapo`, `statthalter`), so actor reconciliation
  applies on merge. `parkplatz` is **not** a high-risk id (the appeal step
  notwithstanding), unlike `baugesuch`/`sozialhilfe`.
- Key-/network-free pipeline integration test (`tests/test_pipeline_integration.py`,
  wired into `contract-check.yml`): exercises the `extract -> to_contract ->
  grounding.apply_gate -> validate_contract` leg with a hard-wired extraction
  answer (no LLM call), asserting that a source-backed step survives, an invented
  (ungrounded) step is dropped with transitive DAG rewiring, a verbatim-but-wrong-
  value-type reference is downgraded to abstinence, an unverifiable reference
  becomes `unverifiziert`, and the gated result passes the contract validator.
  Pure stdlib so it runs in CI without dependencies; when `pydantic` is present it
  additionally verifies that `to_contract` produces exactly the fixture (otherwise
  that one leg self-skips, logged — never silently passes).
- `.github/workflows/link-rot.yml` (scheduled weekly + manual dispatch): ongoing
  evidence hygiene — runs `tessera verify --online` over the published outputs
  (`out/*.json`). Tri-state holds: only a dead link (404/410) or real quote drift
  fails the job; a 403/policy block, network error, or JS-SPA is an environment
  finding and only logged. Lean install (`httpx`, `pyyaml`, `pydantic`) — no
  Crawl4AI/Playwright/pydantic-ai. No-op (exit 0) while no service is published;
  needs the outbound HTTPS net policy for the source domains (documented inline).
- Curated `fundsache` (Fundbüro) into the v1 set (`sources.yaml`): five
  citizen-facing VBZ Fundbüro pages, all robots-allowed and HTTP 200 (verified
  2026-06-28); pre-flight reports regenerated for all three services. Fees,
  deadlines, and finder's-reward are expected as references only (label without
  the number + deep-link + verbatim quote). The canonical target file carries
  `actors[]` (`person`, `fundbuero`), so actor reconciliation applies on merge.
- Label↔value gate against the "right page, wrong value" failure mode
  (`src/tessera/binding.py`, single source of truth for binding-value detection):
  a reference whose label names a binding value type (deadline/duration vs.
  fee/amount) must carry a `source_quote` that actually substantiates that type.
  Enforced as **abstinence** in the grounding gate (verbatim-but-wrong-type →
  downgraded to `unverifiziert`, quote dropped, flagged; a hard error for
  high-risk ids via the validator), and surfaced as a reviewer **hint** in the
  contract validator (which has no corpus) — opt-in promotable to a hard **error**
  via `--strict-label-value` or `TESSERA_STRICT_LABEL_VALUE` (the env var is
  inherited by `tessera validate`/`pr`), useful for hand-curated/merged target
  files that never pass through the grounding gate. The cardinal-rule lint now imports
  its `BINDING_VALUE` regex from `binding.py` (unchanged behaviour). Covered by
  `tests/test_binding.py` and a new grounding test (in CI).
- `tessera verify` — re-verification of existing outputs (propose-only, never
  writes to `out/`; report to `reports/verify/<id>.md`). Offline: label↔value
  findings. `--online`: **tri-state** reachability per `source_url`
  (`tot` 404/410 ≠ `blockiert` 403/policy ≠ `netzfehler`) and verbatim **drift**
  of each verified quote against the live page (identical normalization as on
  save; a detected JS-SPA shell is reported as "ungeprüft — needs rendering", not
  drift). Only dead links and real drift are data problems (exit 1); environment
  findings never fail the run. Tri-state classification lives in
  `src/tessera/reach.py`; the HTTP fetch is injectable so the offline path is
  tested without httpx (`tests/test_verify.py`, in CI).
- High-risk legal-case policy (`src/tessera/risk.py` as single source of truth):
  `baugesuch`, `sozialhilfe`, `veranstaltung` are reputation-critical and remain
  excluded from automated v1 extraction. Heightened review where they touch the
  pipeline: the contract validator turns an `unverifiziert`/ungrounded reference
  into a hard **error** (not a warning) for these ids, prints a `HOCHRISIKO`
  banner, and recommends a visible high-risk `disclaimer_key`; the draft PR body
  carries a prominent high-risk reviewer checklist. New stdlib tests
  (`tests/test_risk.py`) and fixtures (`examples/baugesuch.json`,
  `examples/invalid-high-risk-ungrounded.json`) wired into CI. Governance docs
  (README EN/DE, `docs/v1-pipeline.md`, `CLAUDE.md`) reconcile the "v1 is
  low-risk" story with v0 already shipping hand-authored heavy cases.
- Lossless field-wise merge against existing hand-curated target files
  (`src/tessera/merge.py`): existing non-empty i18n locales (`de/en/fr/it/ls`)
  and `description` blocks are never emptied; extraction only fills gaps and adds
  new structure, merged by business key (`step_id`/`reference_id`/`actor.id`).
  Non-mergeable cases are skipped, not impoverished. The draft PR carries a
  reviewer warning listing preserved/added fields, so tessera PRs pass the target
  repo's `check:regression` guard without `ALLOW_PROZESS_SHRINK`. Covered by
  `tests/test_merge.py` (in CI).
- v1 core pipeline (`src/tessera/`, plain loop, no orchestration framework):
  `preflight` (I14Y public API + eCH-0070 inventory -> `reports/coverage.md`;
  robots.txt/ToU -> `reports/scraping-compliance.md`, hard crawl gate on
  disallow), `crawl` (Crawl4AI -> Markdown snapshots, documented Trafilatura
  fallback), `extract` (pydantic-ai, strict structure-only schema, provider/
  model/key from ENV only), `grounding` (status-aware gate: unverifiable
  reference -> `unverifiziert` + flag, unverifiable step -> dropped + DAG
  rewiring + flag), `pr` (one draft PR per service against `TARGET_REPO`;
  without `GITHUB_TOKEN` the bundle lands in `out/outbox/`). Every output must
  pass `scripts/validate_contract.py` (exit 0) before a PR is built.
- Curated source list `sources.yaml` (hund-anmelden, umzug-melden); URLs
  manually verified 2026-06-11.
- stdlib tests for the grounding gate (`tests/test_grounding.py`) wired into CI.
- Machine-readable draft of the data contract as JSON Schema (`docs/process.schema.json`),
  explicitly non-canonical (canonical schema lives in `maschinerie-zuerich`).
- Dependency-free contract validator (`scripts/validate_contract.py`): structure,
  DAG integrity, reference integrity, grounding gate (`source_quote`), and a
  cardinal-rule lint (a binding value in a step label fails the check).
- Synthetic example fixtures (`examples/`): one valid process and one that
  intentionally violates the cardinal rule.
- v1 groundwork (offline, no new deps): curated `sources.yaml` (risk-light start
  set hund-anmelden + umzug-melden), pre-flight report templates
  (`reports/coverage.md`, `reports/scraping-compliance.md`), and the pipeline
  architecture (`docs/v1-pipeline.md`).

### Changed
- **GitHub Actions pinned to commit SHAs** (closes the maintainer TODO from
  review package 5): all `uses:` lines in `contract-check.yml`,
  `link-rot.yml` and `change-diff.yml` now reference immutable commit SHAs
  (with the release tag as a comment) instead of movable major tags —
  a hijacked tag can no longer inject code into the workflows. SHAs were
  resolved by the maintainer against the latest releases, so this is also a
  major bump (checkout v4→v7.0.0, setup-python v5→v6.3.0, github-script
  v7→v9.0.0, upload-artifact v4→v7.0.1); `contract-check` validates
  checkout/setup-python on this very PR, the two cron-only actions should be
  smoke-tested once via `workflow_dispatch`. New `.github/dependabot.yml`
  (github-actions ecosystem, monthly) keeps the pins from freezing stale.
- Ops/compliance hardening (review package 5):
  * **Crawl backoff implemented** (`crawl._ssr_fetch`): transient failures
    (connection/timeout, 5xx) are retried up to 3 attempts with 2s/4s
    exponential backoff — the politeness that
    `reports/scraping-compliance.md` promised but the code never had.
    Definitive answers (2xx/4xx) are never retried; the tri-state finding
    stays honest after the last attempt.
  * **Dependencies bounded and CI-pinned**: `pyproject.toml` now carries
    tested lower bounds + next-major caps (PyPI-verified 2026-07-04);
    the slim installs in `link-rot.yml`/`change-diff.yml` are pinned to
    exact versions so weekly crons don't silently pick up new releases.
    `trafilatura` moved from the `crawl-fallback` extra into core
    dependencies — since the SSR-first rework it is a runtime requirement
    of the crawl path, not a fallback. NOTE: pinning the GitHub Actions
    (`checkout`/`setup-python`/`github-script`/`upload-artifact`) to commit
    SHAs still needs the maintainer (tag→SHA resolution requires GitHub
    access outside this repo).
  * **eCH-0070 XLSX size guard** (`preflight.MAX_XLSX_BYTES` = 20 MiB):
    the externally downloaded workbook is not parsed if oversized
    (zip-bomb / wrong artefact behind the link) — reported as a coverage
    finding instead.
  * **Per-reference provenance**: `cmd_extract` now stamps each reference
    with the retrieval date of **its own** source page (from `meta.json`)
    instead of the newest date of the whole run.
  * **Token scope documented** (`.env.example`, `docs/v1-pipeline.md` A.2):
    fine-grained PAT, target repo only, exactly Contents + Pull requests
    read/write, with expiry.
  * Hygiene: removed the accidentally committed
    `tests/__pycache__/*.pyc` from the index (ignore rule already existed).
- Cardinal-rule lint gains a **strict tier for high-risk cases**
  (`src/tessera/binding.py` `BINDING_VALUE_STRICT`, applied in
  `scripts/validate_contract.py`): the narrow lint (digit + unit) stays
  unchanged and is always an error, but spelled-out deadlines («innert
  vierzehn Tagen»), date forms («31. März», ISO dates) and hour/minute
  durations previously slipped through rendered labels entirely. For
  high-risk ids (`risk.HIGH_RISK_IDS`) a strict-only hit is now a validator
  **error**; for all other services it is a hint (the broad patterns can
  match harmless phrasing — abstinence strictness belongs where the damage
  is greatest). The strict pattern is the union of the existing lint and the
  label↔value gate's time/money/date patterns — no new regex surface.
  New fixture `examples/invalid-high-risk-word-number.json` proves the check
  fires; covered by new cases in `tests/test_binding.py` and
  `tests/test_risk.py`.
- PR body reworked as reviewer UI and hardened as a security surface
  (`src/tessera/pr.py`): (1) a **reference table** (Label | Deep-Link |
  verbatim quote | status) puts the reviewer's most expensive check — does the
  quote really appear on the linked page? — one click away instead of buried
  in the JSON blob; (2) all **Leichte-Sprache (`ls`) texts** are listed in one
  section for content review (they are the only LLM free text without a
  mechanical gate); (3) **markdown neutralisation**: LLM/source text (title,
  labels, quotes, flags) is never interpolated raw — `_md`/`_md_code` escape
  markdown control characters and defuse @-mentions (U+2060 word joiner), so
  extracted text cannot fake checklist state, ping people, or instruct review
  bots; (4) a **body-size guard** replaces the embedded JSON block with a
  pointer once the body would exceed `MAX_BODY_CHARS` (GitHub caps PR bodies
  at 65 536 chars — previously a large process meant a hard 422); the JSON
  fence is now 4 backticks so a ``` inside a quote cannot break out; (5) the
  **branch force-reset is guarded**: an existing `tessera/<id>-<date>` branch
  is only reset if its head commit matches the tessera commit pattern —
  human follow-up commits on that branch abort the PR step instead of being
  silently overwritten. `pr.py`'s module imports are stdlib-only now (httpx
  lazy, config type-checking-only), so the body builder is covered by
  dependency-free CI tests (`tests/test_pr_body.py`, 9 cases, added to
  `contract-check.yml`).
- Field-wise merge hardened with a **label guard** for LLM-assigned keys
  (`src/tessera/merge.py`): `step_id`/`reference_id` are assigned by the LLM
  and are NOT stable business keys against an independently maintained target
  file — the same numeric id can denote a semantically different step. Before
  pairing two entries of the same id, their `label.de` are compared
  (`_label_similarity`: max of difflib character ratio and token overlap
  relative to the shorter label, umlaut-transliterated; threshold
  `LABEL_SIMILARITY_MIN = 0.5`). Below the threshold the pair is **not
  merged**: the existing entry stays untouched, the extraction's version is
  discarded, and the pair is flagged in `MergeReport.suspect_pairs` (rendered
  as its own «Offen» block in the PR body) — never fill gaps in the wrong
  step. A longer wording of the same step («Hund anmelden» vs. «Hund online
  oder am Schalter anmelden») and umlaut vs. ae/oe/ue spellings are not
  suspicious. `actors[]` keep semantic ids and need no guard.
- Merge **provenance exception**: `retrieved_at` (process level and per
  cleanly paired reference) now always takes the extraction's fresh crawl
  date instead of being «protected» as an existing non-blank value — an old
  retrieval date is wrong provenance for re-extracted content. Refreshes are
  recorded in `MergeReport.refreshed` and listed in the PR merge warning; if
  the extraction carries no `retrieved_at`, the existing one stays. Covered
  by six new cases in `tests/test_merge.py`.
- Grounding gate hardened with **per-URL grounding** for references
  (`src/tessera/grounding.py`, wired in `cli.cmd_extract` via a third
  `crawl.load_corpus` return value): when `corpus_by_url` is passed, a
  reference's `source_quote` must be found verbatim on the page of **its own
  `source_url`** — not merely anywhere in the concatenated corpus. Previously a
  deep link could point at a page that does not contain the quote (the drift
  check in `tessera verify --online` would only catch that after the fact).
  Quotes found on a *different* crawled page are downgraded to `unverifiziert`
  with a flag naming the page they actually appear on (easy reviewer fix); a
  `source_url` that matches no crawled snapshot is flagged as unverifiable.
  URL matching is conservative (whitespace/trailing-slash only, no fuzzing).
  Steps and documents carry no URL and keep grounding against the full corpus.
  Callers without `corpus_by_url` keep the old behaviour.
- Grounding gate now enforces a **minimum quote specificity**
  (`MIN_QUOTE_CHARS = 25` normalised characters): a one-word `source_quote`
  is a coincidental substring hit, not evidence. Too-short quotes downgrade a
  reference / drop a step or document with a dedicated flag («Zitat zu
  unspezifisch»). The extraction prompt already demands full sentences, so
  legitimate quotes are unaffected.
- Crawl gate now enforces **pre-flight freshness** (`src/tessera/preflight.py`):
  `require_allowed` rejects a gate entry whose `checked_at` is missing, invalid,
  in the future, or older than `MAX_GATE_AGE_DAYS = 7` — robots.txt and terms
  of use can change, so a stale «allowed» is no clearance (the docstring
  promised freshness; now the code enforces it). `preflight`'s module-level
  imports are stdlib-only now (httpx/openpyxl are lazy, the config import is
  type-checking-only, `ROOT` is computed locally like in `verify.py`/`diff.py`),
  so the gate logic is covered by dependency-free CI tests
  (`tests/test_preflight_gate.py`, added to `contract-check.yml`).
- LLM sampling: `temperature=0` is no longer sent to Anthropic models that
  reject sampling parameters (Opus 4.7/4.8, Fable, Mythos) — `src/tessera/extract.py`.
  pydantic-ai / the Anthropic SDK discard a set `temperature` on those models
  (warning, or a `400`), so the determinism it was meant to give silently
  evaporated. For these models reproducibility now rides on the prompt (and
  `effort`), not on sampling; `temperature=0` never guaranteed bit-identical
  outputs anyway. Older models and non-Anthropic providers still get
  `temperature=0` (gated by `_supports_sampling`).
- Extraction accuracy: the LLM step (`src/tessera/extract.py`) now runs in
  **two passes** — a draft plus a review/repair pass that checks the draft against
  the *same* corpus: it adds source-backed steps that were missed (recall),
  corrects wrong `depends_on` edges, and drops guessed elements. The review never
  invents evidence — the downstream grounding gate (`grounding.py`) still discards
  any element that is not verbatim-grounded, so recall rises without raising the
  hallucination risk. The pass is on by default; opt out with `TESSERA_REVIEW=0`.
- Crawl fetch order reversed to SSR-first (`src/tessera/crawl.py`): try httpx +
  Trafilatura first (most source pages are server-rendered and reachable via the
  proxy), auto-detect a real JS-SPA (app-shell markers / suspiciously little
  text) and only then fall back to a headless browser (Crawl4AI) — and only for
  that one URL. If the browser is unavailable in the environment, the app-shell
  is kept and the degradation is recorded honestly in `meta.json` (never faked).
  Snapshot metadata gains tri-state `state` and `spa_suspected`.
- Aligned the draft contract, JSON Schema, and validator to the canonical v0
  schema in `maschinerie-zuerich`: Leichte-Sprache locale key `leichte_sprache`
  → `ls`; `depends_on` now accepts `{step_id, condition?}` (condition is i18n) for
  conditional edges; `retrieved_at` accepts a day-precision date in addition to a
  full timestamp; `preconditions` is now a list of i18n objects.
- Added the canonical additive fields so the validator and JSON Schema accept real
  canonical process files 1:1: process `$schema`/`city`/`description`/`actors`/
  `legal_basis`/`sources`/`reife`/`meta`; step `type`/`description`/`documents`/
  `source_id`/`loops_back_to`; reference `status`. The grounding gate is now
  status-aware (`verifiziert` requires a quote; `unverifiziert` may omit it).
  Verified: all 8 live canonical process JSONs pass both the validator and the
  JSON Schema. New fixtures `extensions-showcase.json` and
  `invalid-grounding-verifiziert.json`.

### Fixed
- Draft-PR creation is now idempotent across re-runs (`src/tessera/pr.py`): the
  branch name is day-stamped (`tessera/<id>-<date>`), so a second run the same day
  used to crash with `422` on `POST /git/refs` ("reference already exists"). Now an
  existing branch is reset to base (`PATCH /git/refs/heads/...`, force) instead of
  aborting, and if a PR for that branch already exists the existing draft PR is
  reported rather than failing on the duplicate. Re-running a service updates its
  draft PR instead of erroring.
- Actor reconciliation now transliterates umlauts/ß before matching
  (`src/tessera/merge.py`): the LLM emits the original spelling (`"Fundbüro"`)
  while canonical `actors[].id`s are ASCII (`fundbuero`). Stripping non-alphanumerics
  dropped the `ü` (`fundbro`) and the match failed, so a known actor was wrongly
  flagged and `tessera pr` correctly refused the PR. `ü→ue`/`ä→ae`/`ö→oe`/`ß→ss`
  is deterministic CH-German equivalence (not fuzzy matching). Covered by
  `tests/test_merge.py` (real `fundsache` case: step actor `"Fundbüro"` → `fundbuero`).
- Grounding-gate normalization no longer drops *valid* verbatim quotes over
  invisible HTML→Markdown artifacts: zero-width characters (zero-width
  space/joiner, word-joiner U+2060, ZWNBSP/BOM U+FEFF — none of which `\s`
  matches) are stripped, and the ellipsis character `…` is unified with `...`.
  Previously a fee/deadline reference could be wrongly flagged `unverifiziert`
  just because the source carried an invisible separator the quote did not
  (`src/tessera/grounding.py`, covered by `tests/test_grounding.py`).
- Actor parity to match the target repo's `validate:prozesse`: when a process
  carries `actors[]`, every `steps[].actor` must be an `actors[].id`. The
  contract validator now treats a mismatch as an **error** (was a warning) —
  closing a gate-parity gap where a merged file passed locally but the target CI
  rejected it (PR #155). The field-wise merge (`src/tessera/merge.py`) now
  reconciles free-text extraction actors against the target's `actors[]`:
  exact, gender-neutral normalized matches are remapped to the id (e.g.
  `"Halter:in"` → `halter`); anything unresolved is **flagged, not guessed**
  (no invented `actors[]` entry with a guessed `type`) and surfaced in the PR
  body. `tessera pr` re-validates the actually-submitted (merged) file before
  opening a PR and refuses if the contract validator fails.

### Docs
- README (en/de): a "Secrets via `.env`" section under Configuration — how to set
  up `.env` from `.env.example` and load it per shell (bash `set -a; source` and a
  PowerShell `Import-DotEnv` function), why it beats re-typing `$env:`/`export`
  (single source on rotation, nothing in shell history/screenshots, gitignored),
  and the key caveats (load per shell, reload after rotation or hit
  `401 invalid x-api-key`, plaintext file). Notes that tessera reads `os.environ`
  only and does not auto-load `.env`.

### Planned
- v1: first extraction runs + draft PRs into Maschinerie (pipeline is built;
  needs a session with `ANTHROPIC_API_KEY` / `GITHUB_TOKEN` set by the maintainer),
  then widen the curated set (~10 processes).

## [0.0.1] - 2026-06-09

### Added
- Repository scaffold
- House rules for Claude Code (`CLAUDE.md`)
- Data contract draft (`docs/data-contract.md`)
- Curated-sources template (`sources.example.yaml`)
- Project metadata and intended dependencies (`pyproject.toml`)

> No functional pipeline yet. The extraction layer (v1) is gated behind the v0
> proof-of-value step in the `maschinerie-zuerich` repo.
