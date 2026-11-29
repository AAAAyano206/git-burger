"""命令行入口：burger [show|card|json|ingredients]。"""

from __future__ import annotations

import argparse
import json
import sys

from . import __version__
from .card import write_svg
from .core import build
from . import remote
from .git_utils import BurgerError, day_commits, parse_date, repo_name, repo_root
from .render import format_burger, format_ingredients, supports_color


def _common() -> argparse.ArgumentParser:
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--repo", default=argparse.SUPPRESS, help="仓库路径（默认当前目录）")
    common.add_argument("--date", default=argparse.SUPPRESS, help="看哪一天，格式 YYYY-MM-DD")
    common.add_argument("--no-color", action="store_true", default=argparse.SUPPRESS, help="不要颜色")
    common.add_argument("--github", default=argparse.SUPPRESS, metavar="LOGIN", help="统计整个 GitHub 账号")
    return common


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="burger", description="把今天的提交叠成一个汉堡")
    parser.add_argument("--version", action="version", version="git-burger %s" % __version__)
    parser.add_argument("--repo", default=argparse.SUPPRESS, help="仓库路径（默认当前目录）")
    parser.add_argument("--date", default=argparse.SUPPRESS, help="看哪一天，格式 YYYY-MM-DD")
    parser.add_argument("--no-color", action="store_true", default=argparse.SUPPRESS, help="不要颜色")
    parser.add_argument("--github", default=argparse.SUPPRESS, metavar="LOGIN", help="统计整个 GitHub 账号")

    common = _common()
    sub = parser.add_subparsers(dest="command")
    sub.add_parser("show", parents=[common], help="在终端看今天的汉堡")
    card = sub.add_parser("card", parents=[common], help="画成 SVG 卡片")
    card.add_argument("-o", "--output", default="burger.svg", help="输出文件（默认 burger.svg）")
    raw = sub.add_parser("json", parents=[common], help="输出原始数据")
    raw.add_argument("--pretty", action="store_true", help="缩进输出")
    sub.add_parser("ingredients", parents=[common], help="只看食材清单")
    return parser


def _load(args: argparse.Namespace):
    day = parse_date(getattr(args, "date", None))
    login = getattr(args, "github", None)
    if login:
        commits = remote.day_commits(login, day)
        return "%s（整个账号）" % login, day, commits, build(commits, day)
    repo = getattr(args, "repo", None)
    root = repo_root(repo)
    commits = day_commits(root, day)
    return repo_name(root), day, commits, build(commits, day)


def _commit_rows(commits):
    return [
        {
            "sha": str(commit["sha"])[:7],
            "subject": commit["subject"],
            "insertions": int(commit["insertions"]),
            "deletions": int(commit["deletions"]),
            "files": len(commit["files"]),  # type: ignore[arg-type]
            "markers": int(commit["markers"]),
        }
        for commit in commits
    ]


def main(argv=None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    color = not getattr(args, "no_color", False) and supports_color()

    try:
        if args.command == "card":
            label, day, _commits, burger = _load(args)
            write_svg(args.output, burger, label)
            print("汉堡画好了：%s" % args.output)
            return 0
        if args.command == "json":
            label, day, commits, burger = _load(args)
            data = dict(burger)
            data["repo"] = label
            data["commits"] = _commit_rows(commits)
            print(
                json.dumps(
                    data,
                    ensure_ascii=False,
                    indent=2 if args.pretty else None,
                    sort_keys=False,
                )
            )
            return 0
        if args.command == "ingredients":
            _root, _day, _commits, burger = _load(args)
            print(format_ingredients(burger, color=color))
            return 0
        _label, _day, _commits, burger = _load(args)
        print(format_burger(burger, color=color))
        return 0
    except (BurgerError, remote.RemoteError) as error:
        print("burger: %s" % error, file=sys.stderr)
        return 2
