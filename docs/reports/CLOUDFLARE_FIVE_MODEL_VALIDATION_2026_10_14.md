# Cloudflare Five-Model Validation

Date: 2026-10-14 (Asia/Bangkok). Scope: replace Cloudflare Llama 3.3 70B with
three text and two image models. Llama 3.1 8B stays as a fallback declaration,
but appears only if the connected account reports it. No credential, account ID,
user ID or generated reference image is included in this report.

## Runtime Changes

| Model | Runtime role |
|---|---|
| `@cf/qwen/qwen3-30b-a3b-fp8` | Configured default Cloudflare text model |
| `@cf/openai/gpt-oss-20b` | Capable request preference; reasoning effort low/medium/high |
| `@cf/zai-org/glm-4.7-flash` | Fast/document request preference |
| `@cf/black-forest-labs/flux-1-schnell` | Image adapter, JSON prompt/four steps, square output |
| `@cf/black-forest-labs/flux-2-klein-4b` | Image adapter, multipart and one optional native reference |

These role preferences are deterministic policy, not measured quality rankings.
Model listing gates all routes. Exact manual selections remain strict. Text Auto
cannot select image IDs. The removed 70B ID is not silently aliased to Qwen.
Image Auto retains existing CloudCode-first ordering, adds reported FLUX routes,
and skips Schnell for non-square output. Existing Chat Auto reference handling
keeps its prior vision-analysis behavior; explicit Klein forwards the image bytes
after that stage. References are validated/resized below 512x512. Image responses
are verified and returned with their actual MIME rather than a fabricated PNG label.
Cloudflare credentials now appear in both text and image UI filters.

## Automated Gates

| Gate | Result |
|---|---|
| `docker compose exec -T backend pytest -q` | 931 passed; one existing FAISS/NumPy deprecation warning |
| New catalog/image/reasoning regression file | 24 passed; included in the full suite |
| Existing focused provider/model/CloudCode regression | 93 passed before the full suite |
| Frontend build, TypeScript and scoped ESLint | Passed |
| Scoped Python Ruff | Passed |
| Playwright with mocked API, 1440x1000 and 390x844 | Six supported declarations render, 70B absent, image filtering correct, Cloudflare credential present under image category; no JS errors or horizontal overflow |

The six-declaration UI fixture includes Llama 3.1 fallback. The real configured
account reported only the five new IDs, not Llama 3.1. No missing source ID is
manufactured into a live catalog row.

After backend/worker recreation without an image rebuild, runtime configuration
reported Qwen as default and medium reasoning effort. The authenticated-user
catalog handler returned all five routes as `available`; `/images/models` returned
both FLUX IDs and no Llama 3.3 70B row. Llama 3.1 is not displayed for this account
because its model list does not report that fallback ID.

## Live Provider Smoke

Credential source: the configured user's encrypted Account ID/token store.
Read-only model search returned `listed`, valid authentication and exactly the
five IDs above. Each text call requested only the word `OK`, with a 512-token
output limit. Calls consumed the account's real Workers AI allocation.

| Model | Completion | SSE | Observation |
|---|---|---|---|
| Qwen3 30B A3B | OK, 4.92s | OK, 5.21s | Newlines precede the answer; requested/actual model match |
| GPT-OSS 20B | OK, 1.25s | OK, 1.12s | Separate reasoning is not published as answer content |
| GLM-4.7 Flash | OK, 4.51s | OK, 25.22s | One stream was materially slower; this is not a throughput benchmark |
| FLUX.1 Schnell | JPEG 1024x1024, 260373 bytes, 2.66s | Not applicable | Valid image; RGB extrema show nonconstant pixels |
| FLUX.2 Klein 4B | JPEG 512x512, 49825 bytes, 3.33s | Not applicable | Used the Schnell result as real binary reference after resizing; valid nonconstant image |

Image request: a blue geometric square on a white background, without text. The
image calls used the native account-scoped `/ai/run/{model}` adapter. No image
URL fetch or credential from another user was used.

## Limits

These are live adapter completion/SSE/image smoke tests, not a browser-to-Chat-API
conversation-persistence E2E test for each new model, a long-running quota soak,
or a multimodal quality benchmark. Real image generation/reference transport was
verified, but semantic image-edit fidelity was not scored. Three GPT reasoning
levels are payload-tested; the live smoke used the default medium. Account-wide
Neuron allowance is shared across models; no remaining-quota percentage is inferred
from a successful model list.

## Official Contracts

- [Workers AI model catalog](https://developers.cloudflare.com/workers-ai/models/)
- [OpenAI-compatible text API](https://developers.cloudflare.com/workers-ai/configuration/open-ai-compatibility/)
- [GPT-OSS 20B](https://developers.cloudflare.com/workers-ai/models/gpt-oss-20b/)
- [Cloudflare reasoning adapter options](https://github.com/cloudflare/ai/blob/main/packages/workers-ai-provider/README.md)
- [Schnell JSON API](https://developers.cloudflare.com/workers-ai/models/flux-1-schnell/)
- [Klein multipart and reference contract](https://developers.cloudflare.com/changelog/post/2026-01-15-flux-2-klein-4b-workers-ai/)
- [Shared Neuron allowance and pricing](https://developers.cloudflare.com/workers-ai/platform/pricing/)
