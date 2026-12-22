# LifeSync roadmap

Phase 0 covered repository setup. Phase 1 defined the architecture.
The owner assigned Phase 3 to exploratory data analysis and preprocessing.
Phase 4 covers the database, followed by 4.1 audit fixes. The owner assigned
Phase 5 to baseline machine learning and Phase 6 to advanced evaluation.
Phase 7 covers backend development, including dashboard and recommendation
endpoints. The owner assigned Phase 8 to frontend and UI/UX development.
Phase 9 covers local machine learning integration for both personal targets.
Phase 10 covers daily and weekly scheduling and explicit plan review.
Phase 11 covers opt-in personalization, feedback, monitoring and weekly learning.
Phase 12 covers comprehensive testing, security review and verified corrections.
Phase 13 covers deployment preparation, a local rehearsal and portfolio materials.
Phase 13.1 adds persistent local use from Antigravity IDE with Docker and PostgreSQL.
Phase 14 covers the landing redesign, focus controls, forecast visibility and goal coaching.
Phase 14.1 makes Planify the signed-in start page.
Live deployment remains subject to approval. Earlier application proposals
now cover remaining hosted integration, privacy and validation work.
See [PROGRESS.md](PROGRESS.md) for actual status.
Each transition requires explicit approval, including after a successful
review. Major architecture decisions require separate agreement on the choice.

