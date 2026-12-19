# Account Command Center

Claude Code workspace for an enterprise CSM or account manager. Claude runs the admin across CRM,
call notes, tickets and usage data; the user spends the time on customers. This file is checked in
and portable. Machine-local values (identity, paths, hostnames, CRM field names, account lists) live
in `config.local.json` (gitignored); `config.example.json` documents every key.

@docs/rules.md

## Session start

A SessionStart hook runs `scripts/bootstrap.sh`. Act on every `MISSING` / `WARN` / `CONFIG_MISSING`
line before starting work. With no `config.local.json` the hub runs in **demo mode** against the
fictional book in `demo/book.json`: say so the first time you report data, and never present demo
numbers as real.

## Skills, by job

| Job | Skills |
|---|---|
| Sense the book | `/book-radar` (weighted risk/expansion scan, `rubric.md`), `/account-audit` (contract commits vs. metered usage) |
| Know one account | `/account-brief` (`--prep` for a call), `/account-plan` (use-case adoption map, success criteria, next moves) |
| Prove value | `/value-id` (realized ROI deck), `/value-story` (quarterly stabilize/compete/grow), `/business-review` (QBR/EBR) |
| Keep the CRM true | `/sf-forecast-update`, `/weekly-forecast`, `/account-forecast` |
| Follow through | `/post-call`, `/kickoff`, `/closeout`, `/customer-product-updates`, `/pulse-tip`, `/account-tracker-update`, `/granola-sync`, `/morning-brief` |
| Get better | `/learn-from-edits` (draft vs. sent → writing rules + acceptance rate) |

## Tool routing

Use the `account-hub` MCP tools for data access; never compose raw API calls.

| Prefix | System | Notes |
|---|---|---|
| `sf_*`, `quotes_get` | Salesforce | Reads, plus guarded opportunity writes (owner check, allowlist, dry run) |
| `usage_get_monthly` | Usage feed | Metered usage by month; `available: false` means not visible |
| `gong_*` | Gong | Calls, briefs, highlights (REST API, or the Salesforce Gong sync) |
| `jira_*`, `confluence_*` | Atlassian | Tickets and reference pages |
| `onedrive_*` | Local OneDrive/SharePoint sync | List, search, read `.xlsx` |
| `kb_*` | Vendor knowledge base | Slug search + matched lines (`kb_base_url`) |

Email drafts go through `scripts/stage_draft.sh` (draft-only, never sends). Granola notes come from
Granola's hosted MCP. See `docs/systems.md` for the full map and `docs/call-notes.md` for lookup order.

Default to the `onedrive_*` tools under `paths.accounts_root`. Read or Bash there directly only when
the user asks for a specific file the tools can't read, or a rename/move is needed. Standing exception:
`scripts/pull_contracts.py` writes `<accounts_root>/*/Contracts/`, and `/account-audit` writes its
workbook to `<accounts_root>/*/Commercial/`.

## Scheduled jobs (optional, off by default)

`scripts/run_draft_job.sh <job>` runs a skill headless with a read-only tool allowlist; CRM writes
and sends are denied. Jobs: `book-radar`, `post-call`, `pulse-tip`, `product-updates`,
`account-tracker-update`, `granola-sync`. Their only external effect is saving drafts with
`scripts/stage_draft.sh new` (or the one file the job names). `scripts/run_morning_brief.sh` may
email **only** `user_email`, once per weekday; that is the single sanctioned send. Schedules are
launchd plists in `scripts/launchd/`; install only the ones you want.

## Outputs

- Decks: `.pptx` plus a notes-free PDF, saved with the account name and date. Brand comes from
  `paths.brand_dir` and `brand` in config; none ships here.
- Per-account work: `issues/{account}/` (gitignored). Report the saved path.
- Confluence only for a new shared reference doc, after approval.

## Guardrails: never without explicit approval

1. Send email or chat (sole exception: the morning-brief self-send to `user_email`)
2. Write to any record the user doesn't own, or bulk-update records
3. Share customer data outside this workspace
4. Commit credentials, tokens or customer-identifiable data
5. Push to the main branch; changes go through pull requests
