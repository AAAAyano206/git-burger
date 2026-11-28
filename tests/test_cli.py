import json
import shutil
import subprocess

import pytest

from gitburger import __version__
from gitburger.cli import main

pytestmark = pytest.mark.skipif(shutil.which("git") is None, reason="需要 git")


def run_git(cwd, *args):
    subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True, text=True)


@pytest.fixture()
def repo(tmp_path):
    run_git(tmp_path, "init", "-b", "main")
    run_git(tmp_path, "config", "user.name", "tester")
    run_git(tmp_path, "config", "user.email", "tester@example.com")
    (tmp_path / "core.py").write_text("# TODO: 以后再说\nprint('hi')\n", encoding="utf-8")
    run_git(tmp_path, "add", ".")
    run_git(tmp_path, "commit", "-m", "feat: 先搭个架子")
    (tmp_path / "core.py").write_text("# TODO: 以后再说\nprint('hello')\n", encoding="utf-8")
    run_git(tmp_path, "add", ".")
    run_git(tmp_path, "commit", "-m", "fix: 修个 typo")
    return tmp_path


def test_show_prints_burger(repo, capsys):
    assert main(["show", "--repo", str(repo), "--no-color"]) == 0
    out = capsys.readouterr().out
    assert "汉堡" in out
    assert "牛肉饼" in out
    assert "芝士" in out


def test_json_has_commits(repo, capsys):
    assert main(["json", "--repo", str(repo), "--pretty"]) == 0
    data = json.loads(capsys.readouterr().out)
    assert data["stats"]["commits"] == 2
    assert len(data["commits"]) == 2
    assert data["commits"][0]["markers"] == 1


def test_card_writes_svg(repo, tmp_path, capsys):
    out = tmp_path / "burger.svg"
    assert main(["card", "--repo", str(repo), "-o", str(out)]) == 0
    svg = out.read_text(encoding="utf-8")
    assert svg.startswith("<svg")
    assert "今日汉堡" in svg
    assert "今日" and "洋葱" in svg
    assert "汉堡画好了" in capsys.readouterr().out


def test_ingredients(repo, capsys):
    assert main(["ingredients", "--repo", str(repo)]) == 0
    out = capsys.readouterr().out
    assert "牛肉饼" in out


def test_bad_date_exits_2(repo, capsys):
    assert main(["show", "--repo", str(repo), "--date", "2026-13-99"]) == 2
    assert "日期" in capsys.readouterr().err


def test_empty_day_mentions_bread(repo, capsys):
    assert main(["show", "--repo", str(repo), "--date", "2000-01-01", "--no-color"]) == 0
    out = capsys.readouterr().out
    assert "面包" in out
    assert "0 次提交" in out


def test_version(capsys):
    with pytest.raises(SystemExit) as excinfo:
        main(["--version"])
    assert excinfo.value.code == 0
    assert __version__ in capsys.readouterr().out


def test_not_a_repo(tmp_path, capsys):
    outside = tmp_path / "plain"
    outside.mkdir()
    assert main(["show", "--repo", str(outside)]) == 2
    assert "burger:" in capsys.readouterr().err
