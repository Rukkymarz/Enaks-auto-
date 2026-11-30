# AGENTS.md — rules for any AI agent (OpenCode, Claude, Codex) working on this repo

This repo is the source of truth for the n8n automations of Express Cleaning Consult and
Enaks Auto & Transport. n8n runs on the owner's Windows PC and is served at
https://n8n.expresscleaningconsult.com (Cloudflare Tunnel "express-n8n").

## How changes reach n8n
1. Edit workflow JSON in `workflows/` (SOC-* workflows are GENERATED: edit `social/build_workflows.py`,
   then run `python social/build_workflows.py`).
2. Run the audit: `python tools/n8n_audit.py workflows` — it must end with `0 blocked`.
3. Commit on a branch, open a PR, squash-merge to `main`.
4. n8n re-imports from GitHub at every start (`Documents\Start-n8n-Live.cmd`), or run
   `Documents\Import-Workflows.cmd`. Imports switch workflows OFF; re-publish SOC-12 after.

## Never
- Put API keys, passwords, tokens or credential IDs in any file in this repo. Credentials are
  referenced by NAME only; local IDs live in `Documents\n8n-credential-ids.json` (not in git).
- Activate a publishing workflow (SOC-07) or set `auto_publish=true` without the owner's OK.
- Invent prices, reviews, certifications or services. Only `services_confirmed` in `soc_config`.
- Use the Yahoo SMTP credential for business email. Business email = "Social email (SMTP)" (Resend,
  sender alerts@expresscleaningconsult.com).

## Key facts
- AI for workflows: credential "OpenAI account" -> FreeLLMAPI at http://127.0.0.1:31415/v1, model `auto`.
- Database: Supabase project cnlvbusjqwepotvlqcgx, tables `soc_*`, accessed via credential
  "Social DB (Supabase)" (service role, RPC functions in `social/schema.sql`).
- Approvals: SOC-06 emails expressconsulting92@gmail.com and waits for Approve / Revise / Reject.
- Error monitor: SOC-12 must stay published (it catches failures of every SOC workflow).
- `cloud/` holds the always-on server kit (Oracle/any Ubuntu VM) for when n8n moves off the PC.
