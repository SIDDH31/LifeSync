# Security, privacy and deployment

For the current Phase 13 local implementation, see the
[release runbook](DEPLOYMENT.md). It covers the HTTPS proxy, TLS checks,
private health probes, restricted runtime role, redacted monitoring,
backup rehearsal and operator-controlled recovery. Provider-side controls,
production rollout and the ongoing operations described below remain proposed.

**Local use only.** [Phase 13.1](LOCAL_TESTING.md) assumes exclusive
control of the Windows account and Docker. Local sign-in codes are visible
to the Docker operator. Keep the origin on loopback, private keys out of
Git and the unencrypted database archives in protected storage.

**Proposed controls for a private web pilot.** Phase 4 implements and tests
[database controls](DATABASE.md) in an isolated PostgreSQL cluster. Identity
verification, external revocation, job scheduling, restore reconciliation and
hosted access tests remain prerequisites for real personal data.

Phase 7 implements the [session flow](API.md) against a simulated provider
and real local PostgreSQL. Pre-login sessions last ten minutes and allow five
verification attempts per challenge. Resends have a one-minute cooldown per
email. Per client address the minute limits are 60 new sessions and 20 send
requests. Sessions expire after 30 minutes idle or 12 hours total. Refresh
holds the browser row lock and checks identity again. Logout deletes local
state before attempting provider revocation twice. Persistent retry, external
revocation checks, key rotation procedures and hosted controls need testing
before a pilot. These limits are development defaults subject to review.

Phase 9 keeps personal coefficients inside PostgreSQL and the API process.
There is no file upload or Python object deserialization path for serving.
An owner-bound SHA-256 digest checks for accidental substitution. It cannot
authenticate a malicious database administrator. The trusted review role
and the API login must remain separate. Withdrawal removes snapshots,
estimates, ratings and model records. An unavailable model leaves tracking
available. An unavailable database still prevents saving any change.

## Identity and request path

**Phase 12 local controls.** The application rejects HTTP under `/api/` and
counts write bytes before parsing. The 128 KiB cap includes requests without
a declared length. Ambiguous Origin or CSRF headers on writes fail closed.
The [regression tests](../apps/api/tests/test_api.py) exercise those paths.
The [supplemental review](../apps/api/tests/review.py) checks anonymous
access and response headers. See the [local results](PHASE_12_AUDIT.md).

In a hosted environment allow only the intended proxy to reach the API.
Replace incoming forwarding headers at that boundary, set the original
scheme from the TLS connection, preserve Origin and route private paths
without caching. Test body limits, header limits, read timeouts, trusted
proxy addresses and static page policies separately during staging.
The local HTTPS harness cannot verify those settings on a future host.

```mermaid
sequenceDiagram
    actor User
    participant Web as Browser
    participant API as FastAPI
    participant Auth as Supabase Auth
    participant DB as Private PostgreSQL schema
    User->>Web: Choose registration or sign-in
    Web->>API: Request code with CSRF protection
    API->>Auth: Send email code with explicit signup policy
    Auth-->>User: Single-use email code
    User->>Web: Enter code
    Web->>API: Verify challenge
    API->>Auth: Verify code and retrieve identity
    Auth-->>API: Verified subject and provider session
    API->>DB: Create profile if needed and store protected session
    API-->>Web: Set opaque session cookie and rotate CSRF token
    Web->>API: Request private resource
    API->>DB: Resolve session and bind owner in transaction
    DB-->>API: Owner-scoped records
    API-->>Web: Private response with caching disabled
```

