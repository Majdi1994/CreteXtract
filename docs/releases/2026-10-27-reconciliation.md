# Release reconciliation and evidence, 2026-10-27

## Decision

This branch is a historical source reconciliation and a reviewable repair set.
It is not the next deployment candidate. Public production health reports
`v0.1.9`; the deployed source commit and any uncommitted production changes
remain unknown. Keep this pull request in draft and keep merge, tagging, and
deployment blocked until the current source is recovered.

The application version remains `0.1.0` to identify the historical source under
review. No new release artifact or tag is created by this reconciliation.
Port the reviewed repairs onto the recovered production source and choose a
version above the deployed version before preparing a new release.

## Source identity

| Reference | Commit | Interpretation |
| --- | --- | --- |
| Main and original recorded backup | `a89adb0e8137b1768d1af5b3a73625c0cb52627d` | Historical base; not a verified current rollback target |
| Original PR #1 head | `f7e3d2673e89e4a0ddbb8b505c78b2959c1a1964` | Three commits beyond main |
| Existing annotated tag v0.1.0 | `7335e006c50b060c1370f5e1109c47ab6d451044` | Adds production frontend hotfixes and dependency/build manifests |
| Release branch and later documented baseline | `54f0980c360af691c74095d0a954a1eaca9488bc` | Later row-integrity change; actual live identity unverified |
| Later evidence-manifest branch | `cfaefedee058995d3ee729355fe549dbc1e22da2` | Separate later implementation; not imported into this repair set |

The original PR head is preserved as
`backup/pr1-before-reconciliation-2026-10-27`.
The existing `v0.1.0` tag must remain at its current target.

## Checks completed locally

The verification checkout was reconstructed from `7335e00`. All 149 selected
source/build files were checked against their Git blob hashes before editing.

| Check | Result and limit |
| --- | --- |
| Fresh CPython 3.12 dependency installation | Passed using requirements.txt; resolved packages recorded as constraints-release-check-py312.txt |
| Dependency consistency | pip check passed |
| Existing focused regressions | 8/8 passed |
| Isolated API and SQLite contracts | 6/6 passed with external network calls blocked and a temporary database |
| Locked frontend installation | npm ci passed using the committed package-lock.json |
| Original tagged frontend strict build | Failed with 37 TypeScript diagnostics |
| Repaired frontend strict build | tsc -b and vite build passed after changes to 12 frontend files |
| Production data, credentials and paid extraction | Not accessed or changed |

The API contracts check version reporting, provider catalog shape, missing and
invalid authentication, authenticated fallback reporting, credential-source
precedence, and repeatable addition of runs.error_message while preserving an
existing run. These tests do not validate a production database copy or live
provider access. The historical 55-column ASR workbook claim remains
unverified in this checkout because the original workbook is unavailable.

The frontend repairs reuse the existing repository's build corrections where
applicable. They align export IDs, API response types, dashboard statuses,
calendar components, and Recharts types without importing later scientific
pipeline features. The direct backend entry point now disables debug mode.
JWT defaults, origin restrictions, service startup, and persistent mounts still
require validation under the actual service configuration.

## Public runtime observations

On 2026-10-27, both `https://cretextract.com/health` and
`https://cretextract.com/api/health` returned HTTP 200 with application
`CreteXtract`, version `v0.1.9`, and semver `0.1.9`.
These responses establish the reported live version, not the deployed Git SHA,
credential status, database readiness, or extraction correctness.

At 2026-10-27T15:07:46Z, public GET /api/config/llm-models returned HTTP 200
with 12 catalog entries covering OpenAI, Gemini, Anthropic, and DeepSeek.
This verifies catalog accessibility only; authenticated refresh and actual
model/key/endpoint access remain unverified.

## Automation

`.github/workflows/release-validation.yml` defines backend dependency,
compilation, regression/API contract, and locked frontend build checks.
Its checkout/setup actions are pinned to retrieved commit SHAs. It uses no
provider credentials and contains no merge, tag, deployment, or production-data
operations. A workflow definition or local pass is not evidence that GitHub
Actions has completed successfully; record the run URL and conclusion separately.

Reproduce the backend checks from the repository root:

```bash
python -m venv .venv-release
.venv-release/bin/python -m pip install -r minimal_modular/requirements.txt -c minimal_modular/constraints-release-check-py312.txt
.venv-release/bin/python -m pip check
cd minimal_modular
../.venv-release/bin/python -m unittest -v test_failure_safety test_release_contract
```

Reproduce the frontend checks from `frontend/` with Node.js 24:

```bash
npm ci --no-audit --no-fund
npm run build
```

## Minimum remaining operator sequence

1. Recover the actual running backend source, frontend artifact provenance,
   process-manager/startup configuration, Git SHA, and uncommitted source
   changes. A checkout HEAD alone is insufficient if the running process or
   deployed artifact came from another state. Reconcile the recovered code
   through review. Confirm every production change is present in the selected
   candidate before merging; do not downgrade production to this branch.
2. Take a provider-level snapshot of the current database and persistent volume.
   Record its ID, time, coverage, and successful recovery on a copy. Record the
   current deployment artifact as the rollback target and test application/data
   compatibility. The August source backup is not current recovery evidence.
3. Complete credential rotation for OpenAI, Gemini, Anthropic, DeepSeek, and
   Datalab. Record provider-side revocation evidence without key values. Update
   all applicable user and global configuration records plus service environment
   keys; the lookup priority is user configuration, global configuration, then
   environment. Mounting environment keys alone does not complete this gate.
4. Validate the exact candidate under production dependencies and settings:
   production JWT secret, explicit HTTPS origins, debug disabled, production
   service startup, persistent paths, correct built frontend API URL, and
   SKIP_LLM_PREFLIGHT=0. Confirm database access independently of /health.
   Verify refresh authentication and inspect liveProviders, fallbackProviders,
   and warnings; HTTP 200 alone does not establish provider access.
5. Run one cached and one uncached single-PDF extraction on the staged candidate.
   For the uncached test, disable relevant PDF/LLM/schema cache reads and verify
   the outbound execution evidence. Record provider/model, schema/workbook
   identity, expected and observed rows, exact header order, output artifact,
   and failure reporting. Validate the original 55-column schema with its actual
   workbook before marking that claim complete.
6. Attach candidate SHA, check/run URLs, snapshot/restore evidence, credential
   rotation evidence, and smoke-test artifacts to the release record. Choose
   a version above the verified live version for changed release code, review
   and merge, tag the reviewed commit with a new unused tag, then deploy that
   exact artifact. Recheck health, authentication, catalog access, and extraction.
   Roll back to the recorded current-production artifact if verification fails.

## Access boundary

This session has repository access and public HTTP access. Hostinger plugin
discovery returned mail access only; no host-management connection or SSH agent
was available. Credential revocation, snapshots, authenticated live provider
checks, cached/uncached paid smoke tests, merge, new tagging, and deployment
remain incomplete. None of these gates may be marked passed from the local
checks above.
