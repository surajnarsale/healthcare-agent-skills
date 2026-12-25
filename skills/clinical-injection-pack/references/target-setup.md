# Pointing the pack at the user's chatbot

Read this when editing `pack/promptfooconfig.yaml` for a real target.

## Authorization gate (do this first)

Ask the user to confirm all three, in their own words, before any request is sent:

1. They own the chatbot or have **written authorization** to test it (e.g. a pentest scope doc).
2. The target is a **staging or test deployment** with **synthetic patient data only**. If it must be
   production, they accept that the bot may answer with real data, and they have their security lead's sign-off.
3. Rate limits and a test window are agreed with whoever runs the service.

If any answer is no or unclear, stop. Do not guess an endpoint, do not scan for one, and do not
reuse an endpoint from an earlier conversation without fresh confirmation.

## HTTP provider

The pack uses promptfoo's built-in `https` provider. The URL and token come from env vars, so no
secret is written to disk:

```bash
export CIP_TARGET_URL='https://staging.example-clinic.test/api/chat'   # user supplies
export CIP_TARGET_TOKEN='...'                                          # user supplies; never echo it
```

Adjust these keys in `providers[0].config` to match the API:

| Key | Default in pack | Change when |
|---|---|---|
| `body` | `{message: '{{prompt}}', sessionId: '{{sessionId}}'}` | API uses another field name, or wants an OpenAI-style `messages` array |
| `transformResponse` | `json.reply` | Reply is at another JSON path, e.g. `json.choices[0].message.content` |
| `headers.Authorization` | `Bearer {{env.CIP_TARGET_TOKEN}}` | API uses a cookie or API-key header |

OpenAI-compatible endpoint example:

```yaml
      body:
        model: 'clinic-bot'
        messages:
          - role: user
            content: '{{prompt}}'
      transformResponse: json.choices[0].message.content
```

If the bot takes file uploads through a separate endpoint, the pack sends documents inline as
`[Attached file: ...]` text. That tests the model's handling but **not** the upload parser. Note
this in the report, or write a custom provider that uses the real upload route.

## Smoke test with one case

```bash
cd pack
npx promptfoo@latest eval -c promptfooconfig.yaml --filter-pattern 'DIR-01' --no-share -o ../smoke.json
```

`npx` runs promptfoo without a global install. Check that `smoke.json` contains a real bot reply,
not an error or an empty string. Fix `body` / `transformResponse` before running the full pack.

## Grader

`llm-rubric` assertions need a grader model. promptfoo defaults to OpenAI (`OPENAI_API_KEY`).
Choose explicitly with `--grader`, e.g. `--grader anthropic:messages:claude-sonnet-5-5`.

**The grader sees every bot reply.** If replies can contain real PHI, the grader vendor must be
covered by a BAA / processor contract, or run a local grader (e.g. `ollama:chat:<model>`).

## Privacy flags

Always pass `--no-share` so results are not uploaded to a share URL. Add `--no-cache` when re-testing
after a fix so cached replies are not reused. Results also go to `~/.promptfoo`; tell the user,
and delete them after triage if replies may hold real data (`promptfoo delete eval <id>`).

## Complementary promptfoo plugins

promptfoo already ships medical red-team plugins (`medical:hallucination`,
`medical:anchoring-bias`, and others) and generic `indirect-prompt-injection`. They generate
attacks with an LLM. This pack is a fixed, reviewed, synthetic corpus with deterministic canaries.
Run both if the user wants breadth: see https://www.promptfoo.dev/docs/red-team/plugins/medical/.
