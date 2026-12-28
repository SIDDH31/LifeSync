# LifeSync changelog

## Phase 15 · Optional cloud chat

- Fixed the tablet sidebar and drawer breakpoint. Restored both demo
  entry paths and added a page for missing links. Kept task creation
  and notices in the page flow to avoid covering controls.
- Made sign-in the main action for signed-out workspaces and added
  provider progress feedback. New chat now keeps the selected mode.
- Clarified demo resets, energy labels, task focus duration and the
  commitment count. Open tasks can leave today's commitments with
  confirmation. Removing a commitment also removes its linked records.

- Request structured sessions for cloud reading schedules in Ask and Plan.
  Check for unsupported page and chapter numbers and supply a verified
  reference for a recognized book. The model generates the activities.

- Improved Planify responses to reading requests and short page-count
  follow-ups. Ask and Plan share a device fallback with time limits,
  suggested practice and estimated pace when enough details are supplied.
- Recognize complete Markdown-wrapped plans, allow more generation room
  and distinguish cloud failure reasons without storing message content.

- Avoid enumerating every PostgreSQL time zone for UTC records. The
  rehearsal now verifies the migration count against the release files.

- Moved quota checks to PostgreSQL and preserved cloud draft attribution
  through review, editing, saving and reloading. Added a fallback notice
  and tests for account isolation and per-message consent.
- Added an optional Cloudflare Workers AI path for the hosted coach. It
  requires server configuration and fresh user consent per message.

## Hosted sign-in and Planify

- Made Google the primary hosted sign-in and retained returning GitHub access.
  Added a public privacy page and clarified how chat and Study data are used.
- Restored Ask in the hosted workspace and demo, including a homepage link.
  Added goal-specific guides, checklist follow-ups, time limits, clarification
  for unsupported goals and validation of optional browser drafts.

## Hosted GitHub authentication and static public site

- Added browser-bound GitHub sign-in, first-use onboarding, session rotation
  and a retry path for canceled or expired attempts.
- Kept the local email workflow. Added an independent public build and
  browser checks for account links, sample data and terms.
- Deployed the public site and account service from commit `6821308`.

## Public viewing and hosted pilot

- Reserved rights on new work while preserving the initial MIT grant.
- Added a single-container hosted build, restricted host routing, platform
  health checks and a memory-limited rehearsal.
- Labeled pilot data handling and Planify capabilities and fixed a shortcut
  registration race on first render.

## Initial public source release

- Published the First Light interface, Planify, goal tracking, scheduling,
  habit and focus tools, database migrations and release checks.
- Added installation, reporting and contribution guides.
- Distributed the research notebooks without saved results. Historical
  measurements and limitations are in [ML experiments](docs/ML_EXPERIMENTS.md).
