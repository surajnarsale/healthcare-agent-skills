# Sink patterns: where PHI leaves the app

Read this in step 2 when `scripts/phi_scan.py sinks` misses a stack, or to hand-check a hit.
The script encodes the regexes below. Use `rg` (ripgrep) or `grep -rnE` for manual passes.

## Contents
- LLM call sites
- Logging sinks
- Analytics and session replay
- Error trackers
- LLM observability and tracing
- Other third-party SDKs
- Data-flow follow-up questions

## LLM call sites

| Stack | Pattern |
|---|---|
| OpenAI SDK (py/js) | `chat\.completions\.create`, `responses\.create`, `completions\.create` |
| Anthropic SDK | `messages\.create`, `messages\.stream` |
| Google | `generate_content`, `generateContent`, `vertexai` |
| AWS Bedrock | `invoke_model`, `InvokeModel`, `converse(` |
| Azure OpenAI | `AzureOpenAI`, `azure.ai.inference` |
| LangChain / LlamaIndex | `ChatOpenAI`, `ChatAnthropic`, `\.invoke(`, `\.ainvoke(`, `llm\.predict`, `query_engine\.query` |
| Vercel AI SDK | `generateText`, `streamText`, `generateObject` |
| Local / gateway | `ollama\.`, `litellm\.completion`, `/v1/chat/completions` |

Manual command:

```bash
rg -n --hidden -g '!node_modules' -e 'chat\.completions\.create|messages\.create|generateText|streamText|invoke_model|litellm|ollama\.' .
```

For each hit, trace the prompt variable back to its source. Record which fields reach the prompt.
"Minimum necessary" asks whether each field is needed for the task.

## Logging sinks

| Stack | Pattern |
|---|---|
| Python | `logging\.`, `logger\.(info|debug|warning|error|exception)`, `print(` in request handlers, `structlog`, `loguru` |
| JS/TS | `console\.(log|info|debug|warn|error)`, `winston`, `pino`, `bunyan` |
| Go / Java | `log\.Print`, `zap\.`, `slog\.`, `log4j`, `slf4j`, `LoggerFactory` |
| Framework defaults | request-body logging middleware (`morgan('combined')` is safe; custom body loggers are not), Django `DEBUG=True`, FastAPI exception handlers that echo the body |

High-risk shapes: f-strings or template literals that interpolate a whole object (`{patient}`, `${JSON.stringify(req.body)}`).

## Analytics and session replay

`gtag(`, `dataLayer.push`, `analytics.track/identify/page`, `mixpanel`, `amplitude`, `posthog.capture`,
`heap.track`, `rudderanalytics`, `segment`, `fbq(`, `ttq.track`, `clarity(`, `hotjar`, `fullstory`, `logrocket`.

Session replay tools (FullStory, LogRocket, Hotjar, Clarity) record form inputs unless masked. Check
their masking config. HHS OCR guidance on online tracking technologies (2022, updated 2024) covers
this. A court vacated part of it in 2024, so do not cite it as settled law.

## Error trackers

`sentry_sdk`, `@sentry/*`, `Sentry.init`, `capture_exception`, `set_context`, `set_user`, `bugsnag`,
`rollbar`, `honeybadger`, `newrelic`, `datadog`, `dd-trace`, `raygun`.

Red flags: `send_default_pii=True`, `set_context("patient", ...)`, `set_user({email})`, no
`before_send` scrubber, request bodies attached to events.

## LLM observability and tracing

`langfuse`, `langsmith`, `LANGCHAIN_TRACING_V2`, `helicone`, `traceloop`, `opentelemetry`, `arize`,
`phoenix`, `weave.init`, `wandb`, `braintrust`, `promptlayer`, `portkey`.

These store full prompts and completions by default. Each one is a separate vendor that needs a BAA
(US) or a processor contract (India DPDP) when prompts carry PHI. Check for masking hooks and self-hosted vs cloud.

## Other third-party SDKs

Email/SMS (`twilio`, `sendgrid`, `postmark`, `resend`, `mailgun`, `msg91`), file storage
(`s3.put_object`, `upload_file`, `@vercel/blob`, `supabase.storage`, `cloudinary`), and outbound
HTTP (`requests.post`, `httpx.post`, `fetch(`, `axios.post`) to non-first-party hosts.

## Data-flow follow-up questions

For each sink that carries PHI, record:
1. Which fields go out (list them; do not paste values).
2. Vendor and region. Is it self-hosted?
3. US: is a BAA in place? Is it on a HIPAA-eligible tier? (OpenAI, Anthropic, Google, AWS and Azure each sell BAA-covered offerings only on specific tiers. Ask the user; do not assume.)
4. India: is there a processor contract, a stated purpose and consent notice, and a retention period?
5. Retention at the vendor, and whether the vendor trains on the data.
