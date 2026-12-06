# 音效选材与获取（融合自 sound Skill）

本模块用于为 `wallstreet-explainer` 的画面转场、卡片入场、大数字落定、荧光笔高亮、纸张翻动等视觉动作**检索并下载真实短音效（SFX）**，优先替代 `sfx_synth.py` 的合成音效。

## 严格边界（禁止生成背景音乐）

1. **只允许用于短音效（SFX）**：包括转场 `whoosh`、低沉撞击 `soft impact` / `sub drop`、柔和点击 `soft tick` / `ui click`、纸张滑动 `paper slide` / `page flip` 等。
2. **严禁生成或检索背景音乐（BGM）**：不得用本工具、合成脚本或 AI 音乐模型生成/抓取任何背景音乐、氛围底乐或完整曲目；视频如需配乐，**只允许使用用户明确提供的本地音乐文件**，否则 `sfx.json` 中不配置 `bed`。
3. **仅限本 Skill 的代码渲染 MG / 财经解说画面**：不得用于覆盖已有原生音轨的 AI 生成式剧情短片镜头。

## 命令用法

脚本位于 `scripts/sfx_freesound.py`（仅依赖 Python 标准库）：

```bash
# 搜索 CC0 真实短音效并打印试听链接
python scripts/sfx_freesound.py freesound "soft whoosh" --license cc0 --urls -n 6

# 允许 CC0 和需署名的 Attribution（商用避开 BY-NC）
python scripts/sfx_freesound.py freesound "paper slide" --license by -n 6

# 一次并发下载多条（Freesound 单连接限速 ~80 KB/s，尽量合并进一条命令）
python scripts/sfx_freesound.py get <片子目录>/sfx fs:<id1> fs:<id2> fs:<id3>
```

## 选材判断规则（没亲耳听之前靠这些信号把关）

1. **下载量与评分人数**：优先选择契合画面动作且下载量高的条目，提议时附上具体数字；**评分人数比均分更可靠**（`★4.4(380)` 远强于 `★4.9(6)`）。
2. **精读上传者描述**：描述是最接近试听的线索。看到 `built-in mic`、`made with my mouth` 直接淘汰；注明专业录音设备（Zoom、Sound Devices 等）或具体真实音源的优先。音源明显不符的再热门也拒绝。
3. **版权筛选**：默认 `--license cc0`（免署名）；若用 `BY`（`--license by`）必须在交付清单里保留 `get` 输出的作者署名；商用片一律避开 `BY-NC`。
4. **时长与能量核查**：高下载的 `thud` 可能是长达 3 秒的轰鸣。下载前先看时长列，下载后用 `ffmpeg` 检查实际时长、尾音长度与峰值位置，再按 `mix.py` 的 `peak` 与 `len` 精确裁切。
5. **需要人工试听时**：加 `--urls` 把预览链接直接列给用户挑。

## 常用动作对应的英文搜索词

| 画面动作 | 推荐英文检索词 | 建议时长 |
| :--- | :--- | :--- |
| 缩进圆窗 / 长回全屏 / 镜头横滑 | `"soft whoosh"` / `"subtle swoosh"` | 0.2–0.6s |
| 身后换世界 / 巨字立起 / 决定性大数 | `"cinematic sub impact"` / `"deep soft thud"` | 0.5–1.8s |
| 挂墙照片 / 卡片亮起 / 荧光笔划过 | `"soft ui click"` / `"subtle wooden tick"` | 0.05–0.25s |
| 新闻摊桌 / 原文入场 / 翻页 | `"paper slide"` / `"page flip soft"` | 0.2–0.6s |

**禁忌口味**（沿用 `references/audio.md`）：不用卡通金币、收银机、筹码声，不用怪异放映机声与紧张滴答声。
