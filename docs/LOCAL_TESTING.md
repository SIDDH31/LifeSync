# LifeSync on your Windows computer

Use this setup for one person on a private PC. Open the **LifeSync** folder
containing [local.py](../local.py) in Antigravity IDE and open a terminal
in that folder. GitHub, a hosted Supabase project and a separate PostgreSQL
installation are unnecessary. The first build needs internet access to
download packages and images. Later starts reuse the local images.

## First use

### Study in Planify

Open [Planify](https://localhost:8443/recommendations/) after signing in.
Type a learning goal for any subject, choose **Study** and select one comparison.

- For daily learning goals, give one to seven consecutive ratings from
  0 (none achieved) to 4 (fully achieved), ending yesterday. If you missed
  a day, start after the gap.
- For tutor-marked work due seven days from today, give submission and
  on-time counts from the same course through yesterday. Leave out
  transferred credits and work you never submitted.

Select **Use for next message**, then send your message. Expand
**Why this study tip?** to see the source. The model offers a planning
strategy. You decide whether to use it. You can use this comparison
without the Qwen download. The demo has no study models.

The daily API reads a 3,314-byte JSON file. If the button is missing,
check the [export](../apps/api/study_weights.json) and rebuild. The
[verifier](../scripts/export_study.py) requires the original offline
research environment only when reproducing the export.

### Optional private planning model

If you install the optional model below, sign in to
[Planify](https://localhost:8443/recommendations/) and describe
your goal. Try a deadline like “in 4 days”, a budget like “45 minutes per
day” and a range like “6 pm to 8 pm”. Use **Plan** to revise the draft and
**Ask** to get help with a step. **New chat** discards the conversation.
Leaving the page also clears unsaved drafts.
Review the interpreted dates, budget, steps and timing before saving.
The demo only uses rules. For calendar bookings add real availability and
review the planner preview separately.

To reproduce the local setup, obtain
[Qwen2.5 1.5B Instruct Q4_K_M](https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct-GGUF/tree/91cad51170dc346986eccefdc2dd33a9da36ead9).
Check the file SHA-256 with `Get-FileHash` against
`6a1a2eb6d15622bf3c96857206351ba97e1af16c30d7a74ee38970e434e9407e`
before placing it at `%LOCALAPPDATA%\LifeSync\daily\coach\qwen.gguf`.
Run `python local.py rebuild`. The launcher enables the pinned CPU server
only when the file exists. To disable it, stop the stack before moving the
file out of that directory, then start again. Model files stay out of Git.

### Start the app

For an existing install, start Docker and the app, run `python local.py backup`,
then `python local.py rebuild` to pick up the Goals screen and migration 010.
Open [Goals](https://localhost:8443/goals/) after signing in.
A preview is unsaved until you
choose **Save goal and tasks**.

1. Have Python 3.11 or newer and Docker Desktop with Linux containers and
   Docker Compose v2 available. Run `python local.py start`. The launcher
   tries to start Docker Desktop if needed. Wait for the HTTPS address.
2. Once per Windows account and certificate, run `python local.py trust`
   if you choose to trust the generated localhost certificate. This adds the
   public, non-CA certificate to the current user's trusted store. No administrator
   prompt or machine-wide trust is required. If already trusted, skip this step.
3. Paste `https://localhost:8443/register/` directly into desktop Chrome.
   The ChatGPT in-app browser rejected the local certificate during testing.
   Use a consistent email-shaped identifier such as `student@example.com`.
   Select **Send code**. There is no delivery to an external inbox.
4. Run `python local.py code` privately in the terminal. Check the displayed
   address, enter the newest code in the browser and select **Verify code**.
   Keep codes out of chat, screenshots and recordings.
5. Complete onboarding. Check the time zone and working hours, add a task
   and refresh the page to confirm it remains. Commit it to today to track
   follow-through. Start focus when you actually begin and review the result
   when you finish. The [demo](https://localhost:8443/demo/dashboard/) is
   separate and loses sample edits on refresh.

## Every day

From the project folder run `python local.py start` and bookmark
[the dashboard](https://localhost:8443/dashboard/). If prompted,
[sign in](https://localhost:8443/login/) with the same address, send a
new code and run `python local.py code`. Sessions expire after 30 minutes
of inactivity or 12 hours total. Closing the IDE leaves Docker running.

If the sign-in page says **You’re already signed in**, choose **Open
Planify**. Only choose **Sign out and switch accounts** to change users.
If a sign-in attempt expires, send a fresh code and enter the newest one
in that same browser. Allow one minute between code requests per address.

| Command | What it does |
| --- | --- |
| `python local.py status` | Lists running services. The one-off provisioner exits after migrations. |
| `python local.py stop` | Stops this stack and keeps your information. Use `start` to resume. |
| `python local.py backup` | Saves both databases while the stack is running. Back up before updating. |
| `python local.py rebuild` | Rebuilds the web and API images after source changes, then starts the app. |
| `python local.py database` | Opens the local PostgreSQL administrator console with transactions read-only by default. Leave that safeguard enabled. |
| `python local.py untrust` | Removes the recorded certificate from your Windows account. |

For a database tour, enter `\dt lifesync.*` in the console, then
`SELECT count(*) FROM lifesync.tasks;` and `\q` to quit. PostgreSQL has
no published host port. Do not use the development seed on this database.

## Where the data lives

- [Daily Compose](../compose.daily.yaml) runs under `lifesync-daily`.
  Only HTTPS on `127.0.0.1:8443` is published. Use the hostname `localhost`
  so the browser checks the correct certificate and origin. Keep the
  service private. Never expose it through an IDE tunnel or port forwarding.
- The Docker volume `lifesync-daily-records` contains `lifesync` for app
  records and `identity` for local Supabase Auth. Stopping or replacing
  containers preserves the volume. Docker factory resets and removing
  volumes can destroy the only copy.
- `%LOCALAPPDATA%\LifeSync\daily` holds settings, private keys and
  backups outside the repository. Protect this directory and your Windows
  account. Anyone with Docker control can read local codes and records.
  The mailbox verifies access to this installation, not email ownership.
- The [auth templates](https://supabase.com/docs/guides/auth/auth-email-templates)
  deliver codes through [Mailpit](https://mailpit.axllent.org/docs/configuration/runtime-options/)
  inside Docker. No inbox port is published. Mail is temporary. Request
  a fresh code after restarting.
- The planner, tasks, habits, check-ins and reports use the real API.
  Personal forecasts require consent, sufficient history and an approved
  model. No weekly training job is scheduled. Rules remain available
  without forecasts. See [how the model lifecycle works](ML_LIFECYCLE.md).

## Backup and recovery

Pause edits and sign-ins before a backup. The two PostgreSQL dumps run
in sequence. Each timestamped folder under `daily\backups` should contain
`identity.dump` and `lifesync.dump`. Wait for the readable catalogs message.
Web session rows are excluded. Treat both dumps as sensitive, unencrypted
data. Keep a separate encrypted copy of the pair and the corresponding
settings. Git does not back up any of this. Backups are manual and old
copies must be retired manually, including after a deletion.

For recovery, preserve the original volume. On an isolated matching
PostgreSQL 17 cluster with the same roles, use `pg_restore --exit-on-error`
for each archive into a separate empty database. Check migrations, user
IDs, task counts and the absence of web sessions before switching over.
Reconcile deletions and invalidate outstanding authentication tokens.
The automated test below checks the two restores on the same test cluster.
An automated migration to another PC and full machine-loss recovery
remain unverified. Never import an untrusted archive.

## Troubleshooting

- **No code** — click **Send code** first and wait a few seconds. Check
  the address. Codes expire after ten minutes. Allow at least a minute
  before resending. Use registration once and login thereafter.
- **Connection refused** — run `python local.py status`, start Docker
  Desktop in Linux mode and run `python local.py start`. Reserve port
  8443 and subnet `172.29.134.0/24`. Use this launcher, since plain
  `docker compose up` selects the release configuration.
- **Certificate warning** — if a link opens inside ChatGPT and shows
  `ERR_CERT_AUTHORITY_INVALID`, close that tab. Open desktop Chrome
  and paste `https://localhost:8443/register/` or `https://localhost:8443/login/`.
  If Chrome also warns, stop and check the hostname, date and certificate
  trust for your Windows account. Do not bypass browser warnings.
  The launcher renews the leaf near its annual expiry
  on startup. After a renewal, remove the previous trust with `untrust`,
  trust the new LifeSync certificate with `trust` and reopen the browser.
- **Settings and volume do not match** — check the Docker context and
  Windows account. Restore the missing item before starting. Never delete
  the remaining copy to get past this check.
- **Testing code changes** — use `python local.py rebuild` first if images
  are stale. For an isolated browser test install Node 24, Chrome and run
  `npm.cmd ci --prefix apps/web` once. Then run `python local.py check`.
  It uses port 18443, subnet `172.29.135.0/24` and a temporary project,
  registers a fictional user, recreates containers, verifies a saved task
  and focus review, tests backups and removes its own test volume.
  To also test Planify with the installed model, set
  `$env:LS_TEST_CHAT = "1"` in PowerShell before the check. This uses
  a read-only mount of just the weights during the second sign-in,
  asks for a plan and a follow-up, then opens the editor. Clear the flag
  with `Remove-Item Env:LS_TEST_CHAT` afterward.
  On a slow CPU the model may take several minutes to become ready.
  Startup allows up to six minutes with the model enabled.
  This is separate from the [release rehearsal](DEPLOYMENT.md).
