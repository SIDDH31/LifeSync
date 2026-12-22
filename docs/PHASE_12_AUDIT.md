# LifeSync Phase 12 · Comprehensive testing and security review

**15 December 2026 · Local review complete. Hosted release remains unverified.**

The review covered the current working tree through migration 009, including
the earlier scheduling and personalization changes. Eight findings were
corrected in the project or its isolated environments. The final six suites
passed 131 tests. No real accounts, live email, hosted databases or personal
models were activated. [Known issues](KNOWN_ISSUES.md) tracks release risks.

## Findings and fixes

Severity describes the potential impact in this project. Medium findings
affect availability, data quality or a security boundary. Low findings
concern narrower edge cases. High release risks below require evidence
before real accounts or forecasts are enabled.

| ID and category | Severity | Observed issue and root cause | Implemented fix | Verification | Remaining limitation |
| --- | --- | --- | --- | --- | --- |
| P12-1 · Request handling | Medium | JSON writes had no application size bound before parsing. A proxy was the only planned limit. | [ASGI middleware](../apps/api/main.py) counts bytes for POST, PUT, PATCH and DELETE before parsing, up to 128 KiB. | Oversized fixed and streamed requests returned structured 413 errors with no-store. No provider call occurred. | A proxy still needs connection, header, timeout and traffic limits. |
| P12-2 · Transport | Medium | A secure origin setting did not enforce the incoming scheme. Some malformed configuration values passed validation. | Validate origin syntax and ports at startup. Reject HTTP under `/api/` with 400 before creating a session. | HTTP bootstrap set no cookie. Bad configuration tests and two real HTTPS browser workflows passed. | The eventual proxy must supply the verified original scheme and discard untrusted forwarding headers. |
| P12-3 · Request validation | Low | Selecting one header value left duplicates ambiguous on mutations. | Require one matching Origin and one CSRF token on writes, plus a single JSON content type on POST, PUT and PATCH. | Repeated Origin and token returned 403. Repeated media type returned 415. Normal writes still passed. | Confirm proxy header normalization in staging. |
| P12-4 · Dependencies | Medium | The earlier analysis environment inherited eight flagged libraries. The original notebook conversion pin and bundled pip also required attention. | Updated [research requirements](../requirements-eda.txt), constrained affected dependencies, created a clean isolated research environment and updated pip in the four isolated environments checked. | Final Python dependency checks and advisory scans were clean in all four. Notebook 03 executed. | The shared Anaconda installation and old inherited environment were left alone. Do not reuse them for LifeSync. Advisory results are time-specific. |
| P12-5 · Web and database performance | Medium | Per-habit and per-day requests repeated session and database work for streaks. | [Page habits before joining logs](../apps/api/repository.py), derive up to 30 consecutive days in the service and return each log's edit token. The [web client](../apps/web/src/lib/api.ts) reads pages of 100. | Eight-habit fixture fell from 32 activity reads to one. Two-page demo, isolation, gaps, date bounds and stale edits passed. | This measures activity reads only. The workspace still loads other collections and a connection opens per API request. |
| P12-6 · Feature engineering | Medium | Subtracting two times sharing a named zone could measure wall-clock minutes across daylight saving changes. | [Snapshot.remaining](../apps/api/personal.py) converts both instants to UTC before subtraction. | New York 01:50 to 03:15 on the spring transition measured 25 minutes, matching the focus budget. Personal inference checks passed. | This covers elapsed time. User availability and local-day grouping still depend on correct zone settings. |
| P12-7 · Evaluation | Low | Offline evaluation could count a decision exactly at the model cutoff although online inference would abstain. | [Weekly evaluation](../scripts/learning_job.py) counts equality only in total coverage and still rejects earlier overlap. | A cutoff and a later sample yielded one eligible prediction out of two. Purging and rollback tests passed. | Real coverage and accuracy need independent observations. |
| P12-8 · Research reproducibility | Medium | The first clean run failed the OULAD matrix check. Equal forecast dates had no deterministic tie-break. All 100,675 attempts agreed by key. | Sort by day, assessment and student. Reject duplicate keys. Align earlier exports and restrict [legacy hash checks](../scripts/advanced.py) to the matching LS-06-v1 OULAD splits. | Shuffling input kept results identical. Altered labels were rejected. Seven matrices, notebook 03 and the saved models verified. | Old artifacts remain immutable. Refit results may differ because row order affects seeded sampling. |

