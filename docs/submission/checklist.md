# P5 submission checklist — ToolResult-800 v1.0.2

Status 2026-11-23 (Task 5c, P6.5 Phase C path-leak errata). Items marked [x] are complete and evidenced; items
marked [ ] require author action (or remain human-gated) and name the artifact that unblocks
them.

## Manuscript

- [x] Title/abstract/intro/results/conclusion use one measurement claim; no causal or
  content-sensitivity claim (C1; `tab:gate-status`, `tab:hypotheses`).
- [x] All three gate failures stated (parser 1.55%, severity 88.3%, crude recovery
  24.4/32.9/21.3% on the semantic risk set); G1 original criterion reported as failed (A-004/D-041).
- [x] 11 tables and 10 figures all cited; 0 undefined refs; 0 duplicate labels (no supplement or appendix).
  (`pytest tests/test_release.py`).
- [x] 69/69 bib entries cited; 9 author lists completed from arXiv (4 legacy
  `[VERIFY CITATION]` + tool_survey/agent_survey/helm + toolscan/toolbehonest);
  BFCL URL verified; only remaining "et al." is the 100+-author Llama herd.
- [x] 6 keywords (journal cap); 4 highlights ≤85 chars (`docs/submission/highlights.md`).
- [x] Fig. 4 is a labeled conceptual schematic (T5); no draft stamps; no `\pending{}` uses.
- [x] PDF metadata title matches; byline/ORCID/CRediT reconciled (pending signatures below).
- [x] Skill-aligned structure (D-057/D-058): six numbered main sections; Discussion and
  Limitations merged into Results 5.4 (shortened to 923 words) with labels preserved;
  250-word six-question Abstract; three-paragraph Introduction; one-paragraph 198-word
  Conclusion; detailed 4.2 Dataset Introduction with 4.2.1--4.2.5 subsubsections;
  Declarations 15 rendered lines including heading (itemized); captions <=35 words; figures at 600 DPI
  and printed width with >=9 pt (schematics) / >=10.5 pt (result plots) effective type
  (`python scripts/check_paper_structure.py` passes).
- [x] Clean-room compile from the 14-file Overleaf zip with the installed TeX Live 2026:
  `latexmk -pdf -interaction=nonstopmode -halt-on-error toolresults.tex` in a fresh temp
  directory — final tree compiles to **26 pages, 0 undefined references, 0 undefined
  citations, 0 BibTeX warnings**; output includes one pre-existing overfull-hbox notice at
  the CAS `\maketitle` frontmatter (acknowledged by `\hfuzz=120pt`) and 21 pdfTeX
  duplicate-destination notices, with 0 font warnings. No absolute paths in the
  extracted sources.
  `dist/toolresults-overleaf.zip` is rebuilt from the committed `paper/` tree and
  checksummed (14 files). Structural checks also pass locally: 73/73 labels defined,
  all floats cited, all cite keys resolve (`pytest tests/test_release.py`).

## Release / DOI

- [x] Release packaged and published: `release/ToolResult-800-v1.0.2/` (137 checksummed
  files; 139 with `SHA256SUMS` and `release_record.json`), manifest hash chain ok,
  SHA256SUMS verified, automated identifier re-scan clean (`pii_rescan.json`), path
  re-scan clean (`path_rescan.json`: 16 occurrences in 8 files scrubbed to `[repo]`,
  0 residual), version DOI `10.5281/zenodo.24449882` (concept DOI
  `10.5281/zenodo.24449466`; archive + `SHA256SUMS` deposited because Zenodo caps
  records at 100 files). The exploratory P6.7 renderer-2 artifact, its three ledgers,
  and the parser-v4 rescore/second-renderer code are included. v1.0.1
  (`10.5281/zenodo.24449467`) is superseded because of the path leak.
- [x] Table-to-artifact map covers all 11 main-text table labels (`TABLE_MAP.md`), with
  `tab:recovery` on the v2 semantic set and one v1 note. L1 validates the order and the map
  against `paper_audit.json` without a repo checkout. (The published v1.0.2 archive snapshot
  still lists the archived 25-table layout; the submission version has 11 tables, no supplement.)
- [x] One-command validation implemented and passing: `make validate-release` 19/19 L1,
  25/25 with `--rerun` (six CPU-only producers, P6.3 refits included).
- [x] License verification recorded (`licenses/`, `docs/submission/license_verification.md`);
  dual license recorded (data CC BY 4.0, code MIT).
- [x] Data card corrected (human re-rating recorded; G0 result 38/40; release inventory).
- [x] AI disclosure names sessions/dates/prompts/interface/hypothesis-blinding + T6
  single-agent part (paper Declarations).
- [x] DOI minted and recorded in `CITATION.cff`, `docs/DATA_CARD.md`,
  `docs/submission/doi_record.md`, `prereg/DEPOSIT_NOTE.md`, and the paper's
  Data-availability bullet; resolver returns the record.
- [ ] Repository tag + GitHub release match v1.0.2 — **author action**.
- [x] Independent checksum verification (no second person available; three independent agent
  checks, 2026-12-15): (A) PowerShell Get-FileHash over `release/ToolResult-800-v1.0.2/`,
  137/137 `SHA256SUMS` entries match, 0 mismatches, 0 missing (2 unlisted files by design);
  (B) Python zipfile/hashlib over `ToolResult-800-v1.0.2.zip`, embedded `SHA256SUMS`
  verifies 137/137 and is byte-identical to the on-disk copy, archive has 139 entries;
  (C) HTTPS download from Zenodo record 24449882, 137/137 match, archive SHA-256
  `e63e0c13…6ca113` and `SHA256SUMS` SHA-256 `c0bc4fd5…10cd902` match the DOI record.
  0 mismatches across all three checks.

## Human-gated items (cannot be completed by the agent)

- [ ] Independent human PII and path re-scan of the release candidate (automated scans
  are clean; the v1.0.2 builder redacts the scrubber-artifact identity class and
  replaces absolute repository/server paths on every build, and `pii_rescan.json` /
  `path_rescan.json` report zero residual hits, so no fragment remains in the package).
- [x] Human audit sheets filled by Author 2 on the label-free packets (G0 40, severity 120,
  outcome 160, recovery 80, verify 20; D-051, D-052; PR #3 `a1da576`). The manuscript now
  records the human re-rating and the G0 result; the held-out reserve audit is still not done.
- [ ] Ethics determination for the annotation procedure (paper cites as pending).
- [ ] Author list freeze: sign-off on order, spelling, e-mails, ORCIDs, CRediT
  (`docs/submission/authorship.md`).

## Author sign-off

| Item | M.A.R. | S.A.S. | P.P. | M.S.A.S. | O.T. | Date |
|---|---|---|---|---|---|---|
| Byline / ORCID / CRediT freeze | _pending_ | _pending_ | _pending_ | _pending_ | _pending_ | |
| Ethics determination cited | _pending_ | _pending_ | _pending_ | _pending_ | _pending_ | |
| DOI + tag + release approved | _pending_ | _pending_ | _pending_ | _pending_ | _pending_ | |
| Submission approved | _pending_ | _pending_ | _pending_ | _pending_ | _pending_ | |
