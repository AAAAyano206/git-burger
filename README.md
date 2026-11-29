<p align="center">
  <img src="burger.svg" alt="今天的汉堡" width="760">
</p>

# 🍔 git-burger

每次提交都是一层食材：写得越多，汉堡越高。

[![test](https://github.com/AAAAyano206/git-burger/actions/workflows/test.yml/badge.svg)](https://github.com/AAAAyano206/git-burger/actions/workflows/test.yml)
[![card](https://github.com/AAAAyano206/git-burger/actions/workflows/burger-card.yml/badge.svg)](https://github.com/AAAAyano206/git-burger/actions/workflows/burger-card.yml)
[![release](https://img.shields.io/github/v/release/AAAAyano206/git-burger?label=release&color=ff69b4)](https://github.com/AAAAyano206/git-burger/releases)

一个玩具，但真的能看出今天干了多少活：

```
🍔 2026-11-28 的汉堡
  🍞  ━━━━━━━━━━━━━━━━━━━━━━  上层面包 · 7 粒芝麻
  🧅  ━━━━━━━━━━━━━━━━━━━━━━  洋葱
  🧅  ━━━━━━━━━━━━━━━━━━━━━━  洋葱
  🍅  ━━━━━━━━━━━━━━━━━━━━━━  番茄
  🥬  ━━━━━━━━━━━━━━━━━━━━━━  生菜
  🧀  ━━━━━━━━━━━━━━━━━━━━━━  芝士
  🥩  ━━━━━━━━━━━━━━━━━━━━━━  牛肉饼
  🍞  ━━━━━━━━━━━━━━━━━━━━━━  下层面包

  4 次提交 · +8 / -1 行 · 3 个文件
  2 个坑 · ≈ 327 kcal · 高度 196 px
```

## 安装

```bash
pipx install git+https://github.com/AAAAyano206/git-burger
# 或者
uv tool install git+https://github.com/AAAAyano206/git-burger
```

## 用法

在任意 git 仓库里：

```bash
burger          # 今天的汉堡
burger card     # 画成 burger.svg
burger ingredients   # 只看食材清单
burger json     # 原始数据（提交、行数、坑）
```

| 参数 | 说明 |
| --- | --- |
| `--repo PATH` | 指定仓库（默认当前目录） |
| `--date YYYY-MM-DD` | 看某一天的汉堡 |
| `--no-color` | 终端里不要颜色 |

`burger card -o x.svg` 可以改输出文件名；卡片的日期跟随 `--date`。

## 食材怎么来

| 提交类型 | 食材 |
| --- | --- |
| `feat` / `add` | 🥩 牛肉饼 |
| `fix` / `bugfix` | 🧀 芝士 |
| `docs` | 🥬 生菜 |
| `test` | 🍅 番茄 |
| `refactor` / `perf` | 🥓 培根 |
| `chore` / `ci` / `build` | 🥒 酸黄瓜 |
| 其它 | 🥩 牛肉饼 |

具体规则：

- 每次提交贡献一层，最多 7 层；汉堡越叠越高
- 当天新增超过 300 行，额外挤一片牛肉饼（最多 2 片）
- 删掉的代码比新增的多、且超过 50 行，加一片生菜奖励「清理」
- 提交新增的注释行里出现 `TODO` / `FIXME` / `HACK` / `XXX`，就加一圈洋葱（最多 3 圈）
- 卡片上的芝麻数量随提交数变化，纯装饰

「高度」是把每层的厚度加起来（面包 + 食材 + 洋葱），单位是像素；「kcal」是个玩笑，不用当真。

## 统计整个账号（可选）

默认只看当前仓库。想叠「今天一整天写了什么」，加上 `--github`：

```bash
burger --github AAAAyano206 show
burger --github AAAAyano206 card -o burger.svg
```

会通过 GitHub API 拉取该账号当天的提交（公开仓库，UTC 日界），
`GITHUB_TOKEN` 可选，有它请求额度更高。

## 每天自动更新卡片

`.github/workflows/burger-card.yml` 每天北京时间 23:30 跑一次：在当前仓库生成 `burger.svg`，变了就由 bot 提交一次（`[skip ci]`）。也可以手动触发。

想放到自己的仓库里：copy 这个 workflow，再在 README 顶部加一张 `burger.svg` 的图就行。

## 数据与隐私

`git-burger` 只读 `git log` 和 `git show`，**不写任何文件到仓库**（除非你自己指定 `burger card -o`）。云端 Action 里跑的时候，卡片是按 Actions 运行环境的时间算「今天」。

## 开发

```bash
uv venv .venv
uv pip install --python .venv/bin/python -e . pytest
.venv/bin/python -m pytest -q
```

结构：

```
gitburger/
├── git_utils.py   # 读 git：某天的提交、增删行数、TODO 计数
├── core.py        # 提交 → 食材 → 汉堡
├── render.py      # 终端里的汉堡
├── card.py        # 760×540 的 SVG 卡片
└── cli.py         # burger show/card/json/ingredients
```

## 发版

1. 改 `pyproject.toml` 和 `gitburger/__init__.py` 的版本号，在 `CHANGELOG.md` 顶部补一段 `## v0.2.0`
2. `git tag -a v0.2.0 -m "v0.2.0" && git push origin v0.2.0`
3. `release` 工作流会自动跑测试、构建 wheel/sdist，并按 CHANGELOG 生成中文 Release

要重发已有版本，就在 Actions 里手动跑 `release`、填上 tag——会更新那次 Release 的说明和附件。

小坑：别把 tag 打在 `[skip ci]` 的 bot 卡片提交上——GitHub 会跳过那次 push 的所有工作流，Release 就不会出现（咱踩过一次）。

## License

MIT
