"""No implicit network at token estimation or graph-tokenizer construction."""
import hashlib
import socket
from concurrent.futures import ThreadPoolExecutor

import pytest

from app.services.core import tokenizer_cache


@pytest.fixture
def offline_cache(tmp_path, monkeypatch):
    monkeypatch.setenv("TIKTOKEN_CACHE_DIR", str(tmp_path / "bpe"))
    tokenizer_cache.load_encoding.cache_clear()
    monkeypatch.setattr(socket, "create_connection", lambda *a, **k: pytest.fail("Unexpected tokenizer network"))
    import requests
    monkeypatch.setattr(requests, "get", lambda *a, **k: pytest.fail("Unexpected tokenizer download"))
    yield tmp_path / "bpe"
    tokenizer_cache.load_encoding.cache_clear()


@pytest.mark.parametrize("name", ["cl100k_base", "o200k_base"])
def test_bundled_tokenizers_seed_empty_cache_without_network(offline_cache, name):
    encoding = tokenizer_cache.load_encoding(name)
    assert encoding.decode(encoding.encode("Hello world. Ti\u1ebfng Vi\u1ec7t 123.")) == "Hello world. Ti\u1ebfng Vi\u1ec7t 123."
    files = list(offline_cache.iterdir())
    assert len(files) == 1 and hashlib.sha256(files[0].read_bytes()).hexdigest() == tokenizer_cache.ENCODINGS[name]


def test_corrupted_cache_is_replaced_atomically_from_bundled_asset(offline_cache):
    tokenizer_cache.load_encoding("o200k_base")
    target = next(offline_cache.iterdir())
    target.write_bytes(b"corrupt labelled cache")
    tokenizer_cache.load_encoding.cache_clear()
    tokenizer_cache.load_encoding("o200k_base")
    assert hashlib.sha256(target.read_bytes()).hexdigest() == tokenizer_cache.ENCODINGS["o200k_base"]
    assert list(offline_cache.glob("*.tmp")) == []


def test_corrupt_or_missing_bundled_asset_never_fetches_remote(offline_cache, tmp_path, monkeypatch):
    monkeypatch.setattr(tokenizer_cache, "ASSET_DIRECTORY", tmp_path)
    with pytest.raises(FileNotFoundError):
        tokenizer_cache.load_encoding("o200k_base")
    (tmp_path / "o200k_base.tiktoken").write_bytes(b"bad bundled bytes")
    with pytest.raises(ValueError, match="integrity"):
        tokenizer_cache.load_encoding("o200k_base")
    assert not offline_cache.exists()


def test_disabled_or_unprovisioned_cache_fails_closed(offline_cache, monkeypatch):
    with pytest.raises(ValueError, match="not provisioned"):
        tokenizer_cache.load_encoding("arbitrary")
    monkeypatch.setenv("TIKTOKEN_CACHE_DIR", "")
    with pytest.raises(RuntimeError, match="disabled"):
        tokenizer_cache.load_encoding("o200k_base")


def test_concurrent_cold_loads_keep_complete_verified_cache(offline_cache):
    with ThreadPoolExecutor(max_workers=4) as pool:
        values = list(pool.map(tokenizer_cache.load_encoding, ["o200k_base"] * 4))
    assert all(value.name == "o200k_base" for value in values)
    assert len(list(offline_cache.iterdir())) == 1


def test_lightrag_default_tokenizer_uses_seeded_cache_offline(offline_cache):
    tokenizer_cache.load_encoding("o200k_base")
    from lightrag.utils import TiktokenTokenizer
    tokenizer = TiktokenTokenizer()
    text = "A graph must not block the API waiting for an unbounded HTTP download."
    assert tokenizer.decode(tokenizer.encode(text)) == text
