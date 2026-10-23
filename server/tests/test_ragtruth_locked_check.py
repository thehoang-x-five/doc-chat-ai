import pytest

from evaluation.ragtruth_locked_check import select_cases


def test_locked_selection_is_label_independent_and_uses_distinct_test_sources():
    sources = {str(index): {"task_type": "QA"} for index in range(8)}
    rows = [{"id": f"{index}-{variant}", "source_id": str(index), "split": "test",
             "labels": ["hidden"], "quality": "good"}
            for index in range(8) for variant in range(3)]
    selected = select_cases(rows, sources, count=5, seed=42)
    without_gold = [{key: value for key, value in row.items() if key != "labels"} for row in rows]
    other = select_cases(without_gold, sources, count=5, seed=42)
    assert [row["id"] for row in selected] == [row["id"] for row in other]
    assert len({row["source_id"] for row in selected}) == 5


def test_locked_selection_excludes_train_other_tasks_and_bad_quality():
    rows = [
        {"id": "train", "source_id": "a", "split": "train"},
        {"id": "summary", "source_id": "b", "split": "test"},
        {"id": "bad", "source_id": "a", "split": "test", "quality": "bad"},
        {"id": "good", "source_id": "a", "split": "test", "quality": "good"},
    ]
    sources = {"a": {"task_type": "QA"}, "b": {"task_type": "Summary"}}
    assert select_cases(rows, sources, count=1, seed=42)[0]["id"] == "good"
    with pytest.raises(ValueError):
        select_cases(rows, sources, count=2, seed=42)
