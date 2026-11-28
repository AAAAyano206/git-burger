"""读取 git 历史：某天的提交、增删行数、TODO/FIXME 数量。"""

from __future__ import annotations

import datetime as dt
import os
import re
import subprocess
from typing import Dict, List, Optional

RECORD = "\x1e"
FIELD = "\x1f"
MARKER_RE = re.compile(r"^\s*(?:#|//|/\*|\*|<!--|;|--|%)\s*(TODO|FIXME|HACK|XXX)\b")
DOC_SUFFIXES = (".md", ".markdown", ".rst", ".txt", ".svg")


class BurgerError(RuntimeError):
    """git 出问题、或者日期格式不对时抛出来。"""


def _run(args: List[str], cwd: Optional[str] = None) -> str:
    try:
        proc = subprocess.run(
            ["git", *args],
            cwd=cwd,
            capture_output=True,
            text=True,
        )
    except FileNotFoundError as exc:  # pragma: no cover - 环境问题
        raise BurgerError("找不到 git，先把 git 装上吧") from exc
    if proc.returncode != 0:
        message = (proc.stderr or proc.stdout or "").strip()
        raise BurgerError(message or "git %s 执行失败" % " ".join(args))
    return proc.stdout


def repo_root(cwd: Optional[str] = None) -> str:
    return _run(["rev-parse", "--show-toplevel"], cwd).strip()


def repo_name(cwd: Optional[str] = None) -> str:
    root = repo_root(cwd)
    return os.path.basename(root.rstrip(os.sep)) or root


def parse_date(value: Optional[str]) -> dt.date:
    if not value:
        return dt.date.today()
    try:
        return dt.date.fromisoformat(value)
    except ValueError as exc:
        raise BurgerError(
            "日期要写成 YYYY-MM-DD 呀，比如 2026-11-28（收到的是 %r）" % value
        ) from exc


def marker_count(sha: str, cwd: Optional[str] = None) -> int:
    """数一次提交新增的注释行里的 TODO/FIXME/HACK/XXX。"""

    raw = _run(["show", "--unified=0", "--no-color", "--format=", sha], cwd)
    total = 0
    path = ""
    for line in raw.splitlines():
        if line.startswith("+++ b/"):
            path = line[6:]
            continue
        if path.lower().endswith(DOC_SUFFIXES):
            continue
        if line.startswith("+") and not line.startswith("+++"):
            total += len(MARKER_RE.findall(line[1:]))
    return total


def day_commits(
    cwd: Optional[str] = None,
    day: Optional[dt.date] = None,
    limit: int = 40,
) -> List[Dict[str, object]]:
    """读某一天的全部提交，按时间正序返回。"""

    day = day or dt.date.today()
    start = day.isoformat()
    end = (day + dt.timedelta(days=1)).isoformat()
    raw = _run(
        [
            "log",
            "--since=%s 00:00:00" % start,
            "--until=%s 00:00:00" % end,
            "--date=short",
            "--pretty=format:%s%%H%s%%ad%s%%s" % (RECORD, FIELD, FIELD),
            "--numstat",
        ],
        cwd,
    )

    commits: List[Dict[str, object]] = []
    for chunk in raw.split(RECORD):
        chunk = chunk.strip("\n")
        if not chunk:
            continue
        lines = chunk.split("\n")
        head = lines[0].split(FIELD)
        if len(head) < 3:
            continue
        sha, date_text, subject = head[0], head[1], head[2]
        insertions = 0
        deletions = 0
        files: List[str] = []
        for line in lines[1:]:
            parts = line.split("\t")
            if len(parts) < 3:
                continue
            add, remove, path = parts[0], parts[1], parts[2]
            files.append(path)
            if add.isdigit():
                insertions += int(add)
            if remove.isdigit():
                deletions += int(remove)
        commits.append(
            {
                "sha": sha,
                "date": date_text,
                "subject": subject,
                "insertions": insertions,
                "deletions": deletions,
                "files": files,
                "markers": 0,
            }
        )

    commits = list(reversed(commits[:limit]))  # git log 是新的在前，翻成时间正序
    for commit in commits:
        commit["markers"] = marker_count(str(commit["sha"]), cwd)
    return commits
