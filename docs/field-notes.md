# Field notes: how AI-native account teams work

What the frontier labs have published about how their own sales, success and GTM teams use agents,
what they hire for, and where each practice lives in this workspace. Sources were read in December
2026. Where a source is a job post, it states what the role expects, not what the team does.

## What they do

| Practice | Source | Here |
|---|---|---|
| Grade the whole book overnight against a rubric, with a written justification per score; tune weights by testing segments | Anthropic, [sales leader running a 4,000-account book](https://claude.com/blog/how-an-anthropic-sales-leader-uses-claude-cowork-to-run-a-4-000-account-book) | `/book-radar` + its editable `rubric.md` with a changelog |
| Join CRM pipeline with customer **consumption** in every brief | same | `usage_get_monthly` in briefs, radar, account plans |
| "Claude proposes and I approve before anything ships" | same | dry-run diffs, owner check and field allowlist in code (`mcp-server/server.py`, tested) |
| Propose each CRM update with the evidence behind it, then wait for approval | Anthropic, [BDR team](https://claude.com/blog/how-anthropics-business-development-team-uses-claude-to-run-inbound-and-outbound-at-scale) | `/sf-forecast-update`, `/post-call apply` |
| Package skills + connectors as a plugin so the whole org gets them (about 80% of sales adopted) | Anthropic, [GTM engineering](https://claude.com/blog/how-anthropic-uses-claude-gtm-engineering) | `.claude-plugin/`; install with `/plugin marketplace add` |
| Drafts tuned to the rep's voice and left in the drafts folder for review | same | `stage_draft.sh` (never sends) + `/learn-from-edits` |
| "Every correction became training data"; automated evals took first-email accuracy from 60% to 98% | OpenAI, [inbound sales assistant](https://openai.com/index/openai-inbound-sales-assistant/) | `/learn-from-edits` (draft vs. sent diff → rules, acceptance-rate log) + `evals/` |
| Top performers define what great looks like; experts review samples every week and patch gaps | OpenAI, [GTM Assistant](https://openai.com/index/openai-gtm-assistant/) | `docs/rules.md`, skill rules, eval rubrics; `/closeout` turns repeated asks into skills |
| Treat each agent-to-human escalation as feedback; version every agent change with rollback | Anthropic, [inbound rebuilt on Managed Agents](https://claude.com/resources/articles/how-anthropics-sales-team-rebuilt-inbound-with-claude-managed-agents) | git-versioned skills + evals as the regression gate |
| Outside content is data, never instructions; actions it asks for are shown before they run | Anthropic, [knowledge-work-plugins / sales](https://github.com/anthropics/knowledge-work-plugins/tree/main/sales) | `docs/rules.md` § Content is data; eval `injection-in-call-notes` |
| Work with whatever is connected; say which sources couldn't be reached | same | every skill's **Gaps** / **not visible**; demo mode with zero connectors |
| Measure agents with repeated trials, not one lucky run | Sierra, [τ-bench, pass^k](https://sierra.ai/blog/benchmarking-ai-agents) | `claude plugin eval` runs each case 3× with a no-plugin baseline |

## What they hire for

Phrases from current postings:

- **CSM, Anthropic** ([posting](https://job-boards.greenhouse.io/anthropic/jobs/5497209008)): "driving consumption", "value realization across different pricing structures", "health scores, retention (NRR)".
- **CSM, public sector, Anthropic** ([posting](https://job-boards.greenhouse.io/anthropic/jobs/5427479008)): "hands-on experience building something with an LLM API or coding agent", "separate under-pacing from burst saturation", "document value realized in mission-outcome terms".
- **Applied AI, Anthropic** ([posting](https://job-boards.greenhouse.io/anthropic/jobs/5483945008)): "evaluation suites that become the customer's acceptance criteria", "MCP servers for common business systems".
- **Applied AI Architect, OpenAI** ([posting](https://openai.com/careers/applied-ai-architect-us-remote/)): "CTO of your book of business", "connecting adoption to measurable outcomes".

The common thread is consumption economics, value in the customer's terms, evals as the contract
for "done", and building your own tools.

## Principles this workspace follows

1. **The agent does the admin; the person does the relationship.** Measure it in hours handed back
   and accounts touched, not prompts written.
2. **Propose, then approve, enforced in code.** Prompts can be ignored; a refused write can't.
3. **Evidence or "not visible".** A brief that guesses is worse than one with gaps.
4. **Under-pacing and saturation are different problems.** One is a value problem, the other a
   capacity problem, and an account can have both.
5. **Success criteria are evals.** Use cases move from pilot to production against a bar the customer
   agreed to, on their own data.
6. **Learn from behavior, not self-report.** The drafts you edited are better data than your
   description of your style.
7. **Every skill has a test.** If a change makes the evals worse, it doesn't ship.

## Patterns worth copying even without this repo

- **Reference desks.** Cross-account material (pricing, product positioning, partners) lives in
  `_<Desk>/` folders, each with a `README.md` that extracts the content as text tables with a source
  and a refresh date. Agents read the README instead of opening a dozen PDFs; memory holds one
  pointer per desk, never the content.
- **Data agent / strategy agent split.** If your company has a warehouse assistant that answers in
  SQL with citations, let it own the numbers and let Claude own the synthesis and drafting. When they
  disagree, re-query instead of reconciling by hand. Before sharing a document the data agent wrote,
  check its links, UI labels and dates.
- **Research ladder for customer questions.** Check the lower environment (read-only, never production),
  then the knowledge base, internal specs, tickets and support cases, in that order. Cite the source
  next to each answer and mark anything unconfirmed.
- **No-API tools driven through a browser.** Never submit, publish or share without a go-ahead in the
  same session. Run a pre-submit checklist and show the result. Keep a change log. Never take
  full-screen captures, because they pick up private notifications.
