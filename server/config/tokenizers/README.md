# Offline Tokenizer Assets

These are unmodified OpenAI tiktoken BPE data files under the MIT license;
see `LICENSE.tiktoken`. Runtime verifies SHA-256 before atomically seeding the
standard tiktoken cache. No tokenizer download is allowed in a request or graph
constructor. A missing/corrupt asset raises an error rather than fetching remotely.

| File | Upstream SHA-256 |
|---|---|
| cl100k_base.tiktoken | 223921b76ee99bde995b7ff738513eef100fb51d18c93597a113bcffe865b2a7 |
| o200k_base.tiktoken | 446a9538cb6c348e3516120d7c08b09f57c36495e2acfffe59a5bf8b0cfb1a2d |

Upstream definitions and hashes:
https://github.com/openai/tiktoken/blob/main/tiktoken_ext/openai_public.py

Primary asset URLs:
https://openaipublic.blob.core.windows.net/encodings/cl100k_base.tiktoken
https://openaipublic.blob.core.windows.net/encodings/o200k_base.tiktoken

Acquired 27/10/2026 from the tiktoken-rs vendored copies after the primary
download stalled. Both match the upstream hashes above byte for byte:
https://github.com/zurawiki/tiktoken-rs/tree/main/tiktoken-rs/assets
