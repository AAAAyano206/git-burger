"""把汉堡画成一张 760×540 的 SVG 卡片。"""

from __future__ import annotations

from typing import Dict, List

from .core import LAYERS

WIDTH = 760
HEIGHT = 540
CX = 208
BOTTOM = 462


def _esc(text: str) -> str:
    return (
        str(text)
        .replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
    )


def _number(value: int) -> str:
    return "{:,}".format(value)


def _layer_rect(y: float, height: float, fill: str, dark: str, half: float = 82.0) -> str:
    return (
        '<g>'
        '<rect x="%s" y="%s" width="%s" height="%s" rx="8" fill="%s"/>'
        '<rect x="%s" y="%s" width="%s" height="2" rx="1" fill="#ffffff" opacity="0.28"/>'
        '<rect x="%s" y="%s" width="%s" height="3" rx="1.5" fill="%s" opacity="0.45"/>'
        '</g>'
        % (
            CX - half, y, half * 2, height, fill,
            CX - half + 8, y + 2, half * 2 - 16,
            CX - half + 8, y + height - 5, half * 2 - 16, dark,
        )
    )


def _onion_layer(y: float) -> str:
    parts = ['<g>']
    for offset, radius in ((-34, 22), (34, 22), (0, 26)):
        parts.append(
            '<ellipse cx="%s" cy="%s" rx="%s" ry="9" fill="#c9a7e0" opacity="0.92"/>'
            '<ellipse cx="%s" cy="%s" rx="%s" ry="6" fill="#f6efff" opacity="0.9"/>'
            % (CX + offset, y + 10, radius, CX + offset, y + 10, radius - 6)
        )
    parts.append('</g>')
    return "".join(parts)


def _top_bun(y: float, sesame: int) -> str:
    parts = [
        '<path d="M %s %s C %s %s %s %s %s %s Z" fill="#e8a851"/>'
        % (CX - 86, y, CX - 86, y - 52, CX + 86, y - 52, CX + 86, y),
        '<path d="M %s %s C %s %s %s %s %s %s" stroke="#f7c987" stroke-width="3" fill="none" opacity="0.75"/>'
        % (CX - 66, y - 18, CX - 40, y - 40, CX + 40, y - 40, CX + 66, y - 18),
    ]
    seeds = [
        (-52, -24, -18), (-22, -34, 8), (10, -36, 24), (40, -30, -8),
        (58, -14, 16), (-62, -8, 6), (28, -12, -20), (0, -20, 0),
        (-38, -12, 30), (54, -26, 12), (-8, -30, -32), (18, -8, 22),
    ]
    for index, (dx, dy, angle) in enumerate(seeds[: max(0, min(12, sesame))]):
        parts.append(
            '<ellipse cx="%s" cy="%s" rx="4.2" ry="2.4" fill="#fff1d2" '
            'transform="rotate(%s %s %s)" opacity="0.95"/>'
            % (CX + dx, y + dy, angle, CX + dx, y + dy)
        )
    return "".join(parts)


