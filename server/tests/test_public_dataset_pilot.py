from evaluation.public_dataset_pilot import (
    _candidate_image_paths,
    _binary_metrics,
    _bm25_scores,
    _rank,
    _rrf,
    _weighted_rrf,
)


def test_candidate_images_resolve_only_known_paths_without_recursive_scan(tmp_path, monkeypatch):
    (tmp_path / "final_dataset_images").mkdir()
    (tmp_path / "final_dataset_images" / "image.jpg").write_bytes(b"image")
    monkeypatch.setattr(type(tmp_path), "rglob", lambda *_: (_ for _ in ()).throw(AssertionError("recursive scan")))
    found = _candidate_image_paths(tmp_path, ["image.jpg", "missing.jpg"])
    assert list(found) == ["image.jpg"]
    assert found["image.jpg"].read_bytes() == b"image"


def test_bm25_retrieval_ranks_matching_document_first():
    keys = [("text", "irrelevant"), ("text", "relevant")]
    documents = ["history and literature", "neural retrieval and dense vectors"]

    ranking = _rank(keys, _bm25_scores("dense retrieval", documents))

    assert ranking[0] == ("text", "relevant")


def test_rrf_combines_rankings_deterministically():
    first = [("text", "a"), ("text", "b")]
    second = [("text", "b"), ("text", "a")]

    assert _rrf(first, second) == [("text", "a"), ("text", "b")]


def test_weighted_rrf_matches_product_channel_priorities():
    vector = [("text", "a"), ("image", "b")]
    visual = [("image", "b"), ("text", "a")]

    ranking = _weighted_rrf((vector, 0.4), (visual, 0.3))

    assert ranking == [("text", "a"), ("image", "b")]


def test_rank_can_exclude_channels_below_product_threshold():
    keys = [("text", "matched"), ("text", "zero")]

    assert _rank(keys, [0.7, 0.0], minimum_score=1e-12) == [
        ("text", "matched")
    ]


def test_weighted_text_baseline_matches_native_fusion_without_native_assets():
    bm25 = [("text", "keyword"), ("text", "semantic")]
    dense = [("text", "semantic"), ("text", "keyword")]

    baseline = _weighted_rrf((bm25, 0.2), (dense, 0.4))
    native_without_assets = _weighted_rrf(
        (bm25, 0.2),
        (dense, 0.4),
        ([], 0.3),
        ([], 0.3),
    )

    assert baseline == native_without_assets


def test_binary_metrics_report_confusion_and_f1():
    metrics = _binary_metrics(
        [True, True, False, False],
        [True, False, True, False],
    )

    assert metrics["accuracy"] == 0.5
    assert metrics["precision"] == 0.5
    assert metrics["recall"] == 0.5
    assert metrics["f1"] == 0.5
    assert metrics["confusion"] == {"tp": 1, "fp": 1, "fn": 1, "tn": 1}
