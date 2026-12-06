# Vox 风格纸拼贴 B-roll 集成（gbro-collage-broll）

目录：何时接入 → 审批门禁与成本边界 → 语义时间槽对接 → 剪辑合成与验收。将 `gbro-collage-broll`（半调纸拼贴视频生成 Skill）作为口播抽象观点句与高能隐喻段的可选 B-roll 生成后端，不接管原声、粗剪切点与总时间线。

## 何时使用纸拼贴 B-roll

| 口播内容类型 | 推荐路径 | 说明 |
|---|---|---|
| 普通稳定讲述、真诚分享 | 保留真人画面 + 景别硬切 / 基础字幕 | 不强行塞 B-roll |
| 数据图、文献原文荧光笔、对比表、因果路径、新闻剪报墙 | **内置 Vox 编辑部纸媒 MG（[vox-mg-engine.md](vox-mg-engine.md)）** 或 Wallstreet 引擎 | 100% 确定性、4K 印刷清晰字形、零生成费、真证据优先 |
| 约 4–6 秒的**抽象观点句、反常识比喻、机制隐喻** | **`gbro-collage-broll` 纸拼贴组装 B-roll** | 把代码画不出的抽象口播压成一个编辑风半调纸拼贴视觉隐喻（Vox 杂志拼贴质感） |
| 需要单句强冲击但不想离开真人 | **炫酷动态字幕（`kinetic-captions`）** | 例如 `vox-paper-rip` / `split-crack`，保留真人画面同时强化视觉记忆 |

## 本地依赖与强制三阶段审批

本 Skill 不复制 `gbro-collage-broll` 源码或密钥，直接协同本机已安装的独立 Skill（位于 `~/.gemini/config/skills/gbro-collage-broll/` 或 `~/.claude/skills/gbro-collage-broll/`）。

- **分析与方案阶段（`analysis` / `plan`）**：只标出适合做纸拼贴 B-roll 的口播段落与初步视觉隐喻，**严禁生成静帧或调用视频模型**。
- **进入制作阶段（`produce`）后，必须严格走完三阶段审批门禁**：
  1. **Gate 1（隐喻确认）**：为每个目标段落提交核心意思、情绪、一句话视觉命题、3–6 个关键物件、建议底色/点色、组装顺序 → 停下等用户确认。
  2. **Gate 2（静帧确认）**：隐喻通过后才生成最终彩色拼贴静帧（可通过 `image-generator` / 内置生图工具生成，并输出编号联系表）→ 停下等用户确认。
  3. **Gate 3（视频生成与 QA）**：静帧确认后，调用 `gbro-collage-broll/scripts/generate_video.py`，默认锁定 `gemini-omni-flash-preview` 生成 5 秒首尾帧组装动画（仅用户明确指定时才换模型），并强制剥离音轨输出无声 `final-5s-noaudio.mp4` 及联系表 / 末帧对比 QA。

> 注意：在 Antigravity 环境下若缺少 Codex 内置 `image_gen`，Gate 2 直接使用 Antigravity 的 `image-generator` 子代理或用户提供的静帧图；视频生成前先确认本机 `GEMINI_API_KEY`、Python >=3.10、`google-genai` 与 `ffmpeg` 就绪。

## 与口播语义槽（`scenes.json`）对接

`gbro-collage-broll` 交付的无声 MP4（默认 9:16、720×1280、5s、24fps、无声）直接挂入 `write-edit-talking-head` 的剪后语义槽：

1. **用剪后 token 锁窗口**：从 `edit.json` 中选出约 4–6 秒的观点句区间 `first` ~ `last`，绝不搬用原片粗剪前的秒数。
2. **帧率与画幅对齐**：若口播主时间线为 30fps（或 1080×1920），挂入 Hypit `scenes.json` 时由 `<mediaop:Normalize>` 自动对齐工程时钟；若用 FFmpeg 直接合片，先显式缩放/帧率对齐并裁切或定格尾帧（禁止默默变速拉长口播）。
3. **主次画面布局**：
   - 全屏覆盖（`frame: [0, 0, 1, 1]`）：适合 4–5 秒完整观点切出，配合下方动态字幕或基础字幕，切出后回到真人；
   - 上半区画中画/卡片窗（例如 `frame: [0.05, 0.06, 0.95, 0.62]`）：需结合真人头位与字幕安全区逐帧核对，不遮脸、不遮字幕。
4. **避免文字打架**：`gbro-collage-broll` 严禁画面内出现文字/字幕，因此拼贴窗口内可安全叠放口播基础字幕或 `kinetic-captions` 重点动效字，且无需额外加重复的 Hypit `label`。

`scenes.json` 挂载示例：

```json
[
  {
    "id": "vox-metaphor-01",
    "first": "w00032",
    "last": "w00049",
    "label": "",
    "frame": [0.0, 0.0, 1.0, 1.0],
    "media": "/path/project/broll/01-metaphor/omni/run-v01/final-5s-noaudio.mp4"
  }
]
```

## 声音与验收边界

- `gbro-collage-broll` 默认剥离生成音频输出无声 MP4，**真人口播原声持续贯穿**，不受画面切出影响。
- 如需在拼贴纸片进入、切镜或关键动效落点处补克制的翻纸/轻扫音效，仅限真人实拍口播时间线内经 `sound-integration.md` 处理（不触碰 AI 有声叙事镜头红线）。
- 验收时必须查看该窗口的**切入帧、组装中段、尾帧落定、切回真人帧**，确认无假文字、无裁脸、无字幕重叠。
