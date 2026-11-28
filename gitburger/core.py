"""把提交翻译成食材，再把食材叠成汉堡。"""

from __future__ import annotations

import datetime as dt
import re
from collections import Counter
from typing import Dict, List, Sequence

MAX_COMMIT_LAYERS = 7
MAX_EXTRA_PATTIES = 2
MAX_ONIONS = 3
BASE_HEIGHT = 78

# 食材：名字、emoji、主色、暗色、在卡片里的厚度
LAYERS: Dict[str, Dict[str, object]] = {
    "patty": {"label": "牛肉饼", "emoji": "🥩", "color": "#8a4b2f", "dark": "#6d3a23", "height": 26},
    "cheese": {"label": "芝士", "emoji": "🧀", "color": "#f6bf45", "dark": "#dda22c", "height": 20},
    "bacon": {"label": "培根", "emoji": "🥓", "color": "#c46a3a", "dark": "#a8552b", "height": 20},
    "tomato": {"label": "番茄", "emoji": "🍅", "color": "#e4573d", "dark": "#c2452f", "height": 18},
    "lettuce": {"label": "生菜", "emoji": "🥬", "color": "#7fbf5a", "dark": "#63a144", "height": 18},
    "pickle": {"label": "酸黄瓜", "emoji": "🥒", "color": "#93b84a", "dark": "#789a38", "height": 16},
    "onion": {"label": "洋葱", "emoji": "🧅", "color": "#c9a7e0", "dark": "#a884c2", "height": 18},
}

KIND_LAYER = {
    "feat": "patty",
    "feature": "patty",
    "add": "patty",
    "fix": "cheese",
    "bugfix": "cheese",
    "docs": "lettuce",
    "doc": "lettuce",
    "test": "tomato",
    "tests": "tomato",
    "refactor": "bacon",
    "perf": "bacon",
    "chore": "pickle",
    "build": "pickle",
    "ci": "pickle",
}

STACK_ORDER = ["patty", "cheese", "bacon", "tomato", "lettuce", "pickle"]


def classify(subject: str) -> str:
    """从提交信息里认类型，认不出就算 other。"""

    text = (subject or "").strip().lower()
    head = re.split(r"[:：]", text, maxsplit=1)[0].strip()
    head = re.sub(r"\(.*?\)", "", head).strip()
    return head if head in KIND_LAYER else "other"


def layer_for(subject: str) -> str:
    return KIND_LAYER.get(classify(subject), "patty")


def build(commits: Sequence[Dict[str, object]], day: dt.date) -> Dict[str, object]:
    """今天的提交 → 一个汉堡。"""

    layers: List[str] = [layer_for(str(commit["subject"])) for commit in commits[:MAX_COMMIT_LAYERS]]
    insertions = sum(int(commit.get("insertions", 0)) for commit in commits)
    deletions = sum(int(commit.get("deletions", 0)) for commit in commits)
    files = set()
    for commit in commits:
        files.update(commit.get("files", []))  # type: ignore[arg-type]
    markers = sum(int(commit.get("markers", 0)) for commit in commits)

    extra_patties = min(MAX_EXTRA_PATTIES, insertions // 300)
    layers.extend(["patty"] * extra_patties)

    # 删得比写得多，说明今天在清理，奖励一片生菜
    if deletions > insertions and deletions >= 50:
        layers.append("lettuce")

    onions = min(MAX_ONIONS, markers)
    onion_layers = ["onion"] * onions

    counts = Counter(layers)
    ingredients = []
    for key in STACK_ORDER:
        if counts.get(key):
            info = LAYERS[key]
            ingredients.append(
                {
                    "key": key,
                    "label": info["label"],
                    "emoji": info["emoji"],
                    "color": info["color"],
                    "count": counts[key],
                }
            )
    if onions:
        info = LAYERS["onion"]
        ingredients.append(
            {
                "key": "onion",
                "label": info["label"],
                "emoji": info["emoji"],
                "color": info["color"],
                "count": onions,
            }
        )

    height = BASE_HEIGHT + sum(int(LAYERS[key]["height"]) for key in layers + onion_layers)
    calories = (
        120
        + insertions * 2
        + deletions
        + 40 * len(layers)
        + 15 * onions
    )
    sesame = min(12, 3 + len(commits))

    return {
        "date": day.isoformat(),
        "layers": layers,
        "onion_layers": onion_layers,
        "onions": onions,
        "ingredients": ingredients,
        "height": height,
        "calories": calories,
        "sesame": sesame,
        "stats": {
            "commits": len(commits),
            "insertions": insertions,
            "deletions": deletions,
            "files": len(files),
            "markers": markers,
        },
    }
