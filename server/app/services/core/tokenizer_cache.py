"""Load pinned upstream tokenizers without implicit request-time HTTP downloads."""
from functools import lru_cache
import hashlib
import os
from pathlib import Path
import tempfile
from uuid import uuid4


ENCODINGS = {
    "cl100k_base": "223921b76ee99bde995b7ff738513eef100fb51d18c93597a113bcffe865b2a7",
    "o200k_base": "446a9538cb6c348e3516120d7c08b09f57c36495e2acfffe59a5bf8b0cfb1a2d",
}
ASSET_DIRECTORY = Path(__file__).resolve().parents[3] / "config" / "tokenizers"


@lru_cache(maxsize=2)
def load_encoding(name: str):
    """Seed tiktoken's standard cache from verified bundled bytes, then load it."""
    expected = ENCODINGS.get(name)
    if expected is None:
        raise ValueError("This tokenizer is not provisioned for offline use")
    root = os.environ.get("TIKTOKEN_CACHE_DIR", os.environ.get(
        "DATA_GYM_CACHE_DIR", str(Path(tempfile.gettempdir()) / "data-gym-cache")))
    if not root:
        raise RuntimeError("Tokenizer cache is disabled; implicit downloads are not allowed")
    url = f"https://openaipublic.blob.core.windows.net/encodings/{name}.tiktoken"
    target = Path(root) / hashlib.sha1(url.encode()).hexdigest()
    cached = target.read_bytes() if target.is_file() else b""
    if hashlib.sha256(cached).hexdigest() != expected:
        data = (ASSET_DIRECTORY / f"{name}.tiktoken").read_bytes()
        if hashlib.sha256(data).hexdigest() != expected:
            raise ValueError("Bundled tokenizer failed its upstream SHA-256 integrity check")
        target.parent.mkdir(parents=True, exist_ok=True)
        temporary = target.with_name(target.name + "." + uuid4().hex + ".tmp")
        try:
            temporary.write_bytes(data)
            os.replace(temporary, target)
        finally:
            temporary.unlink(missing_ok=True)
    import tiktoken

    return tiktoken.get_encoding(name)