## Coverage and observed results

| Check | Result | Evidence and scope |
| --- | ---: | --- |
| [Research](../scripts/check_all.py) | 31 passed | Eight offline source checksums matched. Verified transformations, train-only statistics, user separation, chronological folds, delayed outcomes, tuning isolation, explanations and diary comparisons. |
| [PostgreSQL](../db/test_database.py) | 27 passed | Disposable PostgreSQL 17, migrations, upgrade and rollback, constraints, concurrent timer starts, role permissions, forced row security on application tables, transaction reuse, consent, retention, export and erasure. |
| [Backend](../apps/api/tests/test_api.py) and unit tests | 52 passed | FastAPI, real local PostgreSQL, fixture provider. Covered sign-in, rotation, session mismatch, expiry, logout, malformed input, ownership, retries, redaction, tracking, reports, forecasts, planning, personalization and recovery. |
| [Supplemental audit](../apps/api/tests/review.py) | 4 passed | Anonymous route matrix, concurrent account isolation, habit request comparison and ten constrained schedules. Run separately from discovery. |
| [Web client](../apps/web/tests) | 15 passed | Client logic and browser checks on the static build, including error states, theme, keyboard, navigation, demo boundaries, pagination, edit tokens, charts and layout. |
| [HTTPS workflows](../apps/web/tests/integration.py) | 2 passed | Browser → FastAPI → disposable database. Planning, edits, ratings, reset, sign-out, synthetic estimates, feedback and outcomes. Only the external identity service was simulated in the sign-in path. |

Ruff passed for `apps`, `db` and `scripts`. ESLint, TypeScript and the
production Next.js build passed with 27 static pages generated. Timings,
artifact replays and individual endpoint checks below are separate from
the 131-test count.

### Authorization, secrets and deployment

- The [request dependencies](../apps/api/dependencies.py) bind a verified
  session to a transaction-local owner. Repository queries and PostgreSQL
  policies enforce ownership. The review checked all 56 documented
  non-authentication operations without a session. Each returned 401 and
  included private caching, content sniffing, framing, referrer and transport
  protections. Authenticated workflows covered representative operations.
  The anonymous sweep alone cannot establish success for every valid payload.
- Four independent synthetic sessions each created a distinct task and
  read the collection ten times concurrently. All 40 reads returned only
  that owner's task. Median response was 221.08 ms and p95 was 307.02 ms.
  This small local check cannot establish capacity for a hosted workload.
- Local signature checks found no matching private keys, selected provider
  tokens, signed tokens, credential-bearing PostgreSQL URLs or long literal
  secret assignments in 135 Git-visible text files, 163 static export text
  files and 216 reachable Git history text blobs. Seven sample private or
  generated paths were correctly ignored. The signature check excludes
  ignored private files, binary content,
  remote logs and hosted configuration. Encoded or unusual secrets can escape
  pattern matching. The API redaction test also kept a sample title out of
  logged and returned validation errors.
- npm audit reported zero advisories for the full lockfile and the production
  selection. The original Python findings covered fonttools, Pillow, Pygments,
  tornado, nbconvert, soupsieve, bleach and mistune. After isolation,
  `pip check` and `pip-audit` found no broken requirements or known advisories
  in the API/trainer, database, research and audit environments. Constraints
  only apply to packages the dependency resolver needs. Rerun at release.
