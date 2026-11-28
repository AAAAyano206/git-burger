import datetime as dt

import pytest

from gitburger.core import LAYERS, build, classify, layer_for


def commit(subject="feat: 一件事", insertions=10, deletions=2, files=("a.py",), markers=0):
    return {
        "sha": "0" * 40,
        "subject": subject,
        "insertions": insertions,
        "deletions": deletions,
        "files": list(files),
        "markers": markers,
    }


def day():
    return dt.date(2026, 11, 28)


@pytest.mark.parametrize(
    "subject,kind",
    [
        ("feat: 加个功能", "feat"),
        ("Fix: 修一下", "fix"),
        ("docs: 写文档", "docs"),
        ("feat(core): 带 scope", "feat"),
        ("TEST: 补测试", "test"),
        ("随便写点什么", "other"),
        ("", "other"),
    ],
)
def test_classify(subject, kind):
    assert classify(subject) == kind


def test_layer_for_unknown_is_patty():
    assert layer_for("随便") == "patty"
    assert layer_for("fix: x") == "cheese"


def test_build_one_layer_per_commit():
    burger = build([commit("feat: a"), commit("fix: b")], day())
    assert burger["layers"] == ["patty", "cheese"]
    assert burger["stats"]["commits"] == 2
    assert burger["ingredients"][0]["label"] == "牛肉饼"


def test_build_is_taller_with_more_commits():
    small = build([commit()], day())
    big = build([commit()] * 5, day())
    assert big["height"] > small["height"]
    assert len(big["layers"]) == 5


def test_build_caps_commit_layers():
    burger = build([commit()] * 20, day())
    assert len(burger["layers"]) == 7


def test_big_changes_add_patties():
    burger = build([commit(insertions=700, deletions=0)], day())
    assert burger["layers"].count("patty") == 3  # 1 次提交 + 2 片奖励，封顶


def test_cleanup_day_adds_lettuce():
    burger = build([commit(insertions=5, deletions=200)], day())
    assert "lettuce" in burger["layers"]


def test_onions_come_from_markers_and_cap():
    burger = build([commit(markers=2), commit(markers=9)], day())
    assert burger["onions"] == 3
    assert burger["onion_layers"] == ["onion"] * 3
    assert any(item["key"] == "onion" for item in burger["ingredients"])


def test_empty_day_is_just_bread():
    burger = build([], day())
    assert burger["layers"] == []
    assert burger["onions"] == 0
    assert burger["height"] == 78
    assert burger["calories"] == 120
    assert burger["ingredients"] == []


def test_ingredient_counts():
    burger = build([commit("feat: a"), commit("feat: b"), commit("fix: c")], day())
    counts = {item["key"]: item["count"] for item in burger["ingredients"]}
    assert counts["patty"] == 2
    assert counts["cheese"] == 1


def test_layer_heights_are_positive():
    for info in LAYERS.values():
        assert info["height"] > 0
