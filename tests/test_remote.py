"""remote 模块：假数据跑一遍，不联网。"""

import datetime as dt

import pytest

from gitburger import remote
from gitburger.cli import main

DAY = dt.date(2026, 11, 29)


def fake_get(url, token="", timeout=30):
    if "/repos?" in url:
        return [{"full_name": "u/one"}, {"full_name": "u/two"}]
    if "/commits?" in url and "/u/one/" in url:
        return [
            {"sha": "a" * 40, "commit": {"message": "feat: 加一点"}},
            {"sha": "b" * 40, "commit": {"message": "docs: 写文档"}},
        ]
    if "/commits?" in url and "/u/two/" in url:
        return [
            {"sha": "a" * 40, "commit": {"message": "feat: 加一点"}},
            {"sha": "c" * 40, "commit": {"message": "fix: 修一下"}},
        ]
    if "/commits/" in url:
        return {
            "stats": {"additions": 10, "deletions": 2},
            "files": [
                {"filename": "src/app.py", "patch": "@@ -1 +1 @@\n+ # TODO: 补个测试\n+ print(1)"},
                {"filename": "README.md", "patch": "@@ -1 +1 @@\n+ TODO: 文档里的不算"},
            ],
        }
    return None


def test_day_commits_dedupes(monkeypatch):
    monkeypatch.setattr(remote, "_get", fake_get)
    commits = remote.day_commits("u", DAY, token="t")
    assert len(commits) == 3
    assert [commit["sha"][:1] for commit in commits] == ["a", "b", "c"]
    assert commits[0]["date"] == "2026-11-29"
    assert commits[0]["insertions"] == 10
    assert commits[0]["files"] == ["src/app.py", "README.md"]


def test_markers_skip_docs(monkeypatch):
    monkeypatch.setattr(remote, "_get", fake_get)
    commits = remote.day_commits("u", DAY, token="t")
    assert all(commit["markers"] == 1 for commit in commits)


def test_without_markers(monkeypatch):
    monkeypatch.setattr(remote, "_get", fake_get)
    commits = remote.day_commits("u", DAY, token="t", with_markers=False)
    assert all(commit["markers"] == 0 for commit in commits)


def test_unknown_user(monkeypatch):
    monkeypatch.setattr(remote, "_get", lambda *a, **k: None)
    with pytest.raises(remote.RemoteError):
        remote.list_repos("nobody", "t")


def test_cli_github_mode(monkeypatch, capsys, tmp_path):
    commits = [
        {"sha": "a", "date": "2026-11-29", "subject": "feat: 一点", "insertions": 6, "deletions": 0,
         "files": ["x.py"], "markers": 0},
    ]
    monkeypatch.setattr("gitburger.cli.remote.day_commits", lambda *a, **k: commits)
    monkeypatch.setattr("gitburger.cli.parse_date", lambda value: DAY)
    assert main(["--github", "somebody", "--date", "2026-11-29", "show"]) == 0
    out = capsys.readouterr().out
    assert "次提交" in out

    output = tmp_path / "burger.svg"
    assert main(["--github", "somebody", "--date", "2026-11-29", "card", "-o", str(output)]) == 0
    assert "somebody（整个账号）" in output.read_text(encoding="utf-8")


def test_cli_github_error(monkeypatch, capsys):
    def boom(*args, **kwargs):
        raise remote.RemoteError("连不上 GitHub")

    monkeypatch.setattr("gitburger.cli.remote.day_commits", boom)
    monkeypatch.setattr("gitburger.cli.parse_date", lambda value: DAY)
    assert main(["--github", "somebody", "--date", "2026-11-29", "show"]) == 2
    assert "连不上 GitHub" in capsys.readouterr().err
