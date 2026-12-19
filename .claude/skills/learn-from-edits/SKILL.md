---
name: learn-from-edits
description: Close the loop on drafting. Diffs every email draft Claude staged against what the user actually sent, turns the recurring edits into numbered writing rules in the lessons file every drafting skill reads, and logs the acceptance rate (share sent as-is) so improvement is measurable. Use for "/learn-from-edits", "learn from my edits", "what did I change in your drafts", "update my writing rules", or before a batch of drafting.
---

# /learn-from-edits

Drafting skills get better only if they learn from what the user changed. A preference the user
states once is a guess. An edit made five times is a rule. This skill reads the edits, not the
self-report.

Inputs: `scripts/draft_diff.py` and `paths.draft_lessons_file` in `config.local.json`. If
`paths.sent_mail` isn't set, say so and stop.

## Steps

1. Run `python3 -I scripts/draft_diff.py` (since last run). Pass a day count to look further back.
   The output has a block per draft (similarity ratio + word-level `-`/`+` edits) and a
   `SUMMARY` line with the acceptance rate.
2. Read the lessons file. Start it from `docs/draft-lessons.template.md` if it doesn't exist.
3. Group the edits into patterns. A pattern needs **2+ independent drafts** showing the same
   change, or one edit the user explicitly confirms. Typical patterns:
   - deferrals replaced by an answer ("I'll confirm by Wednesday" → the answer)
   - generic offers replaced by a dated next step ("happy to walk through" → "agenda by Jan 3")
   - ranges collapsed to one number
   - openers cut, warmth moved to the close
   - internal detail removed from customer mail
   - recipients added
4. Propose each new rule as one line plus a short before → after example. **Abstract the example**:
   no customer names, people, amounts or dates from the real mail. Mark rules that conflict with
   an existing rule and propose a merged wording.
5. Show the proposed rules and the acceptance line. **Wait for approval.** Then append the approved
   rules (numbered, dated) and the acceptance line to the lessons file's `## Acceptance log`.
6. Drafts with ratio < .4 are usually unsent or fully rewritten. List them so the user can say
   which. A draft that was never sent can be a signal too (wrong ask, wrong time).

## Where the rules are used

Every drafting skill (`/post-call`, `/customer-product-updates`, `/closeout`, `/kickoff`) reads
`paths.draft_lessons_file` before writing. The lessons file outranks generic style guidance.

## Rules

- The diff output contains real customer mail. Don't copy it anywhere except the user's terminal.
  Never commit it.
- One rule per pattern. Prune or merge rules once the file passes about 25. The file is loaded
  into every drafting run, so it has to stay short.
