# Mapize website on n8n (optional)

A small hosted website for people who do not use Claude Code: log in, enter your own AI provider key, paste text, pick a metric, get the map. It is one n8n workflow; there is nothing else to deploy.

## Install

1. Generate the workflow (or use the ready file `mapize.workflow.json` from the release):
   `python3 n8n/build_workflow.py --out n8n/mapize.workflow.json`
   Optional: `--invite-code SECRET` to require an invite code at sign-up.
2. In n8n: **Workflows -> Import from file**, choose `mapize.workflow.json`.
3. **Publish** the workflow. Two public URLs appear:
   - `https://YOUR-N8N/webhook/mapize` the website
   - `https://YOUR-N8N/webhook/mapize-api` the API used by the website
4. Open the website URL. Create an account, choose a provider, paste a key.

Requirements: n8n 2.x reachable over HTTPS (the website asks for logins and API keys). No credentials, environment variables or extra nodes are needed. It uses the built-in Webhook, Crypto, Code, IF, HTTP Request and Respond to Webhook nodes.

## How it works

`Webhook API -> Random token -> Random salt -> Dispatch -> (LLM request? -> Call LLM -> Finish) -> Respond`

- **Accounts** live in the workflow's static data. The browser stretches the password with PBKDF2 (210,000 rounds) before sending; the server stores only a salted SHA-256 of that result. Sessions are random tokens that last 12 hours. 5 wrong passwords lock an account for 15 minutes; sign-ups are limited per address.
- **Providers**: Google Gemini, Groq, OpenRouter, Mistral, OpenAI, Anthropic. The list is fixed in the workflow; users cannot point it at other URLs.
- **Two steps**: `propose` (can this be mapped, and 2-3 metric options) then `build` (the rows). The answer is validated strictly. A "reported" number that does not appear in the user's text is flagged as low confidence instead of being trusted.
- The map is rendered in the browser from the same renderer as the Claude plugin.

## Privacy, honestly

- The workflow does not save API keys. But n8n keeps a technical record of each execution request for a short time (marked deleted at once, removed after about an hour by default, `EXECUTIONS_DATA_HARD_DELETE_BUFFER`). During that time the key is in the n8n database. Deleted database pages can also linger until overwritten. If that is not acceptable for your users, run n8n with `EXECUTIONS_DATA_SAVE_ON_SUCCESS=none` and `EXECUTIONS_DATA_SAVE_ON_ERROR=none`, or add client-side encryption (a planned improvement).
- Account data (email, salted hash) is stored in n8n's database. There is no email verification and no password reset in v0.1.

## Limits (v0.1)

- Works only from pasted text or small text files. It does not browse the web.
- Local models (Ollama) are not supported by this server-side version; use the Claude plugin or the script for that.
- Accounts cannot be reset or deleted from the website; an n8n admin can edit the workflow's static data.

## Tests

`node tests/logic.test.js` tests the workflow's Code nodes without n8n (signup, login, lockout, validation, provider requests, answer parsing, SHA-256 against Node).
