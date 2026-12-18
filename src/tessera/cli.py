"""tessera CLI — schlichte Schleife ueber die kuratierten Leistungen.

tessera preflight [--id ...]   Katalog-Abdeckung + robots/ToU-Check (Pflicht)
tessera crawl     [--id ...]   Quellseiten -> Markdown-Snapshots
tessera extract   [--id ...]   Snapshots -> Vertrags-JSON (LLM, Grounding-Gate)
tessera validate  [--id ...]   Vertrags-Validator auf out/<id>.json
tessera verify    [--id ...] [--online]
                               Re-Verifikation: Label<->Wert (netzfrei) und
                               mit --online Link-Rot (tri-state) + Beleg-Drift
tessera pr        [--id ...]   Draft-PR-Bundle bauen / einreichen
tessera fingerprint [--id ...] Aenderungs-Baseline schreiben (reports/fingerprints/)
tessera diff      [--id ...] [--fail-on-change]
                               Live-Quellseiten gegen die Baseline diffen
                               (v2 Aenderungs-Erkennung; ergaenzt `verify`)
tessera eval      [--id ...] [--against PFAD] [--propose-pairs]
                               out/<id>.json gegen die handmodellierte Zieldatei
                               messen -> reports/eval/<id>.md (kein PR); Schritt-
                               Paarung aus reports/eval/<id>.pairs.yaml, falls
                               vorhanden, sonst Heuristik. --propose-pairs legt
                               die Paarungsdatei als Vorschlag an
tessera run       [--id ...]   preflight..pr in Reihenfolge (ohne verify/eval)
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys

from .config import ROOT, SourcesConfig, load_sources

OUT = ROOT / "out"
FLAGS_SUFFIX = ".flags.json"
# = crawl.RAW; hier ohne Import, weil crawl httpx am Modulkopf laedt.
RAW = ROOT / "reports" / "raw"


def _stale(proc_id: str) -> str:
    """Grund, aus dem out/<id>.json veraltet ist (aelter als der letzte Crawl); leer = ok."""
    from .runguard import stale_reason  # noqa: PLC0415

    return stale_reason(OUT / f"{proc_id}.json", RAW / proc_id / "meta.json")


def _procs(cfg: SourcesConfig, ids: list[str] | None):
    if not ids:
        return cfg.processes
    return [cfg.by_id(i) for i in ids]


def _procs_for_extraction(cfg: SourcesConfig, ids: list[str] | None, command: str):
    """Wie `_procs`, aber ohne in sources.yaml pausierte Leistungen (`paused`).
    Ohne --id werden sie sichtbar uebersprungen; explizit per --id verlangt,
    bricht der Befehl hart ab (kein stilles Ignorieren eines Auftrags)."""
    from . import preflight  # noqa: PLC0415

    procs = _procs(cfg, ids)
    if ids:
        for proc in procs:
            preflight.require_extraction_enabled(proc)
        return procs
    active = []
    for proc in procs:
        reason = preflight.paused_reason(proc)
        if reason:
            print(f"  [{proc.id}] uebersprungen ({command}): Extraktion gesperrt — {reason}", file=sys.stderr)
        else:
            active.append(proc)
    return active


def cmd_preflight(cfg: SourcesConfig, ids: list[str] | None) -> int:
    from . import preflight  # noqa: PLC0415

    gate = preflight.run_preflight(cfg, only=ids)
    print("Preflight abgeschlossen -> reports/coverage.md, reports/scraping-compliance.md")
    blocked = {k: v for k, v in gate.items() if not v["allowed"] or not v.get("tou_allowed")}
    for pid, entry in gate.items():
        if not entry["allowed"]:
            status = "GESPERRT (robots)"
        elif not entry.get("tou_allowed"):
            reasons = "; ".join(f"{h}: {r}" for h, r in sorted((entry.get("tou_blocked") or {}).items()))
            status = f"GESPERRT (Nutzungsbedingungen — {reasons})"
        else:
            status = "freigegeben"
        print(f"  {pid}: {status}")
    if blocked:
        print("Gesperrte Leistungen NICHT crawlen — Maintainer fragen.", file=sys.stderr)
    return 0


def cmd_crawl(cfg: SourcesConfig, ids: list[str] | None) -> int:
    from . import crawl  # noqa: PLC0415

    for proc in _procs_for_extraction(cfg, ids, "crawl"):
        print(f"Crawle {proc.id} …")
        crawl.crawl_process(proc, cfg)
    return 0


def cmd_extract(cfg: SourcesConfig, ids: list[str] | None) -> int:
    from . import runguard, steps  # noqa: PLC0415
    from .component import ComponentError  # noqa: PLC0415

    OUT.mkdir(exist_ok=True)
    procs = list(_procs_for_extraction(cfg, ids, "extract"))
    failed: list[str] = []
    for index, proc in enumerate(procs):
        print(f"Extrahiere {proc.id} …")
        out_json = OUT / f"{proc.id}.json"
        flags_json = OUT / f"{proc.id}{FLAGS_SUFFIX}"
        # Vorige Ausgabe zuerst wegraeumen: scheitert dieser Versuch, arbeiten
        # validate/verify/eval/pr nicht still auf dem alten Stand weiter.
        retired = runguard.retire_previous([out_json, flags_json])
        # Validierte Component-Kette (load->extract->to_contract->ground->plausibility->screen).
        # Jede Grenze prueft Ein-/Ausgabe; eine Verletzung stoppt DIESE Leistung
        # hart (kein Muell in out/), die Schleife laeuft mit der naechsten weiter.
        try:
            result = steps.run_extract(proc)
        except ComponentError as exc:
            print(f"  [{proc.id}] {exc}", file=sys.stderr)
            failed.append(proc.id)
            _report_retired(proc.id, retired)
            continue
        except runguard.MissingKeyError as exc:
            # Gilt fuer jede Leistung — kein Weiterversuch.
            print(f"  [{proc.id}] {exc}", file=sys.stderr)
            _report_retired(proc.id, retired)
            return _abort_run(procs[index + 1 :])
        except SystemExit as exc:
            # z.B. Token-Limit, fehlende Snapshots: nur diese Leistung.
            print(f"  [{proc.id}] {exc}", file=sys.stderr)
            failed.append(proc.id)
            _report_retired(proc.id, retired)
            continue
        except Exception as exc:  # noqa: BLE001 — eine Leistung darf den Lauf nicht beenden
            status = runguard.auth_status(exc)
            if status is not None:
                print(
                    f"  [{proc.id}] Der LLM-Anbieter lehnt die Anmeldung ab (HTTP {status}): "
                    "API-Key ungueltig, abgelaufen oder ohne Berechtigung. Den Key erneuert der "
                    "Maintainer (CLAUDE.md, Credentials-Grenze), danach `tessera extract` erneut.",
                    file=sys.stderr,
                )
                _report_retired(proc.id, retired)
                return _abort_run(procs[index + 1 :])
            print(f"  [{proc.id}] Extraktion fehlgeschlagen — {runguard.describe(exc)}", file=sys.stderr)
            failed.append(proc.id)
            _report_retired(proc.id, retired)
            continue
        process, flags = result.process, result.flags
        out_json.write_text(json.dumps(process, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        flags_json.write_text(json.dumps(flags, indent=2, ensure_ascii=False), encoding="utf-8")
        print(f"  [{proc.id}] -> {out_json} ({len(process['steps'])} Schritte, {len(flags)} Flags)")
        for f in flags:
            print(f"    ⚠ {f}")
    if failed:
        print(
            f"Extraktion fehlgeschlagen fuer: {', '.join(failed)} "
            f"({len(procs) - len(failed)}/{len(procs)} extrahiert). Fuer diese Leistungen gibt es "
            "keine out/<id>.json — die Folgeschritte melden «fehlt».",
            file=sys.stderr,
        )
        return 1
    return 0


def _report_retired(proc_id: str, retired: list) -> None:
    if retired:
        names = ", ".join(f"out/{p.name}" for p in retired)
        print(f"  [{proc_id}] vorige Ausgabe liegt in {names} (nicht mehr verwendet).", file=sys.stderr)


def _abort_run(remaining: list) -> int:
    if remaining:
        names = ", ".join(p.id for p in remaining)
        print(f"Abbruch des Laufs — nicht versucht: {names}.", file=sys.stderr)
    return 1


def cmd_validate(cfg: SourcesConfig, ids: list[str] | None) -> int:
    rc = 0
    for proc in _procs(cfg, ids):
        out_json = OUT / f"{proc.id}.json"
        if not out_json.exists():
            if getattr(proc, "paused", ""):
                # Pausiert -> bewusst nicht extrahiert; das ist kein Fehler
                # (sonst scheiterte `tessera run` ohne --id an jeder Sperre).
                print(f"  [{proc.id}] keine Ausgabe — Extraktion gesperrt (sources.yaml).", file=sys.stderr)
                continue
            print(f"  [{proc.id}] out/{proc.id}.json fehlt — zuerst `tessera extract`.", file=sys.stderr)
            rc = 1
            continue
        if stale := _stale(proc.id):
            print(f"  [{proc.id}] {stale}", file=sys.stderr)
            rc = 1
            continue
        # Eingangskontrolle fuer JEDE Ausgabe: der Vertrags-Validator muss Exit 0 liefern.
        result = subprocess.run(
            [sys.executable, str(ROOT / "scripts" / "validate_contract.py"), str(out_json)]
        )
        rc = rc or result.returncode
    return rc


def cmd_verify(cfg: SourcesConfig, ids: list[str] | None, online: bool = False) -> int:
    """Re-Verifikation bestehender Ausgaben (propose-only, schreibt nie in out/).

    Netzfrei: Label<->Wert-Befunde. Mit --online zusaetzlich tri-state
    Erreichbarkeit (tot/blockiert/netzfehler) und Beleg-Drift gegen die
    Live-Seite. Exit 1 NUR bei echten Datenproblemen (toter Link / Drift);
    Umgebungsbefunde (Block/Netzfehler/SPA) lassen den Lauf nicht scheitern.

    --online steht hinter dem robots-/ToU-Gate: eine gesperrte Leistung wird
    nur netzfrei geprueft (Hinweis, kein Fehler), und abgerufen werden nur die
    Domains ihrer official_urls — ein Deep-Link auf eine andere Domain bleibt
    unangefragt (`nicht-freigegeben`).
    """
    from . import preflight  # noqa: PLC0415
    from . import verify as verify_mod  # noqa: PLC0415

    rc = 0
    fetch = None
    client = None
    if online:
        import httpx  # noqa: PLC0415 — nur im Online-Modus

        ua = cfg.crawler.user_agent
        client = httpx.Client(headers={"User-Agent": ua}, timeout=30, follow_redirects=True)
        fetch = verify_mod.make_http_fetcher(client)
    try:
        for proc in _procs(cfg, ids):
            out_json = OUT / f"{proc.id}.json"
            if not out_json.exists():
                print(f"  [{proc.id}] out/{proc.id}.json fehlt — zuerst `tessera extract`.", file=sys.stderr)
                rc = 1
                continue
            if stale := _stale(proc.id):
                print(f"  [{proc.id}] {stale}", file=sys.stderr)
                rc = 1
                continue
            process = json.loads(out_json.read_text(encoding="utf-8"))
            proc_fetch = None
            if fetch is not None:
                reason = preflight.crawl_gate_reason(proc)
                if reason:
                    print(f"  [{proc.id}] online-Pruefung uebersprungen (Gate): {reason}", file=sys.stderr)
                else:
                    proc_fetch = verify_mod.restrict_hosts(fetch, preflight.released_hosts(proc))
            rep = verify_mod.verify_process(process, fetch=proc_fetch)
            report_path = verify_mod.write_report(rep)
            lv, dead, drift = len(rep.label_value), len(rep.dead_links), len(rep.drift_hits)
            print(f"  [{proc.id}] -> {report_path} (Label<->Wert: {lv}, tote Links: {dead}, Drift: {drift})")
            for f in rep.label_value:
                print(f"    ⚠ Reference {f.reference_id} «{f.label}»: {f.detail}")
            for link in rep.dead_links:
                print(f"    ❌ toter Link: {link.url} ({link.status})")
            for d in rep.drift_hits:
                print(f"    ❌ Drift: Reference {d.reference_id} «{d.label}» — {d.source_url}")
            if rep.data_problem:
                rc = 1
    finally:
        if client is not None:
            client.close()
    return rc


def _make_ssr_fetcher(cfg: SourcesConfig):
    """Online-Fetcher fuer fingerprint/diff: (fetch, client). fetch(url) ->
    (markdown, tri_state), gleicher SSR-Pfad wie der Crawl (httpx+Trafilatura),
    damit Hashes zwischen Fingerprint- und Diff-Zeit vergleichbar sind."""
    import httpx  # noqa: PLC0415

    from . import crawl  # noqa: PLC0415

    client = httpx.Client(headers={"User-Agent": cfg.crawler.user_agent}, timeout=30, follow_redirects=True)

    def fetch(url: str):
        md, _status, _raw, state = crawl._ssr_fetch(client, url)
        return md, state

    return fetch, client


def cmd_fingerprint(cfg: SourcesConfig, ids: list[str] | None) -> int:
    """Schreibt/aktualisiert die Aenderungs-Baseline reports/fingerprints/<id>.json
    (SHA-256 ueber den normalisierten Seitentext je Quell-URL). Nach einem Lauf
    ausfuehren und das Ergebnis committen — `tessera diff` vergleicht dagegen.

    Steht hinter dem robots-/ToU-Gate: eine gesperrte Leistung bekommt KEINE
    Baseline (die Textdateien sind Volltext der Quellseiten) — Exit 1, weil
    eine Baseline bewusst gesetzt wird und ein Abbruch sichtbar sein muss."""
    from datetime import date  # noqa: PLC0415

    from . import diff as diff_mod  # noqa: PLC0415
    from . import preflight  # noqa: PLC0415

    rc = 0
    today = date.today().isoformat()
    fetch, client = _make_ssr_fetcher(cfg)
    try:
        for proc in _procs(cfg, ids):
            reason = preflight.crawl_gate_reason(proc)
            if reason:
                print(f"  [{proc.id}] keine Baseline geschrieben (Gate): {reason}", file=sys.stderr)
                rc = 1
                continue
            entries = diff_mod.build_entries(proc, fetch, today)
            path = diff_mod.write_fingerprints(proc.id, entries, today)
            usable = [e for e in entries if "sha256" in e]
            print(f"  [{proc.id}] Fingerprint -> {path} ({len(usable)}/{len(entries)} URLs erfasst)")
            for e in entries:
                if "sha256" not in e:
                    print(f"    ⚠ nicht erfasst (Umgebungsbefund): {e['url']} ({e['state']})")
    finally:
        client.close()
    return rc


def cmd_diff(
    cfg: SourcesConfig,
    ids: list[str] | None,
    fail_on_change: bool = False,
    as_json: bool = False,
) -> int:
    """Vergleicht die Live-Quellseiten gegen die committete Fingerprint-Baseline
    und meldet inhaltliche Aenderungen (Re-Extraktion pruefen). Exit 1 bei totem
    Link immer; bei inhaltlicher Aenderung nur mit --fail-on-change. Block/
    Netzfehler/SPA und neu/entfernt sind Hinweise (nicht-fatal).

    Mit --json wird eine maschinenlesbare Zusammenfassung nach stdout geschrieben
    (menschliche Zeilen dann nach stderr) — der change-diff-Cron liest das und
    oeffnet/aktualisiert daraus ein GitHub-Issue.

    Steht hinter dem robots-/ToU-Gate: eine gesperrte Leistung wird nicht
    abgerufen, sondern als `{"id", "gated": grund, "checked": 0}` gemeldet
    (Hinweis, kein Fehler) — der Cron darf daraus NICHT «keine Aenderung»
    schliessen. `checked` zaehlt je Leistung die tatsaechlich verglichenen
    Seiten; ist die Summe 0, hat der Lauf nichts geprueft."""
    from . import diff as diff_mod  # noqa: PLC0415
    from . import preflight  # noqa: PLC0415

    def out(msg: str) -> None:
        print(msg, file=sys.stderr if as_json else sys.stdout)

    rc = 0
    results: list[dict] = []
    fetch, client = _make_ssr_fetcher(cfg)
    try:
        for proc in _procs(cfg, ids):
            reason = preflight.crawl_gate_reason(proc)
            if reason:
                results.append({"id": proc.id, "gated": reason, "checked": 0})
                out(f"  [{proc.id}] nicht geprueft (Gate): {reason}")
                continue
            rep = diff_mod.diff_process(proc, fetch)
            results.append(diff_mod.report_to_dict(rep))
            if rep.no_baseline:
                out(
                    f"  [{proc.id}] keine Baseline (reports/fingerprints/{proc.id}.json) "
                    "— uebersprungen. Erst `tessera fingerprint` ausfuehren + committen."
                )
                continue
            out(
                f"  [{proc.id}] geaendert: {len(rep.changed)}, tot: {len(rep.dead)}, "
                f"env: {len(rep.env)}, neu: {len(rep.new)}, entfernt: {len(rep.removed)}, "
                f"unveraendert: {len(rep.unchanged)}"
            )
            for u in rep.changed:
                out(f"    ✏ geaendert — Re-Extraktion pruefen: {u}")
                for line in rep.excerpts.get(u, "").splitlines():
                    out(f"      | {line}")
            for u in rep.dead:
                out(f"    ❌ toter Link: {u}")
            for u in rep.new:
                out(f"    + neu in sources, noch keine Baseline: {u}")
            for u in rep.removed:
                out(f"    - in Baseline, nicht mehr in sources: {u}")
            for e in rep.env:
                out(f"    · Umgebungsbefund (nicht-fatal): {e}")
            if rep.dead:
                rc = 1  # toter Link ist immer ein Datenproblem
            if fail_on_change and rep.changed:
                rc = 1
    finally:
        client.close()
    if any(not r.get("no_baseline") for r in results) and diff_mod.checked_total(results) == 0:
        # Ohne eine einzige verglichene Seite ist «keine Aenderung» keine
        # Aussage. Laut melden, damit der Lauf nicht als Entwarnung gelesen wird.
        out(
            "  ⚠️ KEINE einzige Seite geprueft (gesperrt oder nicht erreichbar) — "
            "dieser Lauf sagt nichts ueber Quellaenderungen aus."
        )
    if as_json:
        print(json.dumps(results, indent=2, ensure_ascii=False))
    return rc


def cmd_pr(cfg: SourcesConfig, ids: list[str] | None) -> int:
    from . import pr as pr_mod  # noqa: PLC0415
    from . import runguard  # noqa: PLC0415

    rc = 0
    procs = list(_procs_for_extraction(cfg, ids, "pr"))
    for index, proc in enumerate(procs):
        out_json = OUT / f"{proc.id}.json"
        flags_file = OUT / f"{proc.id}{FLAGS_SUFFIX}"
        if not out_json.exists():
            print(f"  [{proc.id}] out/{proc.id}.json fehlt.", file=sys.stderr)
            rc = 1
            continue
        if stale := _stale(proc.id):
            print(f"  [{proc.id}] {stale} KEIN PR.", file=sys.stderr)
            rc = 1
            continue
        if cmd_validate(cfg, [proc.id]) != 0:
            print(f"  [{proc.id}] Validierung fehlgeschlagen — KEIN PR.", file=sys.stderr)
            rc = 1
            continue
        process = json.loads(out_json.read_text(encoding="utf-8"))
        flags = json.loads(flags_file.read_text(encoding="utf-8")) if flags_file.exists() else []
        meta = json.loads((RAW / proc.id / "meta.json").read_text(encoding="utf-8"))
        # open_draft_pr schreibt das Bundle selbst — erst nach dem Abgleich mit
        # einer bestehenden Zieldatei, damit out/outbox/ nie die rohe Extraktion
        # als einreichbaren Stand fuer eine Leistung mit Handdatei enthaelt.
        try:
            pr_mod.open_draft_pr(proc, process, flags, meta)
        except Exception as exc:  # noqa: BLE001 — eine Leistung darf den Lauf nicht beenden
            status = runguard.auth_status(exc)
            if status is not None:
                # Gilt fuer jede Leistung (derselbe Token) — kein Weiterversuch.
                print(
                    f"  [{proc.id}] GitHub lehnt den Token ab (HTTP {status}): GITHUB_TOKEN ungueltig, "
                    "abgelaufen, widerrufen oder ohne Zugriff auf das Ziel-Repo. Den Token richtet der "
                    "Maintainer ein (Fine-grained, nur das Ziel-Repo, Contents und Pull requests: "
                    "Read and write). Nichts eingereicht.",
                    file=sys.stderr,
                )
                return _abort_run(procs[index + 1 :])
            print(f"  [{proc.id}] PR fehlgeschlagen — {runguard.describe(exc)}", file=sys.stderr)
            rc = 1
    return rc


def _fetch_canonical(proc_id: str) -> tuple[dict | None, str]:
    """Liest die handmodellierte Zieldatei aus TARGET_REPO (nur lesend, Default-
    Branch). GITHUB_TOKEN ist optional (oeffentliches Repo) und wird nie
    geloggt. (None, Grund), wenn es keine Handdatei gibt."""
    import os  # noqa: PLC0415

    import httpx  # noqa: PLC0415

    from .pr import DEFAULT_TARGET, TARGET_PATH  # noqa: PLC0415

    target = os.environ.get("TARGET_REPO", DEFAULT_TARGET)
    path = f"{TARGET_PATH}/{proc_id}.json"
    headers = {"Accept": "application/vnd.github.raw+json", "User-Agent": "tessera/0.1"}
    token = os.environ.get("GITHUB_TOKEN")
    if token:
        headers["Authorization"] = f"Bearer {token}"
    source = f"`{target}:{path}` (Default-Branch)"
    try:
        r = httpx.get(f"https://api.github.com/repos/{target}/contents/{path}", headers=headers, timeout=30)
    except httpx.HTTPError as exc:
        return None, f"{source} nicht abrufbar ({exc.__class__.__name__}) — Umgebungsbefund"
    if r.status_code == 404:
        return None, f"keine Handdatei {source}"
    if r.status_code != 200:
        # 401/403/429: Rechte, Policy oder Rate-Limit — Umgebung, kein Datenbefund.
        return None, f"{source}: HTTP {r.status_code} — Umgebungsbefund; lokal mit --against PFAD bewerten"
    try:
        return r.json(), source
    except ValueError:
        return None, f"{source}: kein gueltiges JSON"


PAIRS_HEADER = """\
# Schritt-Paarung fuer `tessera eval` (Extraktion <-> Handdatei).
#
# Jede Gruppe ordnet n Extraktionsschritte m Handschritten zu (1:1, n:1, 1:n).
# Eine Seite leer = Schritt bewusst ohne Entsprechung. `nicht_belegbar: true`
# (nur ohne Extraktionsschritte) markiert Handschritte, die die Quelle nicht
# woertlich nennt (Start-/Entscheidungs-/Endknoten); der Report zeigt dann
# zusaetzlich den Recall ohne sie. Jede Schritt-ID beider Dateien genau einmal;
# die Labels muessen den aktuellen Dateien entsprechen (sonst veraltet).
# Optional `akteure:` — extrahierte Rollennamen, die weder ID noch Label der
# Handdatei-actors[] treffen: `Name: id` (zuordnen), `Name: null` (bewusst ohne
# Entsprechung) oder `Name: ""` (noch offen).
# Nach dem Pruefen `status: bestaetigt` setzen.
"""


def _propose_pairs(proc_id: str, extracted: dict, canonical: dict) -> int:
    import yaml  # noqa: PLC0415

    from . import evaluate  # noqa: PLC0415

    path = evaluate.pairing_path(proc_id)
    if path.exists():
        # Nie ueberschreiben: die Datei ist Handarbeit.
        print(f"  [{proc_id}] {path} existiert schon — nicht ueberschrieben.", file=sys.stderr)
        return 1
    proposal = evaluate.propose_pairing(extracted, canonical)
    path.parent.mkdir(parents=True, exist_ok=True)
    body = yaml.safe_dump(proposal, allow_unicode=True, sort_keys=False, width=1000)
    path.write_text(PAIRS_HEADER + "\n" + body, encoding="utf-8")
    print(f"  [{proc_id}] Vorschlag -> {path} (pruefen, korrigieren, dann `tessera eval` erneut)")
    return 0


def cmd_eval(
    cfg: SourcesConfig, ids: list[str] | None, against: str | None = None, propose_pairs: bool = False
) -> int:
    """Misst out/<id>.json gegen die handmodellierte Zieldatei (Recall/Precision
    der Schritte, Kanten, References, Akteure, Gate-Ausfall, strenger Lint).
    Schreibt nur reports/eval/<id>.md (bzw. mit --propose-pairs die
    Paarungsdatei) — nie out/, nie einen PR."""
    from pathlib import Path  # noqa: PLC0415

    import yaml  # noqa: PLC0415

    from . import evaluate  # noqa: PLC0415

    procs = _procs(cfg, ids)
    if against and len(procs) != 1:
        print("--against braucht genau eine Leistung (--id).", file=sys.stderr)
        return 1
    rc = 0
    for proc in procs:
        out_json = OUT / f"{proc.id}.json"
        if not out_json.exists():
            print(f"  [{proc.id}] out/{proc.id}.json fehlt — zuerst `tessera extract`.", file=sys.stderr)
            rc = 1
            continue
        if stale := _stale(proc.id):
            print(f"  [{proc.id}] {stale}", file=sys.stderr)
            rc = 1
            continue
        if against:
            canonical, source = json.loads(Path(against).read_text(encoding="utf-8")), f"`{against}`"
        else:
            canonical, source = _fetch_canonical(proc.id)
            if canonical is None:
                print(f"  [{proc.id}] {source} — kein Massstab, uebersprungen.", file=sys.stderr)
                rc = 1
                continue
        flags_file = OUT / f"{proc.id}{FLAGS_SUFFIX}"
        flags = json.loads(flags_file.read_text(encoding="utf-8")) if flags_file.exists() else []
        extracted = json.loads(out_json.read_text(encoding="utf-8"))
        if propose_pairs:
            rc = _propose_pairs(proc.id, extracted, canonical) or rc
            continue
        pairs_file = evaluate.pairing_path(proc.id)
        pairing, pairing_source = None, ""
        if pairs_file.exists():
            try:
                # utf-8-sig: unter Windows gespeicherte Dateien tragen evtl. ein BOM.
                pairing = yaml.safe_load(pairs_file.read_text(encoding="utf-8-sig"))
            except yaml.YAMLError as exc:
                print(f"  [{proc.id}] {pairs_file}: kein gueltiges YAML ({exc}).", file=sys.stderr)
                rc = 1
                continue
            pairing_source = f"`reports/eval/{pairs_file.name}`"
        try:
            rep = evaluate.evaluate(
                extracted, canonical, flags, pairing=pairing, pairing_source=pairing_source
            )
        except evaluate.PairingError as exc:
            print(f"  [{proc.id}] Paarungsdatei {pairs_file} ungueltig — kein Report:", file=sys.stderr)
            for problem in exc.problems:
                print(f"    - {problem}", file=sys.stderr)
            rc = 1
            continue
        path = evaluate.write_report(rep, source)
        print(
            f"  [{proc.id}] -> {path} (Recall {evaluate.pct(rep.step_recall)}, "
            f"Precision {evaluate.pct(rep.step_precision)}, Gate-Ausfall {evaluate.pct(rep.gate_dropout)}, "
            f"Kanten umgekehrt {len(rep.edges_reversed)}; Paarung: "
            f"{'Datei, ' + rep.pairing_status if rep.pairing_source else 'Heuristik'})"
        )
    return rc


COMMANDS = {
    "preflight": cmd_preflight,
    "crawl": cmd_crawl,
    "extract": cmd_extract,
    "validate": cmd_validate,
    "pr": cmd_pr,
}


def main(argv: list[str] | None = None) -> int:
    from .runguard import safe_console  # noqa: PLC0415

    # Ein «⚠» in einer cp1252-Pipe (Windows) darf keinen Lauf abbrechen.
    safe_console()
    parser = argparse.ArgumentParser(prog="tessera", description=__doc__)
    parser.add_argument("command", choices=[*COMMANDS, "verify", "fingerprint", "diff", "eval", "run"])
    parser.add_argument(
        "--id", action="append", dest="ids", metavar="LEISTUNG", help="nur diese Leistung(en) verarbeiten"
    )
    parser.add_argument(
        "--online", action="store_true", help="nur fuer `verify`: Live-Erreichbarkeit + Beleg-Drift pruefen"
    )
    parser.add_argument(
        "--fail-on-change",
        action="store_true",
        help="nur fuer `diff`: Exit 1 auch bei inhaltlicher Seitenaenderung",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        dest="as_json",
        help="nur fuer `diff`: maschinenlesbare Zusammenfassung nach stdout",
    )
    parser.add_argument(
        "--against",
        metavar="PFAD",
        help="nur fuer `eval`: lokale Handdatei statt der Zieldatei aus TARGET_REPO",
    )
    parser.add_argument(
        "--propose-pairs",
        action="store_true",
        help="nur fuer `eval`: reports/eval/<id>.pairs.yaml als Vorschlag anlegen (ueberschreibt nie)",
    )
    args = parser.parse_args(argv)

    cfg = load_sources()
    if args.command == "run":
        for name in ("preflight", "crawl", "extract", "validate", "pr"):
            rc = COMMANDS[name](cfg, args.ids)
            if rc != 0:
                print(f"Abbruch in Schritt {name!r} (Exit {rc}).", file=sys.stderr)
                return rc
        return 0
    if args.command == "verify":
        return cmd_verify(cfg, args.ids, online=args.online)
    if args.command == "fingerprint":
        return cmd_fingerprint(cfg, args.ids)
    if args.command == "diff":
        return cmd_diff(cfg, args.ids, fail_on_change=args.fail_on_change, as_json=args.as_json)
    if args.command == "eval":
        return cmd_eval(cfg, args.ids, against=args.against, propose_pairs=args.propose_pairs)
    return COMMANDS[args.command](cfg, args.ids)


if __name__ == "__main__":
    raise SystemExit(main())