- Reviewed the [static export](../apps/web/next.config.mjs), environment
  validation and [deployment plan](SECURITY_AND_OPERATIONS.md). The repo
  provides a local HTTPS harness. The hosted path router, static content
  security policy, managed database, mail service and backup configuration
  remain proposals. The API and web export should be upgraded together,
  with API 1.4.0 available first. No new database migration is required.
  Review references include [OWASP request protection](https://cheatsheetseries.owasp.org/cheatsheets/Cross-Site_Request_Forgery_Prevention_Cheat_Sheet.html)
  and [PostgreSQL row security](https://www.postgresql.org/docs/17/ddl-rowsecurity.html).

### Rendering, query volume and scheduling

- At 375 px, the landing page, sign-in, registration and 11 demo screens
  fit without horizontal document overflow. Four demo pages each at 320,
  768 and 1440 px also fit. Navigation to the visible heading and ready
  fonts took 127–517 ms across those 12 local samples. These include
  automation wait time and exclude realistic mobile network conditions.
- For eight fictional habits with three done days and a preceding gap,
  sequentially replaying 32 individual HTTP reads took a median 3,990.18 ms
  over three runs. The summary took 114.60 ms over ten runs. Both used
  the in-process API and real local PostgreSQL. The summary uses one joined
  activity query per page plus session and calendar work. Neither total SQL
  statement counts nor whole-page load times were measured in this comparison.
- Five daily and five weekly synthetic cases used 50 tasks each. All
  respected deadlines, intact durations, allowed windows, fixed commitments,
  saved work, work gaps and the 300-minute daily cap. Each objective matched
  or exceeded priority first. The final day median/max was 1,017.62/1,022.30 ms
  and week median/max was 1,084.93/1,093.26 ms. One was proven optimal and
  nine feasible. An earlier run also exercised two priority fallbacks.
  Search stops after its one-second solver budget plus surrounding work.
  An initial test incorrectly required gaps around calendar meetings. The
  corrected check enforces gaps between work blocks including pinned work.
  Meetings may occupy the intervening time under the existing design.

### ML and personalization

- The [offline replay](ML_EXPERIMENTS.md) verified 18 saved Phase 5
  pipelines and 10 Phase 6 models. No public-data estimator was deployed.
  The archived OULAD LightGBM Brier losses were 0.08988 on training,
  0.17429 on validation and 0.12076 later. The larger validation loss
  warrants caution about overfitting and different cohorts. It does not
  establish a single cause or predict LifeSync user accuracy.
- Replayed the diary comparison. The selected four-report history had a
  lower improvement bound of +0.01565 on validation and −0.03119 later.
  This fails to establish a transferable minimum. Existing personalization
  protections include independent grants, reset, feedback exclusion, drift
  checks, inactive staging and rollback. These paths passed on fixtures.
- The [synthetic benchmark](../apps/api/tests/benchmark.py) reused a
  snapshot per target with rolled-back issuance. It measured the scoring
  and service paths within an open connection. Each estimate was identical
  on 200 of 200 iterations for each target. Database work dominated scoring.
  Network, session setup and transaction commit were outside the timed path.

| Synthetic target | Scoring p50 / p95 (ms) | With SQL p50 / p95 (ms) |
| --- | ---: | ---: |
| Confirmed focus minutes | 0.1918 / 0.5053 | 3.0558 / 8.3406 |
| Completion probability | 0.2140 / 0.3024 | 3.9121 / 4.6775 |

## Reproduction

Use [approved local inputs](DATASETS.md), the [research environment](EDA.md)
with `requirements-advanced.txt`, [database tooling](DATABASE.md), the
[personal test environment](API.md) and the [web setup](FRONTEND.md).
Use separate virtual environments. In PowerShell from the repository root,
set `$research`, `$database` and `$api` to the corresponding Python executables
and set `PG_BIN`. Artifact verification needs the trusted local archives.
The example leaves saved experiments and notebook outputs untouched.

```powershell
ruff check apps db scripts
& $research scripts/check_all.py --db-python $database --api-python $api
& $research scripts/baselines.py verify
& $research scripts/advanced.py verify LS-06-v1
& $research scripts/personalization_study.py
& $research -m nbconvert --to notebook --execute --stdout notebooks/03_preprocessing_and_leakage.ipynb > $null
& $api -m apps.api.tests.review
& $api -m apps.api.tests.benchmark
Push-Location apps/web
npm.cmd run lint
npm.cmd run typecheck
npm.cmd run build
npm.cmd test
npm.cmd audit
npm.cmd audit --omit=dev
Pop-Location
& $api -m apps.web.tests.integration
```

For dependency checks, run `python -m pip check` in each isolated
environment. Use a separate pip-audit installation with
`python -m pip_audit --path <environment-site-packages>` for each target.
Use the research environment's kernel for the notebook. The Windows run
printed a ZeroMQ selector fallback warning and Matplotlib deprecation
warnings. Execution completed.

**Disposition.** No local failure remains from these suites. Live identity,
hosted isolation, recovery, realistic load, cross-browser accessibility
and independent personal model evaluation remain open. See
[release risks](KNOWN_ISSUES.md) before any pilot. No next phase was started.
