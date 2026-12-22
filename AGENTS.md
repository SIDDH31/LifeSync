# LifeSync project instructions

Build for students, working professionals and everyday personal planning.

## Before making changes

1. Read [PROGRESS.md](PROGRESS.md), [ROADMAP.md](ROADMAP.md), and the
   [decision log](docs/DECISIONS.md). Check the latest user instructions for
   the active phase, approvals, and scope. Inspect Git status, applicable
   instructions, and relevant files before editing.
2. Work in one clearly defined phase at a time. **Obtain explicit user approval
   before starting the next phase.** Finishing a phase or listing future work
   in the roadmap does not authorize it. If approval is unclear, ask before
   advancing. Record approvals in the progress log when received.
3. Ask before major architectural changes, including stack selection, changes
   to storage or data movement, and new service boundaries. Explain the problem,
   options, trade-offs, and recommendation. Record the outcome in the decision
   log. Keep proposals visibly separate from accepted decisions.

## Engineering and mentoring

- Preserve working components and user edits. Make focused, modular changes.
  Use clear interfaces, appropriate validation, and maintainable tests. Avoid
  unrelated rewrites and unnecessary dependencies. Explain any new dependency.
- Never hardcode secrets or commit credentials, personal logs, or private
  data exports. Inspect staged files for unintended content. Never push to a
  remote unless the user explicitly requests it.
- Explain important implementation choices in student-friendly technical
  language. Connect algorithms to their inputs, outputs, assumptions, and
  failure cases. Add durable explanations to
  [LEARNING_NOTES.md](docs/LEARNING_NOTES.md).
- Use actual ML models for predictive work. An LLM API alone cannot fulfill
  the ML objective. Compare learned models with simple baselines and evaluate
  on data that was unavailable during training.
- Never invent datasets, metrics, or test outcomes. Document provenance,
  permitted use, and limitations in [DATASETS.md](docs/DATASETS.md). Record
  reproducible experiments and observed results in
  [ML_EXPERIMENTS.md](docs/ML_EXPERIMENTS.md). Label illustrative examples
  and test fixtures clearly and keep them out of empirical results.

## Before closing a phase

1. Run relevant checks against the phase deliverables. For documentation,
   check file presence, links, status consistency, and any changed Git rules.
   For software, run applicable automated tests and verify affected workflows.
   For ML, also check leakage, split integrity, and reproducibility.
2. Update [PROGRESS.md](PROGRESS.md) with status, delivered work, checks
   actually run and their outcomes, and remaining tasks for each affected
   phase. Update [CHANGELOG.md](CHANGELOG.md) for delivered changes and
   [KNOWN_ISSUES.md](docs/KNOWN_ISSUES.md) for unresolved defects or blockers.
   Keep the README and architecture document aligned with the repository.
3. Distinguish implemented, proposed, and unverified work in reports. If a
   required check cannot run or fails, explain why and leave the phase open.
   Summarize what changed, what was tested, and what remains. Stop at the
   phase boundary and wait for approval.
