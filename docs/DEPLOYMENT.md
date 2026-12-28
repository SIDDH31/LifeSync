# LifeSync release and recovery guide

## Phase 15

Keep cloud inference off unless a [Workers Free account](https://developers.cloudflare.com/workers-ai/platform/pricing/)
is verified with no paid upgrade. For testing, set LIFESYNC_CF_ACCOUNT and
LIFESYNC_CF_TOKEN as private backend environment variables with only the
necessary Workers AI permission. Set LIFESYNC_CLOUD_FREE_CONFIRMED=1 only
after verifying the plan manually. This flag cannot detect billing changes.
Unset it and restart to disable. The guard allows ten calls per user and
100 total per UTC day across API instances sharing a database and session
key. Reservations commit before provider contact. Failed attempts count.
The database uses the existing keyed throttle buckets. No message bodies
go into them. The free plan is the cost boundary, since requests vary in size.
Never put the token in frontend settings. Rotate the limited Workers AI token
before expiry. A failed provider request falls back to browser assistance.
Test synthetic prompts and fallback before rolling out.

Before enabling, apply migration 011 for cloud goal sources and 012 for
the UTC validation fast path. Existing goal sources stay valid. To roll
back, turn off the provider flag first. A version that cannot read
`cloud_ai` goals is not compatible with workspaces containing those rows.

## Free hosted pilot

Use a free Render web service in Singapore and Supabase Free in Mumbai.
Keep the workspace without a payment method, automatic deployment off and
builds within quota. Use fictional records only. The [free web instance](https://render.com/docs/free)
sleeps after 15 idle minutes. [Supabase Free](https://supabase.com/pricing)
can pause inactive projects. Keep independent encrypted backups before
relying on stored data. No uptime or recovery guarantee is implied.

1. Apply the reviewed migrations in order with the release migration ledger.
   Use [the runtime role](../deploy/runtime-role.sql) with a separate random
   login password. Verify that this role can assume only the application
   privileges it needs. Keep owner credentials off Render.
2. Configure [Google](https://supabase.com/docs/guides/auth/social-login/auth-google)
   and the [GitHub provider](https://supabase.com/docs/guides/auth/social-login/auth-github)
   in Supabase. The OAuth app callback is the Supabase project URL plus
   `/auth/v1/callback`. The Supabase Site URL must be the **web service**
   HTTPS origin. Store the OAuth secret only in Supabase. The hosted launcher
   uses OAuth only. Check the providers returned by `/api/v1/auth/providers`.
   Keep the origin and redirect allowlist restricted to the account service.
   Verify Google with a fresh account before broader rollout. The local email workflow is unchanged.
3. Use one Docker service with [these settings](../render.yaml). Set the
   five variables privately on Render. Use the session pooler on 5432,
   `lifesync_runtime.<project-ref>` and a URL-encoded password for
   `LIFESYNC_DATABASE_URL`. Provide the Supabase CA PEM in
   `LIFESYNC_DB_CA_PEM` (literal `\n` is accepted), project URL, publishable
   key and a new Fernet session key. Never use the service-role key.
   Render supplies the public host and port.
4. Deploy a reviewed commit. Check `/_ready`, HTTPS, anonymous denial on
   `/api/v1/tasks`, the demo and cookie flags. Check database permissions,
   sign-in, sign-out, isolation and recovery before widening access. Revert to
   a known compatible image if necessary. A code rollback does not undo SQL.
5. For a local resource check set `LIFESYNC_HOSTED_CHECK=1` when running
   the rehearsal below. This exercises a 512 MiB container with a local
   database. It cannot validate hosted mail or sustained traffic.

The free build excludes language-model downloads and external chat. Ask and Plan
run locally in the browser with rules or an already available device model. Only explicit study comparisons call the coach
endpoint. Saved tasks and other account entries still use the API.

### Public frontend

The [public site](https://lifesync-web-kheg.onrender.com/) links to the
[account service](https://lifesync-planner.onrender.com/login/). Both deployments
are manual. Check the deployed commit on each after a release.

Deploy a separate free Render Static Site from the same reviewed commit,
with automatic deployment off. Set the root to `apps/web`, Node to 24,
`SKIP_INSTALL_DEPS=true`, `NEXT_PUBLIC_LIFESYNC_PILOT=1` and
`NEXT_PUBLIC_LIFESYNC_APP_ORIGIN` to the HTTPS web service origin without
a trailing slash. These are public build settings. Never copy backend
credentials to the static site. Build with `npm ci && npm run build:public`
and publish only `out/public-site`. No catch-all rewrite is needed.
Verify both origins from the repo root with
`node deploy/check-public.cjs <public-origin> <app-origin>`.
The public site has no account callback, API proxy or database access.
A cold web service can still delay opening the workspace. If a static
release fails, the web service also serves the full frontend.

**Original Compose rehearsal · 21 December 2026.**
The existing design uses one HTTPS origin, a static client, a private
FastAPI process and PostgreSQL. The [Compose example](../compose.yaml)
implements that topology on a single Linux host. The hosting choices below
are proposals for approval. The [project report](PROJECT_REPORT.md)
identifies remaining release gates.

Start with the [README deployment checklist](../README.md#deploy-to-staging)
for prerequisites, image selection and the operator environment. The host
uses the reviewed public source and controlled release images. Never copy Git credentials
into a container or enable public package access to work around a pull error.

For persistent single-user testing use the [daily launcher](LOCAL_TESTING.md).
Its terminal mailbox and dedicated local certificates are for a private
computer. Keep `compose.daily.yaml` separate from release infrastructure.

See the [Phase 14.3 delivery study](PLANIFY_DELIVERY.md) for measured
client sizes, model options and sign-up constraints. The study predates the pilot.

## Hosting decision

Illustrative USD monthly prices recorded on 16 December 2026.
Recheck region, tax, included resources, transfer, storage, email,
monitoring, domain and backup costs before approval. No uptime guarantee or
capacity estimate follows from a plan size.

| Use | Option | Cost basis | Reliability and operational trade-off |
| --- | --- | --- | --- |
| Portfolio now | Local static export and recorded demo, or an approved free static host | $0 incremental locally. [Render free services](https://render.com/docs/free) include static sites. | Static sample pages have no account backend. Preserve trailing slashes and Next navigation files. A free API can sleep after 15 minutes. |
| Short integration trial | Free Render web service and [Supabase Free](https://supabase.com/pricing) | Potential $0 within quotas, including 500 MB database storage | Project inactivity can pause the database after a week. Requires a same-origin routing adaptation. Use only disposable test accounts. |
| Proposed private pilot | [DigitalOcean Basic Droplet](https://www.digitalocean.com/pricing/droplets) with 2 GiB, one vCPU plus [Supabase Pro](https://supabase.com/pricing) | $12 + starting $25 = about $37 before extras | The VM fits the Compose topology. Build elsewhere. One host is a failure point. CPU-bound scheduling, memory, connections and patching need active monitoring. |
| More compute headroom | The same provider's 2 GiB, two-vCPU Droplet and Pro | $18 + starting $25 = about $43 before extras | More CPU may help concurrent plans. A single machine remains vulnerable to downtime. Measure contention first. |

**Recommendation.** Use the local demo for the portfolio now. Before a
pilot, price a small host and managed database in an approved region.
Require a measured load test before committing to sizing. An operator must
confirm IPv4/IPv6 compatibility, SMTP, backups, security updates and a budget.
A public launch needs a separate availability and failover decision.

## Local dress rehearsal

Run from the repository root with Docker Engine in Linux container mode,
Compose v2 or newer and Python 3.11+. Use a local Docker context. The current
bridge uses `172.29.133.0/24`. Verify it is unused. The proxy owns `.2`,
the dynamic pool is the upper half, and the API trusts only that proxy IP.
If a subnet overlaps, change the subnet, pool, proxy IP and trust setting
together. Avoid concurrent rehearsals on one daemon.

```sh
docker build -f deploy/api.Dockerfile -t lifesync-api:phase13 .
docker build -f deploy/web.Dockerfile -t lifesync-web:phase13 .
python deploy/rehearse.py
```

Set `LIFESYNC_BROWSER_CHECK=1` after installing Chrome and running `npm ci`
in `apps/web` to include [browser hydration and navigation](../deploy/check-web.cjs).
Run the rehearsal with the default image tags or set both image references
to trusted builds. The [script](../deploy/rehearse.py) creates a unique
project, disposable PostgreSQL 17, short-lived local certificates and
fictional accounts. It binds to loopback, migrates twice, checks HTTPS
with the local CA, validates API responses and logs, restores a dump into
another database and removes only that project's resources. The browser
accepts the temporary certificate. Python verifies its chain independently.
The [overlay](../deploy/rehearsal.yaml) is exclusively for this local test.
Never include it in production.

## Candidate release after explicit approval

1. **Prepare the host.** Use a patched Docker host, a dedicated network,
   DNS pointing directly to the host and a firewall exposing only 80/443
   for the app. Restrict administrative access. No other proxy may supply
   trusted client headers without a separate review. Protect Docker access,
   certificate storage and log files. Do not mount the Docker socket.
2. **Configure PostgreSQL.** Use a dedicated PostgreSQL 17 database.
   Keep `lifesync`, `lifesync_web` and `lifesync_admin` outside the provider's
   exposed API schemas. Confirm permission to create the four service roles,
   grant membership, transfer schema ownership and force row-level security.
   Use [direct or session-mode connections](https://supabase.com/docs/guides/database/connecting-to-postgres).
   Test the actual provider's role grants and certificate names in staging.
   Never weaken role checks for compatibility. If a provider cannot meet
   them, stop and request review.
3. **Protect credentials.** Use [.env.example](../.env.example) as a list
   of names. Keep the filled file outside the checkout and synced folders,
   readable only by the operator. Prefer managed secret injection. Set
   `LIFESYNC_ORIGIN` to the exact HTTPS origin without a trailing slash,
   configure Supabase email OTP, and create a Fernet session key using the
   [backend instructions](API.md). Mount the provider's public CA using
   `LIFESYNC_DB_CA`. In both DSNs supply a DNS hostname, percent-encoded
   credentials and `sslmode=verify-full&sslrootcert=/run/db-ca.crt`.
   [PostgreSQL verification](https://www.postgresql.org/docs/17/libpq-ssl.html)
   checks the certificate chain and name. Avoid printing expanded Compose
   configuration, DSNs or authentication tokens.
4. **Migrate separately.** Back up first. Use an administrator DSN injected
   only into a one-off process. The same [image](../deploy/api.Dockerfile)
   has a separate migration command. On an approved Linux host with the
   approved digest in `LIFESYNC_API_IMAGE`, the CA path set and a short-lived
   `MIGRATION_DSN` supplied by the operator, run the following in a private
   shell with tracing disabled. Use a separate migration shell. Supply
   these variables privately and close the shell after the job. Confirm
   the database CA path is accessible to UID 10001.

```sh
set -e
LIFESYNC_DATABASE_URL="${MIGRATION_DSN:?Missing migration connection}" docker run --rm \
  --mount "type=bind,src=$LIFESYNC_DB_CA,dst=/run/db-ca.crt,readonly" \
  --env LIFESYNC_DATABASE_URL "$LIFESYNC_API_IMAGE" migrate
unset MIGRATION_DSN
```

   [The runner](../db/database.py) serializes migrations, checks history
   and applies 001–010 atomically. Never rewrite applied files. Run the
   [runtime role SQL](../deploy/runtime-role.sql) once on a fresh installation,
   then use `\password lifesync_runtime` in a private TLS psql session or
   the provider's private password tool. Never reuse that role for training,
   migrations or recovery. Confirm `ls_api` is its only service membership.
   Budget database connections across replicas, probes and private jobs.
5. **Start a reviewed build.** Set `LIFESYNC_DATABASE_URL` to the restricted
   login in the runtime environment. Keep the migration DSN absent. Use
   digest references for both images. Check shell variables for overrides
   since they can take precedence over a Compose env file.

```sh
set -e
python -m deploy.preflight --env-file "$RUNTIME_ENV"
docker compose --env-file "$RUNTIME_ENV" -f compose.yaml pull
docker compose --env-file "$RUNTIME_ENV" -f compose.yaml up -d --no-build --wait --wait-timeout 150
docker compose --env-file "$RUNTIME_ENV" -f compose.yaml ps
```

   The [web image](../deploy/web.Dockerfile) builds the locked Next.js
   export and hashes inline bootstrap scripts for the content security
   policy. [Caddy](../deploy/Caddyfile) terminates TLS, serves static files
   and forwards `/api/v1/*`. Keep the certificates volume across restarts.
   Its [proxy defaults](https://caddyserver.com/docs/caddyfile/directives/reverse_proxy)
   handle forwarding headers. The API port stays private. Check public
   TLS, sign-in, logout, blocked cross-account reads, planner acceptance,
   timer review, static navigation and fallback on staging. Verify private
   docs and health URLs stay unreachable externally.

### CI and delivery

[The workflow](../.github/workflows/release.yml) checks Python, database,
API, browser and HTTPS paths, builds both images and rehearses them. It
does not download restricted studies. Run the separate [research checks](EDA.md)
against permitted local inputs when ML changes. GitHub-hosted runner minutes
and registry storage may cost money. Leave `LIFESYNC_CI` unset until approved.
Setting that repository variable to `enabled` enables automatic jobs on main
and pull requests targeting main. Manual verification uses
[workflow dispatch](https://docs.github.com/en/actions/how-tos/write-workflows/choose-when-workflows-run/trigger-a-workflow).
Only an explicit dispatch on main with `publish` selected can
[push images](https://docs.github.com/en/actions/tutorials/publish-packages/publish-docker-images).
Check package visibility and permissions first. Record both GHCR digests with
the commit. Rollout is a separate operator action. No host credentials enter CI.

### Personal models

The API image contains scoring code. Research datasets, notebook outputs,
joblib models, model training packages and credentials stay outside the
image. Models travel as owner-bound `personal-v1` parameter records in
PostgreSQL. Keep numerical forecasts inactive until review. Follow
[the model lifecycle](ML_LIFECYCLE.md) for staging and rollback. No
training service, cron schedule or activation step runs at startup.

## Health and monitoring

The private `GET /health/live` reports process liveness. `GET /health/ready`
uses the restricted login and checks task, goal, goal step and session access
along with a migration 009 function.
It returns 503 without database details on failure. Neither probe creates a
session. Readiness is a compatibility test. Migration replay verifies the
full checksums. Docker marks failures unhealthy. Arrange an external alert
and explicit recovery because an unhealthy status alone does not restart a
running process.

The API emits JSON with a route template, method, status, duration and request
ID. Raw access logging is disabled. The release Compose file uses the
[local logging driver](https://docs.docker.com/engine/logging/drivers/local/)
with three 10 MB files per service. Limit operator access and retention.
For one bounded window run the command below with the same project settings.

```sh
docker compose --env-file "$RUNTIME_ENV" -f compose.yaml logs --since 5m --no-log-prefix api | python deploy/monitor.py
```

[The summary](../deploy/monitor.py) reports request count, 5xx count and
nearest-rank p95 including probes. Exit 1 flags a server error and 2 signals
no usable samples. Check readiness, connection pressure and recent changes
before restarting. Monitor public HTTPS, mail delivery, backup age, job lag,
model coverage, errors and drift independently. Provider alerts, retention,
on-call ownership and performance thresholds need staging evidence.

## Backups, recovery and rollback

- Before each migration, confirm a completed backup and practice a restore.
  For a pilot, propose daily encrypted backups, seven days of history and
  a separate protected deletion ledger. Agree acceptable data loss and
  recovery time before selecting a plan. Check [managed backup coverage](https://supabase.com/docs/guides/platform/backups)
  and whether point-in-time recovery is required. Do not store dumps in
  Git, the workspace or synced storage.
- On failure, stop writes and jobs, record the cutover time, preserve the
  old database and restore into an isolated replacement. For a dedicated
  self-managed database, pre-create the reviewed roles, then use PostgreSQL
  17 `pg_dump -Fc` and `pg_restore --exit-on-error` with private service
  configuration and an encrypted destination. The local rehearsal uses
  the same cluster, so it does not test role recreation or provider recovery.
- Revoke provider sessions and clear restored `lifesync_web.sessions`.
  Reapply account deletions, model withdrawals and expired retention since
  the snapshot. Reconcile provider identities. Disable any incompatible
  model. Verify migration hashes, counts, relationships, two-account
  isolation and synthetic sign-in before repointing the runtime. Record
  observed loss and elapsed time. Resume traffic only after review.
- For application regressions switch back to both prior image digests
  if schema-compatible. Otherwise use a forward repair or a reviewed restore.
  Keep model recovery independent. Do not roll back consent or deletion
  decisions with an old build. No live recovery drill has occurred.
