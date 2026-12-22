# Contributing to LifeSync

Start with the [sample workspace](README.md#run-the-demo). It works without
an email provider or database. The [architecture guide](docs/ARCHITECTURE.md)
explains the boundaries between UI, API, scheduler and prediction code.

## Propose a change

1. Check [known issues](docs/KNOWN_ISSUES.md) and existing issues. Discuss
   changes to authentication, data collection, licenses or service boundaries
   with the maintainers before implementation.
2. Fork the repository and branch from `main`. Keep the change focused.
3. Add a regression test and run the [relevant checks](README.md#run-the-full-application-checks).
   For ML changes, see the [optional research tests](README.md#optional-research-tests).
   Use disposable databases. Never run tests on a daily-use or hosted database.
4. Open a pull request explaining the user impact, the checks you ran, and
   remaining risks. Include demo-only screenshots for visible changes.

## Protect personal data

Use fictional examples. Keep credentials, account exports, real chat text,
database archives and local models out of Git. Clear notebook outputs before
submission. Inspect staged files and author metadata before pushing.
Use a GitHub no-reply address if you want your email to stay private.

For changes to prediction features, document data rights, feature availability
at decision time and the split used for validation. Label synthetic evidence.
Keep measured outcomes distinct from projections.

Only submit work you have permission to contribute under the
[MIT license](LICENSE). Preserve required third-party notices.
Use the [private reporting process](SECURITY.md) for security concerns.