| Phase | Intended outcome | Evidence needed to close the phase |
| --- | --- | --- |
| 0 · Repository setup | A documented starting point for future sessions | Git verified, requested files present, links and ignore rules checked, no application code added |
| 1 · Requirements and design | A first workflow, measurable prediction target, data definitions, and agreed architecture | Walk through student and professional scenarios, identify what is known at prediction time, review privacy and acceptance criteria, and record approved choices |
| 2 · Dataset research and acquisition | Source inventory, approved archives, reproducible tools, synthetic fixtures and first-party strategy | Verify source terms, file hashes, aggregate counts, isolation and reproducibility without training |
| 2.1 · Additional research datasets | Acquire deadline, learning-goal, routine and procrastination observations | Verify releases, licenses, checksums, local counts and candidate labels |
| 3 · Exploratory data analysis and preprocessing | Executed notebooks, source profiles, feature engineering and processed research matrices | Verify label availability, training-only fits, chronology, reproducibility and fixture isolation |
| 4 · Database and personal data collection | PostgreSQL migrations, synthetic seed, tracking and privacy functions, export and training projection | Test constraints, ownership, clock boundaries, consent, outcomes, migration replay, retention and erasure in isolation |
| 4.1 · Audit corrections | Retry, timing, privacy, archive, deadline and live-progress fixes | Replay migrations, test each reported failure, reconcile project status |
| 5 · Baseline machine learning development | Offline supervised benchmarks and descriptive clustering on approved studies | Validate chronology and groups, compare against simple baselines, reproduce scores and verify saved pipelines |
| 5.1 · Application integration | Proposed tracking screens, hosted sign-in and data controls | Verify registration, session isolation, retries, corrections, scheduled retention, export and deletion before a pilot |
| 5.2 · Patterns and data quality | Today and weekly views with counts, coverage and time-of-day summaries | Verify aggregates against hand calculations, check missing and duplicate records, review pilot safeguards, and document whether real data supports modeling |
| 6 · Advanced machine learning and evaluation | Offline challengers, transfer and reliability checks, explanations, versioned artifacts and model cards | Compare fixed splits and reserved samples, verify reproducibility and decide whether evidence supports serving |
| 6.1 · Personal model validation | Proposed personal baseline and focus model on consented records | Check temporal splits, leakage, calibration, errors, abstention and privacy before promotion |
| 7 · Backend development | Modular FastAPI, authenticated tracking, statistics, forecast reads and recommendation previews | Test requests, authentication contract, real PostgreSQL isolation, retries, summaries, fallbacks, validation and OpenAPI |
| 8 · Frontend and UI/UX development | Responsive Next.js client for personal planning, tracking, reports and preferences | Verify static export, lint, typed contracts, browser workflows, API integration and separation of sample data |
| 9 · Machine learning integration | Versioned personal inference, abstentions, feedback, outcome tracking and descriptive patterns | Verify preprocessing parity, timing, isolation, fallbacks, latency and the complete browser path in a disposable environment. Keep production release subject to independent evidence. |
| 10 · Intelligent scheduling | One-day and seven-day optimization, personalized preferences, fixed commitments, manual review and replanning | Compare with priority first, test edge cases, prevent stale and overlapping writes, verify saved blocks through the browser and explain the objective. |
| 11 · Personalization and continuous learning | Cold start, optional ranking, descriptive insights, feedback, drift, weekly candidate staging, rollback and reset | Test consent, isolation, chronology, fallback and recovery. Compare against a non-personal baseline and distinguish proxy results from actual product validation. |
| 12 · Comprehensive testing and security review | Review the application, data, ML, scheduling, personalization and deployment boundaries. Fix confirmed defects and report residual risks. | Run unit, integration, API, database, end-to-end, inference, scheduling, performance, security and responsive checks. Record observed results separately from hosted release requirements. |
| 13 · Deployment and portfolio preparation | Release images, configuration, health, monitoring, recovery, CI and delivery workflow, technical and portfolio reports | Build and exercise both images, rehearse migrations and restore, check documentation and compare original scope with implemented behaviour. Keep spending and hosted rollout separate. |
| 13.1 · Daily local use | Antigravity terminal launcher, local sign-in, Docker services, PostgreSQL persistence and backups | Check HTTPS, registration, fresh login after container recreation, saved tasks, focus review and backup recovery in isolation. |
| 14 · Frontend and workflow review | Sliding story, accessible controls, timer repair, habit prompts, forecast status and editable goal plans | Verify responsive layouts, timer recovery, cold-start goals, progress, replanning, isolation and source labels. Continue review of remaining screens. |
| 14.1 · Planify | Chat-first signed-in home, editable drafts and follow-up questions using the local service | Verify clean start, mode switching, fallback, review, mobile layouts and real local inference with disposable data. |
| 14.2 · Study ML | Bring the compatible public-data models into local Planify chat | Verify model provenance, adapted performance, abstention, single-message scope and real-model integration. Exclude unsupported personal predictions. |
| 14.3 · Worldwide delivery feasibility | Compare AI cost, device support, storage and account hosting | Measure the current footprint, verify demo fallback and identify approvals needed before implementation. |
| 14.4 · First Light redesign | Refresh all public and workspace routes and review the project | Browser, API, database, ML, layout and accessibility checks on the local build. |

## Release mapping

The [product matrix](docs/PRODUCT.md) defines release scope. The proposed
MVP draws on Phases 4–11. Hosted authentication and release verification
still require an approved application milestone.
A usable tracking pilot can collect opt-in observations
after the relevant privacy and recovery controls have been verified. Forecast
display requires independent evidence. If there is insufficient data to
validate personal models, agree with the owner how to proceed before advancing.

Both forecast contracts and monthly review now have local implementations.
Release of task probabilities, monitored model updates and planning-time
ranking remain proposed for Version 2. Advanced integrations and sequence
models would require new evidence and separate design review. Neither release
has implementation authorization.

## How the phases connect

The definition of productivity determines which observations are useful.
Tracking comes before personalized analysis so a user can build a history.
Descriptive patterns can be useful even when there is too little history to
support a reliable prediction. If data is insufficient, document the gap
and revisit the plan with the owner before making performance claims.

Prediction and scheduling need different checks. A model can estimate a
promising time for focused work while a scheduler must still respect a
calendar conflict. Evaluate both before recommending a schedule to users.
