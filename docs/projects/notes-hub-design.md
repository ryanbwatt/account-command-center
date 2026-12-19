# Notes Hub — Design Note

**Status:** Built (`/account-brief` aggregator + per-account folder layer + `/granola-sync`).

## Goal

One place to retrieve everything said and written about an account, across every tool, so
nothing is lost. Salesforce stays the source of truth; the hub is *working memory* on top of it.

## Sources

| Source | Role | Access |
|---|---|---|
| Salesforce | Source of truth: accounts, opps, contacts, activity | `sf_*` (read + guardrailed write) |
| Gong | Call recordings, briefs, highlights | `gong_*`, via the Salesforce Gong sync when no direct API key is set |
| Granola | Notes for meetings Gong can't record | official Granola MCP |
| JIRA / Confluence | Tickets, reference docs | `jira_*`, `confluence_*` |
| Product KB | Product knowledge | `kb_*` |
| OneDrive | Trackers and filed account files (local sync) | `onedrive_*` + local filesystem |
| Mail | Email | apple-mail MCP to read, `scripts/stage_draft.sh` to draft |

Lookup order for call content is in `docs/call-notes.md`; tool details are in `docs/systems.md`.

## Decisions

- **Shape: hybrid.** `/account-brief` fans out across the live systems at query time (always
  fresh, no store to govern). Alongside it sits a **persistent per-account folder layer**,
  `{paths.accounts_root}/{SF account name}/`, with a fixed 7-folder template
  (`docs/account-folder-template.md`) for filed notes, contracts and reports.
- **Granola via its official MCP**, not the desktop app's local store (encrypted at rest, and
  scraping it is brittle). The MCP has no calendar surface and lists only the note owner as a
  participant, so notes are matched to accounts by title and content. Today's calendar comes
  from `scripts/todays_calendar.sh`.
- **File before it ages out.** On Granola's free plan the MCP shows only the last 30 days and no
  transcripts, so `/granola-sync` files each note into `<Account>/Notes/` and appends an index.
- **Account matching** uses meeting-title conventions (`{Vendor} x {Customer}` and similar),
  confirmed against Salesforce, with attendee domains as reinforcement.

## Profiles

A globally registered `account-hub` MCP is shared by every Claude Code launch that shares
`~/.claude`. claude.ai-hosted connectors ride the claude.ai login and generally don't appear
under a raw API-key launch, so keep hosted connectors in the subscription launch or use a
claude.ai login everywhere.

---
*No customer data in this file.*
