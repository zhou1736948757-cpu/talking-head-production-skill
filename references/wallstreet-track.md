# Wallstreet / 小Lin说精装口播与解说引擎（`engines/wallstreet/`）

目录：何时选用 → 横屏 vs 竖屏速查 → 粗剪后一键接入流程 → 真素材取证与抠像工具 → 详细参考索引。

本引擎整合自 `wallstreet-explainer`（横屏 16:9 35 场景 + 主持人 7 种形态；竖屏 9:16 29 `v-` 场景 + 20 `vp-` 精装组件与 4 种真实道具动画），适合**财经/科技/商业深度解读、高密度真实证据挂墙、9:16 竖屏小Lin说风格包装，以及无真人出镜的纯配音动效解读片**。

---

## 一、先选画幅与模式

| 需求 | 走哪套 | 必读详细文档 |
|---|---|---|
| **竖屏 9:16**（小红书/抖音/视频号，有真人或无真人都可用同一份镜头表） | 默认用 **精装组件 `vpro`（20 个 `vp-` 组件 + 4 种真道具动画）**，按口播画面自动提取单一强调色家族 | [engines/wallstreet/kit/VERTICAL.md](../engines/wallstreet/kit/VERTICAL.md) |
| **横屏 16:9 + 真人口播**（她在房间里讲、证据挂到头发后面、关键词身后换世界、圆窗/竖窗切换） | `host.js`（7 种形态）+ 35 个场景（含 `line` 日线、`chain` 因果链） | [references/wallstreet/presenter.md](wallstreet/presenter.md) + [engines/wallstreet/kit/README.md](../engines/wallstreet/kit/README.md) |
| **横屏 16:9 + 无人出镜**（无主持人，当事人实拍抠像站在巨字前） | 模板档 33 场景 + 手写档 `film_base.js` / `moves.js` / `stage25d.js` | [references/wallstreet/rules.md](wallstreet/rules.md) + [references/wallstreet/motion.md](wallstreet/motion.md) |

> **核心纪律**：动手排镜前务必先读 [rhythm-and-pacing.md](rhythm-and-pacing.md)（真人口播段落门切换、停留 ≥3s、30s 换形态 ≤4–5 次、唯一 `hero`、景别跳差 ≥0.15）。横屏模式遵守 [references/wallstreet/rules.md](wallstreet/rules.md)（细斜纹深蓝织物底、真素材 ≥40%、占位图 0 张、酒红底 ≤1 段）。

---

## 二、真人口播：粗剪 → 精装包装全链路命令

如果拿到的是毛坯真人视频，先用 `production.py` 做气口保护可逆粗剪（**务必加 `--fps source` 保持原片帧率防卡顿**），再通过 `timeline_bridge.py` 一步接入：

```bash
# 1. 建工程（横屏去掉 --vertical；竖屏加 --vertical）
node engines/wallstreet/scripts/new_film.mjs /path/project/ws-film --vertical

# 2A. 已有粗剪 edit.json + roughcut.mp4 → 直接桥接时间线并按原片帧率抽帧（免重转写）
python scripts/timeline_bridge.py edit-to-timeline /path/project/edit.json \
  --roughcut /path/project/roughcut.mp4 \
  --out-dir /path/project/ws-film --vertical --extract-host

# 2B. 若原片已是定稿不切口播，直接离线 faster-whisper 逐字对齐
python engines/wallstreet/scripts/host_timeline.py /path/host.mp4 /path/project/ws-film/script.json /path/project/ws-film/timeline.json

# 3. 竖屏提取口播画面强调色（横屏挂墙/换世界需运行 matte.py + matte_clean.py 逐帧抠像）
python engines/wallstreet/scripts/pick_accent.py /path/project/ws-film/assets/clips/host/0030.jpg

# 4. 镜头表检查 + 三帧联系表 + 节奏审计
node engines/wallstreet/scripts/render.mjs --dir /path/project/ws-film --check
python scripts/rhythm_audit.py /path/project/ws-film/out/check.json --style wallstreet
node engines/wallstreet/scripts/render.mjs --dir /path/project/ws-film --sheet

# 5. 渲染 720p 预览 → 光流检查 → 定稿 1080p
node engines/wallstreet/scripts/render.mjs --dir /path/project/ws-film --video --h 720
python scripts/motion_check.py /path/project/ws-film/out/visual_720.mp4 --mode talking-head
node engines/wallstreet/scripts/render.mjs --dir /path/project/ws-film --video --h 1080

# 6. （可选）在爆点句叠加炫酷动态字幕（film.js 里传 subMask 避开静态字幕）
python scripts/timeline_bridge.py timeline-to-edit /path/project/ws-film/timeline.json \
  --media /path/project/ws-film/out/visual_1080.mp4 --output /path/project/ws-film/edit-for-captions.json

# 7. 混音（短音效优先用全局 sfx-sources，严禁自动配乐；短视频可用 --lufs -16 --two-pass）
python engines/wallstreet/scripts/mix.py /path/project/ws-film --lufs -14 --two-pass --check
```

---

## 三、真素材取证与抠像工具箱（所有口播轨道均可单独调用）

位于 `engines/wallstreet/scripts/`，哪怕主工程走 Vox 或 Hypit 也可随时借用：
- `footage.py`：`search` 搜片 / `get` 下片（可只下片段或音频）/ `sheet` 时间码联系表 / `scenes` 镜头切点 / `extract` 抽帧 / `wave` 查原声剪口响度。
- `snap_news.mjs`：新闻/财报网页原文截图，自动拦截广告浮层并精准量取荧光笔高亮框坐标（写入 `docs/news.json`）。
- `cut_img.py`：离线 ISNet 静图抠透明 PNG（道具、人物头像、产品图）。
- `matte.py` + `matte_clean.py` + `matte_despill.py`：实拍视频逐帧抠人 + 去杂边/记录每帧头肩中心 `cx` + 软边去溢色。
- `pick_accent.py`：从口播画面/主图自动提取协调强调色（自动排除肤色与木头色）。
- `temp_voice.py` / `timeline_stub.mjs`：无真人出镜时生成临时配音或按字数估算初始时间线。

---

## 四、原版详细参考文档索引（按需阅读）

全部保留于 `references/wallstreet/`：
- [presenter.md](wallstreet/presenter.md)：真人口播七种形态、墙上挂物坐标、景别与小Lin说节奏拆解
- [rules.md](wallstreet/rules.md)：43 条硬规则、全片配额与 33 场景“这句话 → 场景”决策表
- [thinking.md](wallstreet/thinking.md) / [motion.md](wallstreet/motion.md) / [grammar.md](wallstreet/grammar.md)：反 PPT/反 AI 动效原理、手法库与承接语法
- [style.md](wallstreet/style.md) / [opening.md](wallstreet/opening.md) / [sourcing.md](wallstreet/sourcing.md)：风格语言、开头钩子菜单、找片与原声规范
- [audio.md](wallstreet/audio.md) / [sfx_sound.md](wallstreet/sfx_sound.md) / [review.md](wallstreet/review.md) / [lessons.md](wallstreet/lessons.md)：配音剪口、真实短音效、交付自检与踩坑实录
- 视觉基准图：`engines/wallstreet/benchmarks/`（`nvda_vertical_frames.jpg`、`nvda_vertical_nohost_frames.jpg`、`vpro_gallery12.jpg`）
