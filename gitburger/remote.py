"""从 GitHub API 读整个账号某一天的提交，跨仓库叠汉堡。"""

from __future__ import annotations

import datetime as dt
import json
import os
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from typing import Dict, List, Optional

from .git_utils import DOC_SUFFIXES, MARKER_RE

API = "https://api.github.com"


class RemoteError(RuntimeError):
    """GitHub 不配合的时候抛这个。"""


def _token(explicit: str = "") -> str:
    return explicit or os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN") or ""


def _get(url: str, token: str = "", timeout: int = 30):
    request = urllib.request.Request(
        url,
        headers={"Accept": "application/vnd.github+json", "User-Agent": "git-burger"},
    )
    if token:
        request.add_header("Authorization", "token " + token)
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        if exc.code in (403, 404):
            return None
        raise RemoteError("GitHub 返回 %s：%s" % (exc.code, exc.reason))
    except (urllib.error.URLError, OSError) as exc:
        raise RemoteError("连不上 GitHub：%s" % exc)


def list_repos(login: str, token: str = "", limit: int = 100) -> List[str]:
    data = _get("%s/users/%s/repos?per_page=100&sort=pushed&type=owner" % (API, login), token)
    if data is None:
        raise RemoteError("读不到用户 %s 的仓库，检查名字或 token 权限" % login)
    return [item["full_name"] for item in data[:limit]]


def _markers_from_patch(patch: str) -> int:
    total = 0
    for line in patch.splitlines():
        if not line.startswith("+") or line.startswith("+++"):
            continue
        total += len(MARKER_RE.findall(line[1:]))
    return total


def _build_entry(full_name: str, item: Dict[str, object], day: str, token: str, with_markers: bool):
    sha = str(item.get("sha", ""))
    info = item.get("commit") or {}
    message = str(info.get("message") or "")
    entry = {
        "sha": sha,
        "date": day,
        "subject": message.splitlines()[0] if message else "",
        "insertions": 0,
        "deletions": 0,
        "files": [],
        "markers": 0,
    }
    detail = _get("%s/repos/%s/commits/%s" % (API, full_name, sha), token)
    if not detail:
        return entry
    stats = detail.get("stats") or {}
    entry["insertions"] = int(stats.get("additions") or 0)
    entry["deletions"] = int(stats.get("deletions") or 0)
    files = detail.get("files") or []
    entry["files"] = [str(row.get("filename") or "") for row in files]
    if with_markers:
        markers = 0
        for row in files:
            path = str(row.get("filename") or "")
            if path.lower().endswith(DOC_SUFFIXES):
                continue
            markers += _markers_from_patch(str(row.get("patch") or ""))
        entry["markers"] = markers
    return entry


def day_commits(
    login: str,
    day: Optional[dt.date] = None,
    token: str = "",
    repos: Optional[List[str]] = None,
    limit: int = 40,
    workers: int = 6,
    with_markers: bool = True,
) -> List[Dict[str, object]]:
    """账号某一天的全部提交（UTC 日界），格式和 git_utils.day_commits 一致。"""

    day = day or dt.date.today()
    token = _token(token)
    start = "%sT00:00:00Z" % day.isoformat()
    end = "%sT23:59:59Z" % day.isoformat()
    names = list(repos) if repos is not None else list_repos(login, token)

    found = {}
    for full_name in names:
        items = _get(
            "%s/repos/%s/commits?author=%s&since=%s&until=%s&per_page=100"
            % (API, full_name, login, start, end),
            token,
        )
        for item in items or []:
            sha = str(item.get("sha", ""))
            if sha and sha not in found:
                found[sha] = (full_name, item)

    pairs = list(found.values())[: limit * 4]
    if pairs:
        with ThreadPoolExecutor(max_workers=workers) as pool:
            entries = list(
                pool.map(
                    lambda pair: _build_entry(pair[0], pair[1], day.isoformat(), token, with_markers),
                    pairs,
                )
            )
    else:
        entries = []

    entries.sort(key=lambda row: str(row["sha"]))
    return entries[:limit]