def build_svg(burger: Dict[str, object], repo: str) -> str:
    layers: List[str] = list(burger.get("layers", []))  # type: ignore[arg-type]
    onions: List[str] = list(burger.get("onion_layers", []))  # type: ignore[arg-type]
    stats = burger.get("stats", {})
    date = _esc(str(burger.get("date", "")))
    commits = int(stats.get("commits", 0))  # type: ignore[union-attr]

    parts: List[str] = []
    add = parts.append
    add('<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" viewBox="0 0 %d %d">' % (WIDTH, HEIGHT, WIDTH, HEIGHT))
    add(
        '<defs>'
        '<linearGradient id="bg" x1="0" y1="0" x2="0" y2="1">'
        '<stop offset="0" stop-color="#fff9ef"/>'
        '<stop offset="0.55" stop-color="#ffeede"/>'
        '<stop offset="1" stop-color="#ffe0c4"/>'
        '</linearGradient>'
        '<radialGradient id="warm" cx="0.2" cy="0.1" r="0.9">'
        '<stop offset="0" stop-color="#fff3d6" stop-opacity="0.9"/>'
        '<stop offset="1" stop-color="#fff3d6" stop-opacity="0"/>'
        '</radialGradient>'
        '<linearGradient id="bun" x1="0" y1="0" x2="0" y2="1">'
        '<stop offset="0" stop-color="#f0b262"/>'
        '<stop offset="1" stop-color="#d99443"/>'
        '</linearGradient>'
        '</defs>'
    )
    add('<rect width="%d" height="%d" fill="url(#bg)"/>' % (WIDTH, HEIGHT))
    add('<rect width="%d" height="%d" fill="url(#warm)"/>' % (WIDTH, HEIGHT))

    # 页眉
    add(
        '<text x="48" y="46" font-family="ui-monospace, SFMono-Regular, Menlo, monospace" '
        'font-size="13" letter-spacing="4" fill="#a08563">git-burger</text>'
    )
    add(
        '<text x="712" y="46" text-anchor="end" font-family="ui-monospace, SFMono-Regular, Menlo, monospace" '
        'font-size="12" letter-spacing="2" fill="#a08563">%s · %d 次提交</text>' % (date, commits)
    )
    add('<line x1="48" y1="64" x2="712" y2="64" stroke="#e2cdaf" stroke-width="1"/>')

    # 盘子 + 阴影
    add('<ellipse cx="%d" cy="472" rx="132" ry="13" fill="#8a6a4a" opacity="0.13"/>' % CX)
    add('<ellipse cx="%d" cy="470" rx="96" ry="8" fill="#8a6a4a" opacity="0.10"/>' % CX)

    y = float(BOTTOM)
    # 下层包
    y -= 34
    add('<rect x="%d" y="%s" width="176" height="34" rx="16" fill="url(#bun)"/>' % (CX - 88, y))
    add('<rect x="%d" y="%s" width="160" height="3" rx="1.5" fill="#f8d9a8" opacity="0.8"/>' % (CX - 80, y + 3))

    for key in layers:
        info = LAYERS[key]
        height = float(info["height"])
        y -= height
        if key == "lettuce":
            add(_layer_rect(y, height, "#7fbf5a", "#63a144", 86))
            for dx in (-66, -40, -14, 12, 38, 64):
                add('<circle cx="%d" cy="%s" r="7" fill="#8ccb66"/>' % (CX + dx, y + height - 2))
        elif key == "cheese":
            add(_layer_rect(y, height, "#f6bf45", "#dda22c", 88))
            add('<rect x="%d" y="%s" width="16" height="9" rx="4.5" fill="#f6bf45"/>' % (CX - 62, y + height - 3))
            add('<rect x="%d" y="%s" width="14" height="11" rx="5" fill="#f6bf45"/>' % (CX + 44, y + height - 3))
        else:
            add(_layer_rect(y, height, str(info["color"]), str(info["dark"])))

    for _ in onions:
        y -= 18
        add(_onion_layer(y))

    # 上层包
    add(_top_bun(y, int(burger.get("sesame", 0))))

    # 右侧信息
    px = 352
    add(
        '<text x="%d" y="118" font-family="PingFang SC, Noto Sans CJK SC, sans-serif" '
        'font-size="30" font-weight="700" fill="#3a2a1c">今日汉堡</text>' % px
    )
    add(
        '<text x="%d" y="146" font-family="PingFang SC, Noto Sans CJK SC, sans-serif" '
        'font-size="13" fill="#8a7259">%s · %d 个文件 · 高度 %s px</text>'
        % (px, date, int(stats.get("files", 0)), _number(int(burger.get("height", 0))))
    )
    add(
        '<text x="%d" y="196" font-family="ui-monospace, SFMono-Regular, Menlo, monospace" '
        'font-size="21" fill="#4a7c3f">+%s</text>' % (px, _number(int(stats.get("insertions", 0))))
    )
    add(
        '<text x="%d" y="196" font-family="ui-monospace, SFMono-Regular, Menlo, monospace" '
        'font-size="21" fill="#b4503a">-</text>' % (px + 138)
    )
    add(
        '<text x="%d" y="196" font-family="ui-monospace, SFMono-Regular, Menlo, monospace" '
        'font-size="21" fill="#b4503a">%s</text>' % (px + 152, _number(int(stats.get("deletions", 0))))
    )
    markers = int(stats.get("markers", 0))
    pit_text = "没有坑，今天不用加洋葱" if not markers else "%d 个坑（TODO / FIXME），做成洋葱" % markers
    add(
        '<text x="%d" y="222" font-family="PingFang SC, Noto Sans CJK SC, sans-serif" '
        'font-size="13" fill="#8a7259">%s</text>' % (px, pit_text)
    )

    row_y = 272
    ingredients = list(burger.get("ingredients", []))  # type: ignore[arg-type]
    if ingredients:
        for item in ingredients:
            add('<circle cx="%d" cy="%d" r="6" fill="%s"/>' % (px + 6, row_y - 4, item["color"]))
            add(
                '<text x="%d" y="%d" font-family="PingFang SC, Noto Sans CJK SC, sans-serif" '
                'font-size="14" fill="#4a3626">%s × %d</text>'
                % (px + 22, row_y, _esc(str(item["label"])), int(item["count"]))
            )
            row_y += 30
    else:
        add(
            '<text x="%d" y="%d" font-family="PingFang SC, Noto Sans CJK SC, sans-serif" '
            'font-size="14" fill="#9b866d">今天还没有提交，只有两片面包。</text>' % (px, row_y)
        )

    add('<line x1="%d" y1="446" x2="712" y2="446" stroke="#e2cdaf" stroke-width="1"/>' % px)
    add(
        '<text x="%d" y="474" font-family="PingFang SC, Noto Sans CJK SC, sans-serif" '
        'font-size="13" fill="#8a7259">≈ %s kcal</text>' % (px, _number(int(burger.get("calories", 0))))
    )
    add(
        '<text x="712" y="474" text-anchor="end" font-family="PingFang SC, Noto Sans CJK SC, sans-serif" '
        'font-size="13" fill="#8a7259">%d 层食材</text>' % (len(layers) + len(onions))
    )

    add(
        '<text x="48" y="512" font-family="ui-monospace, SFMono-Regular, Menlo, monospace" '
        'font-size="12" fill="#a08563">git-burger · 每层都是一次提交</text>'
    )
    add(
        '<text x="712" y="512" text-anchor="end" font-family="ui-monospace, SFMono-Regular, Menlo, monospace" '
        'font-size="12" fill="#a08563">%s</text>' % _esc(repo)
    )
    add('</svg>')
    return "\n".join(parts)


def write_svg(path: str, burger: Dict[str, object], repo: str) -> None:
    with open(path, "w", encoding="utf-8") as handle:
        handle.write(build_svg(burger, repo))
