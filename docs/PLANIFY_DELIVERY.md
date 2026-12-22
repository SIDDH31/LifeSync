# Planify worldwide · Phase 14.3

**Feasibility review · 20 December 2026.** No provider selected, no public
deployment, no paid resources and no change to where chat data goes.

**Hosted update · 22 December 2026.** The [pilot](DEPLOYMENT.md#free-hosted-pilot)
now follows the device-first approach below. The earlier measurements and
recommendations describe the December 20 build. Test the current release
separately before drawing conclusions about model availability or latency.

## Recommendation

Offer an account-free planning demo first, after publication approval.
It can turn a goal into editable steps without a large download. Keep
Qwen available to people running the private Docker edition. For a later
signed-in pilot, reuse a ready device model where available and keep a
useful rules path on every device. Defer hosted AI to a separate decision
about cost limits and processing users' text.

The owner can avoid inference charges by doing the work on the device.
A reliable worldwide service with accounts also needs hosting, database
capacity, mail, monitoring and recovery. A free tier cannot guarantee
those at arbitrary scale. An account-free demo loses its work on reload.
It should say so and should avoid directing visitors to nonfunctional
sign-in routes. Publishing the current export unchanged would leave those
links visible.

## What runs today

| Path | Execution and limits |
| --- | --- |
| [Planify demo](../apps/web/src/components/coach.tsx) | Browser rules and fictional workspace. No AI question answering, saved account or real calendar booking. |
| [Goals](../apps/web/src/lib/local-coach.ts) | Supports an already available browser model for drafting. No automatic installation. This adapter does not power Planify chat today. |
| [Daily Planify](../apps/api/coach.py) | Authenticated API and local Qwen server. One generation at a time per API process. A busy or absent model allows rule drafting. Network or sign-in failure prompts a retry. |
| [Study](MODEL_CARDS.md) | The daily API uses a small read-only export to compare one voluntary attachment. It can suggest a strategy without Qwen. General chat requires a language model. |
| Saved work | Tasks, accounts and confirmed bookings use the existing API and PostgreSQL. The optimizer checks actual availability separately. Chat is transient. |

The local server and its terminal mailbox are unsuitable for exposing to
other users. Keep the [private setup](LOCAL_TESTING.md) bound to loopback.
The [release guide](DEPLOYMENT.md) covers the separate HTTPS topology.

## Measured footprint

Measurements from a local test installation. File sizes use decimal units.

| Item | Bytes | Meaning |
| --- | ---: | --- |
| Qwen GGUF | 1,117,320,736 | One file on the local inference host. Excludes runtime, containers, memory and storage for user data. |
| Study model export | 3,314 | Shared coefficients and aggregate comparisons, held by the API. |
| Static export | 3,964,319 | 185 files under apps/web/out. Includes multiple routes. |
| 390 px demo | 310,083 encoded, 827,893 decoded | 20 same-origin timing entries on a fresh load. |
| 1440 px demo | 333,485 encoded, 887,397 decoded | 53 entries. The request set varies by viewport. |

Two runs agreed in Chrome 159.0.8154.107. Both profiles reported Prompt
API availability as unavailable. Each test disconnected the network after
loading, created a rule-based draft and opened the editor. No external,
API or model file requests were observed by the page guard. This is a
desktop viewport test, with no claim about physical phones or offline
reload. Body bytes exclude headers, protocol overhead and browser storage.
The static export is measured separately from the running Docker site.

Reproduce from the repository root with the trusted daily site running,
Chrome and the existing web test dependencies installed.

```powershell
node deploy/check-planify.cjs
(Get-Item "$env:LOCALAPPDATA\LifeSync\daily\coach\qwen.gguf").Length
(Get-Item apps/api/study_weights.json).Length
Get-ChildItem apps/web/out -Recurse -File | Measure-Object Length -Sum
```

For scale, 1,000 complete copies of the Qwen file would transfer about
1.12 TB. The same number of uncached desktop demo loads at the observed
size would transfer about 333 MB of response bodies. These are arithmetic
scenarios. The current web client does not download Qwen.

## Alternatives and constraints

| Approach | Cost and storage | Assessment |
| --- | --- | --- |
| Browser rules | No hosted inference, no weights | Broadest reach. Limited English date and goal patterns. Open-ended questions need another path. |
| Existing browser AI | No owner inference bill. Device storage and compute required | Optional enhancement. [Chrome's Prompt API](https://developer.chrome.com/docs/ai/prompt-api) specifies 22 GB free disk space for eligibility, distinct from actual model size. Its [device guidance](https://developer.chrome.com/docs/ai/get-started) rules out assuming foundation model support on mobile. |
| Distribute a separate model to browsers | Bandwidth, memory and battery costs shift to devices | Avoid for the default experience. Even a cached model can require repeat downloads after eviction. |
| Self-host Qwen | Operator supplies compute and uptime | Keep for private use. Current concurrency and local observations cannot establish global capacity. |
| Hosted free model quota | Minimal device storage. Sends text to another operator | Possible opt-in pilot only. No automatic provider fallback. Results, schemas and languages would need independent testing. |

As an illustration, [Cloudflare Workers AI pricing](https://developers.cloudflare.com/workers-ai/platform/pricing/)
lists 10,000 Neurons daily on Free. For its Llama 3.2 1B Instruct listing,
the estimate per request is (2,457 × input tokens + 18,252 × output
tokens) / 1,000,000. With 500 input and 200 output tokens, the arithmetic
ceiling is 2,049 requests per day across everyone. At 1,500 and 650 it
is 643. These examples omit retries and other limits. They measure
neither Planify traffic nor model quality. Free quota exhaustion causes
failures. No provider was contacted with a user's goal.

For an approved disposable pilot only, [Render Free](https://render.com/docs/free)
lists 750 instance hours per workspace per month and idle spin-down after
15 minutes. [Supabase Free](https://supabase.com/pricing) lists 500 MB
database space, 5 GB egress and pausing after a week of inactivity.
[Supabase Auth mail](https://supabase.com/docs/guides/auth/auth-smtp)
requires custom SMTP for addresses outside the project team. Public
registration therefore needs a delivery plan. Check quotas, supported
regions, terms and billing controls again before signing up.

## Proposed implementation after approval

1. Keep the static client and existing API. For a public demo, isolate
   sample routes, review sample-only copy and exclude local sign-in
   instructions. Verify the hosting policy and asset paths before publishing.
2. For device AI, check capability with the requested language and task
   options. Run only if already available. Validate structured plans,
   cap output and destroy sessions on reset. Keep Ask visibly unavailable
   when no model can answer. Do not silently send prompts elsewhere.
3. Preserve local time zones, explicit deadlines, reviewed task saves and
   scheduler checks. Confirm ambiguous dates. Test daylight-saving changes,
   language support and right-to-left layout before claiming global support.
4. For any hosted pilot, approve the region, authentication, outbound
   email, retention, deletion, restore procedure and spending ceiling.
   Keep Study opt-in. A device-only prompt still leaves the device
   when the user deliberately saves a plan to a hosted account.
5. Before release measure cold and warm loads, latency and errors on real
   phones and desktops. Exercise missing APIs, revoked permission, quota
   exhaustion, weak networks and interrupted sign-in. Confirm network
   destinations and no unexpected downloads. Roll back an AI path by
   disabling it and checking drafting, review and existing saved work.

**Decision pending.** Approve a sample-only public demo first, or prioritize
a hosted account pilot with an explicit budget and privacy review. The
frontend redesign remains a separate phase.