1. **Registration and login.** Ask for an email code through FastAPI. Permit
   account creation only on the explicit registration path. Disable automatic
   sign-up on login, configure the email code template and require verification
   before profile creation. Bind the challenge to the intended action and
   browser. Limit attempts, resends and verification lifetime. Use generic
   responses to reduce account enumeration. Email access is a dependency and a
   compromised mailbox is a residual risk. See [Supabase email OTP](https://supabase.com/docs/guides/auth/auth-email-passwordless)
   and [SMTP configuration](https://supabase.com/docs/guides/auth/auth-smtp).
2. **Session boundary.** Use the provider’s [verified user lookup](https://supabase.com/docs/reference/python/auth-getuser)
   with the returned access token. Derive the subject only from the verified
   identity. Store a digest of a high-entropy opaque session ID, subject,
   expiries and encrypted provider tokens in restricted server storage.
   Hold encryption keys separately. Send only the opaque ID in a
   `__Host-` cookie with Secure, HttpOnly, SameSite=Lax, Path=/ and no Domain.
   Rotate at login and reauthentication. Never put credentials in local
   storage, URLs or frontend build variables.
3. **Revocation.** Enforce idle and absolute limits on the server. Serialize
   refresh per session and atomically replace rotated tokens. Verify identity
   on refresh and deny access on failure, mismatch or expiry. Check local
   revocation and account state on every request. A remote revocation may
   be invisible until revalidation, so bound that interval by access-token
   expiry and reverify before sensitive actions. Require a fresh code for
   export or deletion. Invalidate the local session first on logout, clear
   the cookie, revoke the provider session and retry provider failures.
   See [provider session lifecycle](https://supabase.com/docs/guides/auth/sessions)
   and [OWASP session guidance](https://cheatsheetseries.owasp.org/cheatsheets/Session_Management_Cheat_Sheet.html).
4. **Browser protection.** Use one origin. Require a server-issued synchronizer
   token in a custom header and validate Origin on mutations, including login
   and logout. Bind pre-login tokens to a temporary session. Reject unexpected
   origins and content types. Disable cross-origin credential sharing.
   Enforce TLS, HSTS, a restrictive content security policy, safe text
   rendering, frame protection and `Cache-Control: private, no-store` on
   personal responses. Never cache an authenticated page in a shared CDN.
   See [OWASP CSRF guidance](https://cheatsheetseries.owasp.org/cheatsheets/Cross-Site_Request_Forgery_Prevention_Cheat_Sheet.html).

## Authorization and isolation

- Keep app tables outside exposed schemas. Revoke direct anonymous and
  browser-role access. Disable the Data API if unused. A dedicated migration
  owner creates tables. API and training roles cannot own those tables,
  assume the owner role or bypass row security. No privileged service key
  in the browser or routine request path. Review [Supabase data security](https://supabase.com/docs/guides/database/secure-data).
- Begin a database transaction, set the verified user ID with transaction-local
  `set_config`, then query with explicit owner filters and parameters.
  Row-level security (RLS) compares the owner with this context for both
  existing rows and proposed inserts or changes. Missing or empty identity
  denies access. Do not assume a direct database connection automatically
  carries the user's Supabase identity. Roll back failed transactions before
  returning connections. Exercise both same-connection and pooled reuse.
  See [PostgreSQL RLS](https://www.postgresql.org/docs/current/ddl-rowsecurity.html)
  and [transaction-local settings](https://www.postgresql.org/docs/current/functions-admin.html).
- This context protects against accidental query omissions. A compromised
  application role capable of setting its own context remains a risk.
  Restrict network access, parameterize all values, allowlist dynamic sort
  fields, use least-privilege grants and audit administrative access.
- Isolate session lookup from business queries through a restricted interface.
  Give the trainer access only to approved structured inputs, outcomes and
  model records for one assigned account at a time. No access to email,
  titles, check-ins or session secrets. A separate narrowly authorized
  deletion process handles provider identity removal and purge receipts.

## Data lifecycle

| Data | Proposed handling |
| --- | --- |
| Personal history | Collect only entered fields. Keep while the account owner chooses to retain them. Support individual correction, deletion and export. No screen monitoring, calendar scraping or advertising trackers. |
| Sleep, mood, energy | Optional and private. Exclude from initial ML, incident reports and general analytics. Future use needs a new purpose and explicit agreement. |
| ML inputs and outputs | Per-user opt-in from that point forward. Store compact snapshots and model versions only while permitted and useful. Keep the active and one eligible prior model for rollback. Remove superseded candidates after review. |
| Sessions and diagnostics | Purge expired credentials promptly. Retain redacted operational events for a proposed 14 days and retry keys for 24 hours. Never log codes, tokens, task names, check-ins, raw payloads or feature vectors. |
| Backups | Require encrypted storage and verified restoration. Document a maximum recovery and retention window for the chosen provider plan before accepting real data. Restores must reapply withdrawals and deletions before reopening access. |

**Corrections.** Recompute summaries from current source records. A correction
or deletion affecting model inputs or labels increments the account's data
epoch in the same transaction. Block stale models and scheduled jobs, remove
affected snapshots and predictions, and purge obsolete parameters. Rebuild
only from remaining eligible evidence. Never substitute a corrected value
into a historical feature that was unavailable at decision time.
If precise dependencies of a rolling feature are unavailable, invalidate
every later snapshot for that account that could include the changed record.
This can reduce the usable history and temporarily disable estimates.

**Withdrawal.** Change consent and increment the epoch together. Stop
prediction and job publication immediately, revoke queued work and purge
personal snapshots, model parameters and derived forecasts. Keep ordinary
tracking unless the person also requests deletion. Re-enabling starts fresh.

**Account deletion.** Verify again, mark the profile deleting, revoke all
app sessions, freeze writes and enqueue an idempotent purge in one transaction.
Remove derived material, source data and provider identity. Retry partial
provider failures with bounded backoff and alert on exhausted attempts. Keep
a minimal deletion marker in a restricted ledger independent of the restored
database until all relevant backups expire. Record completion only after
verification. Explain residual backup retention before the user confirms.
A JSON export contains the user's history, decisions and visible estimates,
excluding session material, secrets and internal job credentials.

## Phase 11 · Private learning operations

Apply [migration 009](DATABASE.md) before starting the corrected API and
weekly job. Verify the active revision after any recovery attempt.
Adaptive toggles preserve continuous forecast consent. Full withdrawal
invalidates previous generations. Regenerate previews made by the earlier
API because the signed proof now covers the feedback eligibility flag.

Adaptive consent is separate from forecast capture. Turning adaptive
planning off stops analysis while allowing forecasts. Timing feedback
remains ordinary account data. Re-enabling uses the new consent timestamp.
The [reset command](DATABASE.md) clears learning history, withdraws both
permissions and preserves live commitments.

The [weekly entry point](../scripts/learning_job.py) is ready for an
operator's scheduler. There is no installed recurring trigger or real pilot.
Use the [private environment](../requirements-personal.txt) at repository
root. Inject `LIFESYNC_DATABASE_URL` for a dedicated trainer login,
`LIFESYNC_JOB_SUBJECT` for one authorized UUID and `LIFESYNC_REVIEW_POLICY`
as reviewed JSON matching [Policy](../apps/api/personal.py). Do not log
these inputs. Each target needs independent criteria. Use a weekly run
after Monday 00:00 UTC with reviewed validation, evaluation and expiry
lengths in days. Example command shape in PowerShell

```powershell
python -m scripts.learning_job --target completion weekly --validation-days $validationDays --test-days $testDays --expiry-days $expiryDays
```

The job skips an already staged period and checks for newly available
labels. Training ends before validation, which ends before the later
evaluation. The job reports the fraction of eligible test rows meeting
the score-display rules. Review this fraction with the errors. Weekly
windows can overlap, so reserve fresh days for independent release review.
Late reviews crossing boundaries are purged. Fitting occurs
outside the lock. The staged insert rechecks consent, epoch and cutoff
under the owner lock. Concurrent attempts can only stage one candidate
for the cutoff. Unsuccessful checks can be recomputed. Logs contain only
the job status on success. Keep failures and database diagnostics private.
Require manual approval and independent evidence before activation.

For operator recovery use a separate authorized owner login, never the
application or trainer. Verify the deployed revision, target and subject.
Inspect coverage and later losses per revision against history and review
drift flags. To restore an earlier eligible version or disable numerical
serving for this target, respectively, use one of these commands

```powershell
python -m scripts.learning_job --target completion rollback --current $active --previous $prior
python -m scripts.learning_job --target completion rollback --current $active
```

Recovery checks the current version, owner-bound checksum, target,
approval, cutoff, expiry and epoch under lock. A failed swap preserves
the active revision. Validate subsequent forecasts and abstentions.
Reverting does not train, regenerate or relabel historical estimates.

## Deployment topology

```mermaid
flowchart TB
    B[Browser] -->|HTTPS| Edge[One origin and path router]
    Edge -->|Static paths| Web[Next.js static files]
    Edge -->|API paths with no caching| API[FastAPI container]
    API -->|Verified TLS| DB[(Supabase PostgreSQL)]
    API --> Auth[Supabase Auth]
    Auth --> Mail[Transactional email provider]
    Cron[Private scheduler] --> Job[Same Python image with job command]
    Job --> DB
    Job -->|Deletion role only| Auth
    Vault[Managed secrets] --> API
    Vault --> Job
    API --> Obs[Redacted monitoring]
    Job --> Obs
```

- **Local** uses a local static client or development server with same-origin
  proxying and an isolated test database and identity service. **Staging**
  uses separate projects, keys, emails and clearly labeled fixtures.
  **Production** uses a managed static host and path router, an always-on
  Python container, private scheduled commands and a dedicated Supabase
  project in an agreed region. Select hosts after cost, residency, connection
  limits, email delivery and backup requirements are checked.
- Use bounded connection pools, verified TLS and direct or session-pooled
  connections for the persistent API depending on network support. Budget
  connections across replicas and jobs. Keep jobs off public HTTP routes.
  The scheduler claims jobs by lease and deduplicates by purpose, account,
  epoch and cutoff. Limit CPU and concurrency to protect interactive traffic.
- **Delivery** would run linting, type checks, tests, API schema comparison,
  two-user RLS checks, migration rehearsal, frontend build and browser smoke
  tests against fixtures. Promote reviewed immutable builds through staging.
  Apply additive migrations before dependent code. Remove old columns only
  after rollback compatibility is no longer needed. A release is a separate
  explicit action.
- **Recovery** uses independent app and model rollback. Disable forecasts if
  validation regresses. Revert to a compatible build on API failure. Test
  database restoration in isolation with deletion replay. Confirm backup
  coverage, restore objectives and a recovery drill against the selected
  [backup plan](https://supabase.com/docs/guides/database/backups).
- **Monitoring** tracks request latency, failures, database saturation, email
  delivery failures, job lag, pending deletion age, abstentions and delayed
  model errors. Use aggregate counters without user identifiers in telemetry.
  Alert on ownership failures, failed purges and repeated job failures.
  During an outage show unsaved state and permit safe retry. Never pretend
  an offline action was recorded.

## Verification required before real use

Test cross-account reads and writes through both HTTP and runtime SQL roles,
missing tenant context, refresh races, session fixation, logout, expired or
replayed codes, cross-origin writes, injection-safe display, log redaction,
backup restoration and a deletion racing a training job. Confirm region,
consent language, retention windows, eligible user ages and applicable
privacy requirements before a public release. No compliance claim is made.
