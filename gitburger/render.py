"""终端里的汉堡长什么样。"""

from __future__ import annotations

import os
import sys
from typing import Dict, List

from .core import LAYERS

RESET = "\033[0m"
DIM = "\033[2m"
BOLD = "\033[1m"


def supports_color(stream=None) -> bool:
    stream = stream or sys.stdout
    if os.environ.get("NO_COLOR"):
        return False
    if os.environ.get("FORCE_COLOR"):
        return True
    return bool(getattr(stream, "isatty", lambda: False)())


def paint(text: str, color: str, enabled: bool) -> str:
    if not enabled:
        return text
    return "\033[%sm%s%s" % (color, text, RESET)


def _bar(colour: str, enabled: bool, width: int = 22) -> str:
    return paint("━" * width, colour, enabled)


def _number(value: int) -> str:
    return "{:,}".format(value)


def format_burger(burger: Dict[str, object], color: bool = True) -> str:
    date = burger.get("date", "")
    stats = burger.get("stats", {})
    layers: List[str] = list(burger.get("layers", []))  # type: ignore[arg-type]
    onions: List[str] = list(burger.get("onion_layers", []))  # type: ignore[arg-type]

    lines = []
    lines.append(paint("🍔 %s 的汉堡" % date, "1;33", color))

    bun = LAYERS["patty"]
    bun_color = "33"
    lines.append("  🍞  %s  上层面包 · %d 粒芝麻" % (_bar("33", color), burger.get("sesame", 0)))
    for key in onions:
        info = LAYERS[key]
        lines.append("  🧅  %s  %s" % (_bar("35", color), info["label"]))
    for key in reversed(layers):
        info = LAYERS[key]
        code = {"patty": "31", "cheese": "33", "bacon": "31", "tomato": "31", "lettuce": "32", "pickle": "32"}.get(key, "37")
        lines.append("  %s  %s  %s" % (info["emoji"], _bar(code, color), info["label"]))
    lines.append("  🍞  %s  下层面包" % _bar("33", color))
    del bun, bun_color

    if not layers and not onions:
        lines.append(paint("  （今天还没有提交，先来两片面包垫垫）", "2", color))

    lines.append("")
    lines.append(
        "  %s 次提交 · %s / %s 行 · %s 个文件"
        % (
            _number(int(stats.get("commits", 0))),
            paint("+" + _number(int(stats.get("insertions", 0))), "32", color),
            paint("-" + _number(int(stats.get("deletions", 0))), "31", color),
            _number(int(stats.get("files", 0))),
        )
    )
    lines.append(
        "  %s 个坑 · ≈ %s kcal · 高度 %s px"
        % (
            _number(int(stats.get("markers", 0))),
            _number(int(burger.get("calories", 0))),
            _number(int(burger.get("height", 0))),
        )
    )
    if color:
        lines.append(paint("  想看画出来的汉堡：burger card", "2", False))
    return "\n".join(lines)


def format_ingredients(burger: Dict[str, object], color: bool = True) -> str:
    rows = []
    for item in burger.get("ingredients", []):  # type: ignore[union-attr]
        rows.append(
            "  %s  %-6s ×%d" % (item["emoji"], item["label"], int(item["count"]))
        )
    if not rows:
        return "  今天只有面包，没有夹心。"
    return "\n".join(rows)
