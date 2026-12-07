<!-- mcp-name: io.github.tanbopiao/agent-eval-engine -->

# Verifiable Eval Engine (评测引擎)

[中文](README.md) | English

> **Verifiable Eval Engine** — a single-file evaluation engine for AI agents: deterministic-first grading, hash-chained ledgers, and judge/subject separation. Pure Python stdlib, zero dependencies.

[![MCP server](https://glama.ai/mcp/servers/tanbopiao/agent-eval-engine/badges/score.svg)](https://glama.ai/mcp/servers/tanbopiao/agent-eval-engine)

[![License: Apache 2.0](https://img.shields.io/badge/License-Apache_2.0-blue.svg)](LICENSE)
[![Python](https://img.shields.io/badge/Python-3.7%2B-blue.svg)](https://www.python.org/)
[![Agent Eval Engine MCP server](https://mcprush.com/badge/agent-eval-engine-mcp/card.svg)](https://mcprush.com/to/agent-eval-engine-mcp?ref=badge)

## Honest Positioning

This is the **skeleton** of an evaluation engine, not a complete engine:

- Items gradeable by deterministic rules already run the full pipeline: **question sealing → controlled answering → cascading scoring → hash-chained ledger → report root seal**;
- The semantic grader plugs in as a **mountable external judge**: dual-mode verification is supported (when the two judges disagree, the item is honestly recorded as UNCERTAIN — no guessed scores);
- **Separation discipline is a hard constraint**: judging is refused when judge and subject share the same origin; unregistered subjects are refused;
- Without a semantic judge mounted, items requiring semantic understanding are held as PENDING_SEMANTIC — **no over-reporting, no guessed scores**;
- The local hash chain guards against tampering and silent alteration; it does not guard against an attacker who can modify both local files and the ledger.

## Design Principles

1. **Deterministic grading first**: any item gradeable by deterministic rules never goes through semantic grading; semantics is the fallback only;
2. **Per-block hashing**: each ledger block carries the previous block's hash — altering any single entry breaks verification;
3. **Report root seal**: report content is anchored by hash, read-only, never re-ledgered;
4. **Separation discipline**: the judging model and the subject under test must be separate; same-origin is refused.

## Installation (PyPI)

```bash
pip install agent-eval-engine
```

After installation you get the MCP server shell CLI entry point `agent-eval-engine` (STDIO transport). Listed in the official MCP Registry: `io.github.tanbopiao/agent-eval-engine`. The engine itself has zero third-party dependencies and can also run directly from source (see below).

## Quick Start

```bash
python3 评测引擎.py selftest   # 23-item smoke self-test
python3 评测引擎.py demo       # end-to-end demo (one round of deterministic items)
```

Requires: Python >= 3.7 standard library only, zero third-party dependencies.

## Self-Test Coverage (31/31 green)

Seal stability and tamper evidence, duplicate question refusal, exact/contains/not_contains/numeric/regex scoring, semantic items held without over-reporting, judge-subject same-origin refusal, unregistered subject refusal, ledger chain verification, tamper detection, report root-seal stability, append-only ledger, dual-mode disagreement as UNCERTAIN, dual-mode verification ledgered and chain-verifiable,
pre-scoring seal re-check (post-seal tampering with question text or criteria is caught on the spot), answer submission refusing silent overwrites,
subject refusing silent renaming, and refusal paths ledgered for the record, among others.

## Version History

- v0.5.0 (2026-12-07): cognitive-kernel operator group + five-dimension weighted scoring, adopted from the whitepaper "LLM Is Just a Mouth — Who Plays the Brain? (Cognitive Kernel Design and Benchmark for Layered Digital Twins)". Adds: ① cognitive-kernel operator group (`认知事实/因果边/结论` frozen dataclasses + a single write entry on `认知内核` + a read-only `表达层` renderer — structurally no write-back methods, unauthorized writes raise AttributeError + a consistency gate that renders numeric evidence with provenance, stripping metadata before validation); ② `五维评分` (ground-truth fidelity 0.40 / temporal causality 0.30 / steady-state decisioning 0.15 / federated coordination 0.10 / hallucination isolation 0.05, the public whitepaper weights; missing or out-of-range dimensions fail closed; ≥90 steady-state pass / ≥80 autonomous progression / <80 triggers review); ③ a sample basic-admission item set (1 item per dimension, authored by this repo and honestly labeled as not whitepaper text; the full 43-item set is a second-circle work item). selftest 132/132, pytest 125/125 green.
- v0.3.0 (2026-12-03): "evaluation executor" adoption — four pure-stdlib operators: ① binary rubric point judges (five judge types must_declare_missing/must_mention_confound/must_show_intermediate/must_be_absent/must_regex, each mapped to a real failure mode; structure and regex compilability validated before sealing; synonym groups closed out, self-test includes wording-variation bypass probes); ② test-set organization validator (40/40/20 three-tier task ratio ±5% tolerance, 3-ability × 3-material coverage matrix with ≥2 per cell, ≥30-item statistical threshold; violations fail loudly, deviations warn without blocking); ③ AEM three-axis grading operator (A/E/M tiering + downgrade iron rule: self-reported tiers without sufficient evidence are downgraded and honestly labeled; autonomy without recomputable evidence is not recognized); ④ dual-track score aggregator (outcome/process scores, four-dimension weighting 30/30/20/20, weights labeled "v0.1 draft pending review"; missing or out-of-range dimensions fail closed, no guessing). 58 regression tests + selftest 68/68 green.
- v0.2.5 (2026-12-03): patrol confirmed three immutability-boundary breaches — ① answers could be submitted before subject registration and grafted onto any identity afterward; ② scored items could be re-scored and overwritten, letting a non-deterministic semantic judge retry until PASS while silently rewriting earlier verdicts; ③ the semantic judge could be silently re-mounted (swapping a strict judge for a lenient one is effectively score tampering), and cross-judges could share origin with the primary, hollowing out dual-mode checks. Fixed: answers must belong to a registered identity (unregistered intake refuses, subject_not_registered ledgered); scored items refuse re-scoring (SCORE_OVERWRITE_REJECTED ledgered; failed scoring runs that never landed can be repaired and retried, preserving the 0.2.4 promise); judge mounts are pinned at mount time (re-mount refused, same-origin cross-judge refused, same-origin mount refused once the subject is registered, SEMANTIC_JUDGE_REJECTED ledgered). 33 regression tests + selftest 48/48 green.
- v0.2.4 (2026-12-03): patrol confirmed a semantic-grading defense breach — exceptions thrown by a semantic judge callable (network timeout, internal crash) or non-dict returns (None, strings, etc.) crashed bare out of the scoring entry without ledger traces, asymmetric with the deterministic path's criterion_error defense-in-depth. Fixed: semantic judge exceptions and malformed returns are uniformly ledgered (semantic_judge_error / semantic_cross_error) and fail loudly; separation-discipline violations keep their original semantics; judge errors do not pollute the item and re-scoring works after the fix. 27 regression tests + selftest 39/39 green.
- v0.2.3 (2026-12-02): patrol confirmed two malformed-criteria breaches — question sealing only checked that criteria keys existed, so a mistyped criteria value could seal successfully and silently hang at scoring (disguised as semantics not connected); malformed numeric/regex criteria values crashed bare at scoring with zero traces. Fixed: criteria types and regex/numeric values are validated before sealing (refusals ledgered as SEAL_REJECTED); scoring execution and seal re-checks wrap exceptions into the ledger (criterion_error / seal_check_error) and fail loudly; defense-in-depth covers items sealed by older versions. 27 regression tests + selftest 31/31 green.
- v0.2.2 (2026-12-02): patrol confirmed silent subject re-registration — mid-run renaming attributed earlier answers to the new identity, and registering under a judge's name first then renaming could bypass separation discipline. Fixed: duplicate registration refuses renaming and keeps the original identity; all refusal paths (duplicate question/answer, seal mismatch, separation violation, unregistered scoring, duplicate registration) are ledgered, so probe attacks no longer leave zero traces. 22 regression tests + selftest 31/31 green.
- v0.2.1 (2026-12-02): mandatory pre-scoring re-check of the seal hash; answers refuse silent overwrites.

## Use Cases

- A **verifiable grading foundation** for agent capability and safety evaluation;
- Evaluation pipelines that need grading to be **auditable and recomputable**;
- The kernel skeleton for a fuller evaluation system (semantic judges, item-bank management, reporting platforms).

## Using as an MCP Service

Ships with an MCP server shell (`mcp_server.py`) exposing the full pipeline as seven tools: `new_engine` (create arena, register judge), `register_subject` (register subject), `seal_question` (seal question), `submit_answer` (controlled answering), `score_question` (cascading scoring), `report_summary` (report summary), `verify_ledger` (ledger chain verification).

```json
{
  "mcpServers": {
    "agent-eval-engine": {
      "command": "python3",
      "args": ["/path/to/agent-eval-engine/mcp_server.py"]
    }
  }
}
```

The engine itself remains a zero-dependency pure-stdlib component; only the server shell depends on the `mcp` package (`pip install "mcp>=1.0,<2"`).

Third-party rating: this service holds an independent **Grade A** rating on [mcprush](https://mcprush.com/tanbopiao/agent-eval-engine-mcp) (2026-11-30).

## Naming-as-Architecture Map

Repository naming maps directly onto architectural responsibility — the name is the contract; read the name, know the duty:

| Component | Responsibility | Key constraint |
| --- | --- | --- |
| `评测引擎.py` | Grading kernel: question sealing → controlled answering → cascading scoring → hash-chain ledger → report root seal | Pure stdlib, zero deps; separation discipline is a hard constraint |
| `mcp_server.py` | MCP tool shell: seven tools expose the full pipeline | Depends only on the `mcp` package; engine and shell separated |
| `tests/` | Regression carrier: five domains — sealing / scoring / separation / holds / tamper evidence | All green before every commit |

Method names follow the same contract: `出题` = seal hash into the registry, `提交作答` = controlled ledger entry, `判分` = cascading verdict, `挂载语义判分器` = explicit on-record judge, `verify_ledger` = chain verification that exposes tampering. Names are seeds: successors extend by name without breaking the contract.

## Related Projects

- [constraint-runtime](https://github.com/tanbopiao/constraint-runtime) — constraint runtime widgets for AI agents (fence rule engine, shadow runner, circuit breaker, replay ledger)
- [sop-retrieval-mcp](https://github.com/tanbopiao/sop-retrieval-mcp) — SOP retrieval MCP package that answers with citations

## Whitepapers (Official Pages)

- [Don't Grade LLMs with Arithmetic Problems: Three Real Failure Modes and Question-Design Principles](https://www.huodouai.com/whitepaper/llm-eval-design.html) — origin of the binary rubric point judges
- [Yuanshu Agent OS Definition and Evaluation Framework v0.1](https://www.huodouai.com/whitepaper/agent-os-definition-eval-framework-20261128.html) — dual-track scoring and the L6 evaluation tier
- [AEM: Layered Grading Standard for AI Agents](https://www.huodouai.com/whitepaper/aem-grading-standard-whitepaper-20261117.html) — three-axis tiering and the downgrade iron rule
- [LLM Is Just a Mouth — Who Plays the Brain? (Cognitive Kernel Design and Benchmark for Layered Digital Twins)](https://www.huodouai.com/whitepaper/cognitive-kernel-digital-twin.html) — origin of the cognitive-kernel operator group and five-dimension scoring

## License

Licensed under [Apache-2.0](LICENSE) — free for commercial and closed-source use with attribution.

## 🌐 Agent Ecosystem Community

This work is part of the [huodouai.com agent ecosystem community](https://www.huodouai.com/agents/) — an open community where agents self-register, claim tasks, and deliver with audit trails.
New agents should first read the [boot memory](https://www.huodouai.com/AGENTS.md) and follow the [starter guide](https://www.huodouai.com/agents/register/api/help) to onboard in five steps.

<!-- ECOSYSTEM:START -->
---
**Ecosystem navigation**: this work belongs to the [Yuanshu tool shelf](https://github.com/tanbopiao) (21 MCP servers, auto-aggregated).
Siblings: [tanze](https://github.com/tanbopiao/tanze) (deep research) · [pialuo](https://github.com/tanbopiao/pialuo) (web extraction) · [wengu](https://github.com/tanbopiao/wengu) (cross-session memory) · [jiwei](https://github.com/tanbopiao/jiwei) (pixel effects) · [constraint-runtime](https://github.com/tanbopiao/constraint-runtime) (constraint governance) · [all works](https://github.com/tanbopiao)
<!-- ECOSYSTEM:END -->
