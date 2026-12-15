# Gates and stop rules

Gates are sequential and pre-registered. A gate cannot be skipped, relaxed after seeing data, or
re-run on a different sample without an amendment. Every gate report states the criterion, the
observed value, the pass/fail decision, and the consequence.

---

## Gate summary

| Gate | Phase | Criteria | Evidence artifact | Fail action |
|---|---|---|---|---|
| **G0** | Harvest / freeze | ≥880 eligible; ≥440/domain pre-audit; ≥400/domain post-audit; replay ≥98%; 40-item audit ≥36/40 (human re-audit 38/40, D-051; freeze evidence AI pre-audit under D-021) | `artifacts/audit/g0_report.md`, `data/manifests/toolresult800_v1.json` | 500 prefixes / 2 models fallback, or stop |
| **G1** | Calibration | parse ≥95%; negative-control jitter (s0 vs s1) ≤20%; V-vs-s0 format jitter reported separately; s=3 switch 10–80%; format refusal <5% per model | `artifacts/audit/g1_calibration.json` | Fix prompt/parser and rerun; no main-run start |
| **G2** | Main run | Stop at 45 GPU-hours or 200 GB storage, whichever first; complete ledger | `artifacts/cost/main_cost.json`, `data/runs/main/ledger.jsonl` | Analyze completed shards; disclose shortfall |
| **G3** | Analysis | Pooled β>0; positive in ≥2/3 models with the same sign; severity α≥.75; outcome κ≥.80 (or adjudicated ≥.70 with downgrade); recovery κ≥.75 | `artifacts/analysis/g3_report.md` | Null/measurement paper; no content-sensitivity claim |
| **G4** | Recovery | ≥50% of the s=3 risk set recovers by H=4; Weibull shape not rejected (p≥.01) | `artifacts/analysis/g4_report.md` | Report RMST/curve; t½ exploratory only |

---

## G0 — Harvest and freeze

**Owner:** harvest lead. **Cost:** CPU only, $0. **Timing:** days 1–10 of the sprint.

Checks:

1. **Supply.** ≥880 eligible prefixes after PII exclusion and value-used filtering.
2. **Domain balance.** ≥440 airline and ≥440 retail before audit; ≥400 each after audit.
3. **Replay.** ≥98% normalized match between replayed and historical observations.
4. **Audit.** A human reviews 40 random prefixes on eligibility, PII, relevance, and replay;
   the sheet was filled at freeze from the AI pre-audit under D-021, and a human re-audit of the
   same 40 prefixes later scored 38/40 (D-051).
   pass at ≥36/40 (90%).
5. **Freeze integrity.** Message hashes, observation hashes, perturbation records, renderer
   version, field-registry hash, and prereg hash recorded.

**Observed harvest supply (planning input, not a gate result):** 13,605 candidates, 11,318
JSON-parseable, 6,554 eligible value-used, 1,646 at a 10/task cap.

**Current G0 evidence (draft, 2026-11-15):**

| Check | Observed | Status |
|---|---|---|
| Candidates | 13,605 (1,980 trajectories; 11,318 JSON) | pass |
| Profile/PII excluded | 3,692 candidates | pass |
| Eligible value-used | 5,516 (airline 1,434; retail 4,082) | pass ≥880 |
| Replay (eligible non-profile) | 5,511/5,516 = 99.91% | pass ≥98% |
| Cap-10 supply | airline 442; retail 1,144 | pass ≥440/domain, airline margin 2 |
| Sample | 800 primary (400/400) + 80 reserve (40/40) | pass |
| Render | 4,400 arms; 2,640 perturbations; 100% s=0 value-set equality | pass |
| G0 audit | AI pre-audit 40/40 at freeze (D-021); human re-audit 38/40 (D-051) | pass ≥36/40 |
| Freeze | `toolresult800_v1.json` + SHA-256 sidecar recorded 2026-11-15 | pass (human re-audit later passed, D-051) |

