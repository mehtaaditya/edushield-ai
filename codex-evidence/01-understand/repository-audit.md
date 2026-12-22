# EduShield AI — Understand: initial repository audit

Date: 2026-12-22 (India)
Upstream: https://github.com/mehtaaditya/moodle-docker-ec2
Base commit: f68fa9eb3ea3642753bfc966277a3850eb2963cd
Base tree: 404df76aee29d5d8036b2f937c1146e21b37e9ce

## Scope and provenance

A read-only GitHub inventory returned 63 tracked blobs. A direct clone failed
certificate validation, so the connected GitHub API supplied each file at the
pinned commit. All 63 local Git blob hashes and the full reconstructed tree
hash matched. A local snapshot commit is for diffing only and does not replace
upstream history. No remote GitHub, production Moodle, AWS, Qdrant or Ollama
state was modified.

This session used the ChatGPT coding workspace with GitHub and local shell.
It is not a captured Codex CLI session. The exact competition-recognized model,
reasoning-effort setting, token usage and Codex session ID are unavailable;
do not claim those in a submission. Earlier work remains part of the baseline.

## Verified current implementation

- Moodle authenticates users and verifies active enrollment, CSRF session key
  and the course capability in `local/courserag/ask.php:18-42`.
- Source allowlisting checks enabled courses, enrolled users, activity visibility,
  module-level view capabilities, exclusions and current content hashes in
  `local/courserag/classes/local/source_access.php:8-76`.
- The PHP endpoint rechecks allowed sources before returning an answer
  (`ask.php:59-71`), and constructs citation URLs from server-side Moodle source
  records rather than raw model URLs (`ask.php:79-126`).
- The private FastAPI service requires a shared bearer token
  (`rag_service/main.py:130-139`) and constructs a Qdrant filter for course, cmid,
  source hash and role (`main.py:521-538`).
- Retrieval is single-vector search with TOP_K 5 and MIN_SCORE 0.20
  (`main.py:59-60,572-607`), followed by Ollama generation with source references.
  No independent reranker or hybrid sparse search is implemented in this path.
- Ingestion accepts supported staff-published material and includes file hash
  verification, transcription duration limits and source-scoped refresh.
- Docker Compose separates the public-facing Moodle service from private DB and
  vector/backend services. Actual deployed network exposure was not tested.

## Prioritized gaps (line references refer to the base commit)

| ID | Priority | Evidence and impact | Proposed improvement |
|---|---|---|---|
| U01 | High | `rag_service/main.py:604-633` accepts Qdrant payloads solely on score and dictionary shape; it does not independently revalidate the course/activity/hash/role before passing text to the model. The synthetic probe reproduced this with four unauthorized fixture results. Normal Qdrant filtering is still present; this is a missing defense-in-depth check, not evidence that a student can currently bypass the actual Moodle boundary. | Fail closed on out-of-scope upstream results; test each scope dimension and mixed results. |
| U02 | High | `docker-compose.yml:137-159` cron lacks `RAG_API_TOKEN`, although `rag_client.php:95-100` requires it. Unless runtime configuration outside this repository supplies it, scheduled indexing fails at the API client. | Pass the same required token and fixed service URL to cron; validate Compose and run isolated scheduled-index integration. |
| U03 | High | `main.py:241-247,566-570,635-666` returns a model-generated conversational reply without grounding and trusts generated answer text/citation references. Prompt directives alone cannot demonstrate resistance to adversarial input. | Define a bounded social reply policy, validate citation references/abstentions and measure adversarial behavior with actual models. |
| U04 | High | `README.md:82-95` and `tools/README.md` invoke an absent `docker-compose.local.yml`; the base Compose also requires an external `ec2_default` network. | Restore a reviewed portable local setup; test fresh installation independent of EC2. |
| U05 | Medium | `main.py:79` limits permissions to 100 sources, whereas `source_access.php:34-76` enumerates all allowed source records. A course with greater than 100 allowed sources can receive a 422 from the API. | Define supported course size, test boundary cases, and implement safe scalable filtering. |
| U06 | Medium | `main.py:477-482` manual ingest reconciles per whole course, whereas automated ingestion reconciles per activity (`main.py:516-518`). Partial legacy imports may delete unrelated indexed points. | Scope reconciliation to explicit complete snapshots or the specified activity. Test mixed paths. |
| U07 | Medium | `main.py:635` hard-codes AI Foundations despite multiple configurable courses; `main.py:657` fixes context size while individual chunks can be large. | Make prompt course-neutral and budget context deterministically; measure quality across courses. |
| U08 | High for challenge | Two Python test files are tracked; no tracked Moodle PHPUnit suite, end-to-end harness, evaluation benchmark or GitHub Actions workflow exists in this tree. No real retrieval accuracy, latency, or injection-resistance data is established. | Build a synthetic multi-course benchmark and regression CI; run Moodle and model integration tests on an isolated stack. |

## Baseline tests

- Python 3.12.16, repository's pinned top-level RAG dependencies in a fresh virtual environment.
- Command from `rag_service/`: `python -m unittest discover -s tests -v`.
- Initial execution hit a workspace-specific HTTPX SOCKS proxy dependency issue
  (4 errors). Repeated the mocked unit suite with inherited proxy environment
  variables unset for the local test process only; no external endpoints were used.
- **20 tests passed**. See baseline-tests.txt. External services are mocked.
- The simulated scope probe uses synthetic inputs and mocked vector/model services
  to inspect whether candidate text reaches the generator. The permitted
  control passed normally; all four out-of-scope cases reached the generator and
  returned one citation. See simulated-scope-baseline.jsonl. This establishes
  missing local validation, not a proven live data leak.
- PHP runtime, Docker and a disposable Moodle/Qdrant/Ollama stack were unavailable.
  No PHP lint, Compose execution, live inference, load test or real user
  permission test has been performed in this session.

## Next gated step

1. Approve the branding-only preview and this evidence/AGENTS.md.
2. Harden the Qdrant response authorization check independently, prove the four
   mock regressions are blocked while permitted retrieval still works.
3. Fix and validate scheduled indexing and portable local Compose.
4. Design an actual benchmark with source-grounding, permission and adversarial
   cases, then compare baseline vs improved retrieval and latency.

Challenge eligibility for a pre-existing prototype is not established; confirm
organizer requirements before treating this baseline as a valid competition
submission.

## Branding preview verification

The preview changes the user-facing plugin, README and API metadata names to
EduShield AI while preserving the Moodle component, installed schema, theme,
storage keys, network aliases and domain. A new API metadata test passes with
all 20 existing tests (21/21). It does not validate the rendered Moodle UI.
To reproduce the synthetic scope probe against a local checkout, from the
`rag_service/` directory run
`PYTHONPATH=. python ../codex-evidence/01-understand/simulated-scope-probe.py`
with the test dependencies installed. It currently records the missing
post-retrieval authorization check and is not an automated passing security gate.
