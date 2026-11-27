# Offline Tokenizer Assets

Local BPE assets used for token estimation and context-budget checks.

## Assets

| File | Expected SHA-256 |
| --- | --- |
| cl100k_base.tiktoken | 223921b76ee99bde995b7ff738513eef100fb51d18c93597a113bcffe865b2a7 |
| o200k_base.tiktoken | 446a9538cb6c348e3516120d7c08b09f57c36495e2acfffe59a5bf8b0cfb1a2d |

## Runtime Loading

The [tokenizer loader](../../app/services/core/tokenizer_cache.py) checks the
requested encoding, verifies cached bytes, and atomically seeds the cache from
these files when needed. It does not implicitly download assets while handling
a request.

Cache location is resolved from `TIKTOKEN_CACHE_DIR`, then
`DATA_GYM_CACHE_DIR`, then the default temporary cache directory. An empty cache
path is rejected. A missing or invalid bundled asset fails explicitly.

## Deployment

Include both files when building the backend image. Keep filenames and bytes
consistent with the hashes in the loader; do not substitute similarly named
files from runtime storage. These are application assets, not database content
or disposable logs.