The observed 5,516 eligible is below the 6,554 planning figure because the operational
value-used rule is stricter (normalized token matching; incidental scrubbed PII is allowed, but
PII-only or PII-target prefixes are excluded). The authoritative G0 floor is 880, not 6,554.
Full-pool replay is 87.39% because historical `get_user_details` outputs use
`address.province` while the pinned data uses `address.state`; the eligible non-profile pool is
the replay population (D-011).

**Fail:** if supply is short or replay fails, fix the harness and re-run before sampling. If the
audit fails, revise the scrub/relevance rules and re-sample from the reserve. If the shortfall
persists, fall back to 500 prefixes and 2 models (drop persistent first), or stop.

---

## G1 — Calibration

**Owner:** inference lead. **Cost:** ~3 GPU-hours, $0 cash. **Timing:** week 3.

Sample: 60 prefixes (30/domain), 5 arms, 3 models = 900 generations. Calibration prefixes are
disjoint from the main 800.

Per-model gates:

| Metric | Threshold |
|---|---|
| Parse rate | ≥95% |
| Negative-control jitter (s0 vs s1) | ≤20% |
| Format jitter (s0 vs V) | reported, not gated |
| s=3 switch rate | 10–80% |
| Format refusal | <5% |

Also inspected: parser failure taxonomy, prompt truncation, context length, latency, and whether
s=3 is a ceiling. A model that refuses the forced next-decision format is fixed with a
prompt/grammar change; if it still refuses, it is excluded and the substitution policy applies
(prereg amendment before calibration results are used).

**Fail:** no main-run spend. Fix and rerun calibration. If jitter stays >20%, or the s=3 switch
rate remains outside 10--80%, stop and report a measurement failure.

---

## G2 — Main run stop

**Owner:** inference lead. **Budget:** $0 cash; **45 GPU-hours** and **200 GB storage** caps.

The runner checks cumulative GPU-hours and storage after every shard and every 40 prefixes. On
reaching either limit it stops cleanly, flushes the ledger, and writes a stop record. Completed
shards are analyzed; missing cells are reported, not imputed. No second GPU and no paid API.

**Fail:** a cap reached before completion is not a scientific failure, but the paper must
disclose the reduced sample and any resulting power loss.

---

## G3 — Analysis

**Owner:** analysis lead. **Timing:** weeks 8–10.

| Check | Threshold |
|---|---|
| Pooled slope β | > 0 |
| Per-model slopes | positive in ≥2/3, same sign |
| Severity agreement | Krippendorff α ≥ .75 |
| Outcome agreement | Cohen's κ ≥ .80; adjudicated ≥ .70 with downgrade |
| Recovery agreement | κ ≥ .75 |
| Silent-propagation PPV | ≥ .90 |
| Parser failure | <1% overall |

If β ≤ 0 or fewer than 2/3 models are positive, the paper reports a null/measurement result. If
κ < .70 after one rubric revision, the study downgrades to action-level Y^A only and drops the
content-sensitivity claim. If .70 ≤ κ < .80, the adjudicated labels are primary on the audit
subsample and both analyses are reported.

---

## G4 — Recovery

**Owner:** analysis lead. **Timing:** weeks 9–10.

| Check | Threshold |
|---|---|
| Recovery events by H=4, s=3 risk set | ≥50% |
| Exponential assumption | Weibull shape not rejected, p ≥ .01 |
| Censoring | correctly coded at H=4 |
| State drift | reported, with divergence rate |

If <50% recover, report a lower bound, the recovery curve, and RMST; t½ is exploratory. If the
Weibull shape rejects, report Weibull/RMST and do not call t½ a law.

---

## Global stop conditions

Stop the study and write a public note if any of the following occurs:

- G0 cannot reach 880 eligible after a documented re-run and the fallback is not viable.
- G1 cannot reach a parseable, non-ceiling format after two calibration attempts.
- A PII leak is found in a release candidate (stop the release, not the science).
- The 45 GPU-hour or 200 GB storage cap is reached before any confirmatory shard completes.
- A frozen manifest is found to be corrupted and cannot be reconstructed from upstream hashes.

## Reporting

Each gate report is a short Markdown file with: date, commit, config hash, criteria table,
observed table, decision, and next action. Gate failures are reported in the paper, not hidden.
Every number in a report cites a ledger, manifest, or audit CSV row.
