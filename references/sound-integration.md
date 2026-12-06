# 音频与音效管线集成（Sound-Skills 完整版）

目录：适用边界 → 三段式分工 → 选材与合成纪律 → 与口播剪辑时间线混音 → 交付核验。本指南将本地已安装的升级版 `Sound-Skills`（`sfx-sources`、`procedural-audio`、`audio-mixing`，来源 `sxhzju/sound` 2026-11-15 完整版）整合进真人实拍口播制作流程。

## 适用边界（与全局声效红线对齐）

- **允许使用范围**：**真人实拍口播视频**、**纯代码渲染 MG / 动态字幕（`kinetic-captions`）**，以及插入真人口播中的**无声 B-roll**（如 `gbro-collage-broll` 输出的无声纸拼贴视频）。
- **严格禁止范围**：若口播片中穿插了**AI 视频模型生成的原生有声叙事镜头**（Seedance / Omni / H3 / Veo 等），该镜头区段严禁后期贴片覆盖声效，必须保留原生模型音轨（见全局规则 `video-native-sfx-only.md`）。
- **只分析 / 写改稿阶段**：不下载音效、不合成音频、不执行混音；进入 `plan` 可规划音效点位表（标注剪后 token 与信息目的），`produce` 才实际拉取/合成与混音。

## 三个本地子 Skill 的协同分工

三个子 Skill 均已安装于本机全局 Skills 目录（`~/.gemini/config/skills/` 与 `~/.claude/skills/`）：

| 子 Skill | 职责 | 典型口播用途 | 本地脚本入口 |
|---|---|---|---|
| `sfx-sources` | 从 Pixabay / Freesound / Mixkit / Kenney 检索并下载免费真实音效 | 翻纸/撕纸（配 `vox-paper-rip` / 纸拼贴）、轻扫 whoosh（转场）、玻璃/裂纹 impact（配 `split-crack` 裂开字幕）、克制 UI 点击（配数据/图卡） | `<skills_root>/sfx-sources/scripts/sfx.py` |
| `procedural-audio` | 用 Python（及可选 Surge XT / sfizz / SFZ 音源）离线程序化生成音乐与音效 | 精确对齐节奏的 riser / sub-drop / stinger / 极简铺底氛围（首次使用按其 `references/setup.md` 配好 venv 依赖） | `<skills_root>/procedural-audio/scripts/audio_kit.py` |
| `audio-mixing` | 用 FFmpeg / ffprobe 做均衡、压缩、闪避、多轨求和与响度规范化 | 人声主轨清理、BGM 自动闪避（sidechain ducking）、点位 SFX 精确对齐、两遍 `loudnorm` 达标交付 | 纯 FFmpeg/ffprobe 流程（零额外包依赖） |
| `reelcue`（已与 Hypit 协同） | 参考片风格原创配乐、节拍锁相编曲、SampleRadar/Freesound CC0 素材抓取与 `-14 LUFS` 混音 | 需要强音乐性配乐/参考片风格复刻的口播开场、专题片、MG/宣传片；直接读取剪后 `edit.json` 与干净人声轨 | `~/.agents/skills/reelcue/scripts/hypit_bridge.py` + `cue.py` |

> 原生听审原则：在具备原生音频/视频理解能力的多模态环境（可直接用 `read_file` 听 `.wav`/`.mp3`/`.mp4`）中，模型应**亲自听审**候选音效、编曲小样与混音成片以判断音色质感、材质贴合度与人声清晰度；上述脚本与响度仪表（`ebur128`、`chroma_compatibility_score`、`librosa.yin` 等）作为数学化辅助校验与防错护栏，不再把所有已听成片一律机械标为“盲混待听审”。

> 路径提示：四个本地音频 Skill（`sfx-sources`、`procedural-audio`、`audio-mixing`、`reelcue`）均已统一联接至 `~/.agents/skills/`（同时在 `~/.gemini/config/skills/` 与 `~/.claude/skills/` 可见），并由统一桥接脚本 `~/.agents/skills/reelcue/scripts/hypit_bridge.py` 串联：`prepare --clean-voice`（人声清理+精确对白区间）、`probe-sfx`（测峰值偏移与尾音）、`render-fx`（合并外部短音效 + `procedural-audio` 扫频/低频下坠，并支持 `forbidden_windows` 拦截 AI 原生镜头）、`mix-ffmpeg`（轻量口播 `-16 LUFS` 两遍线性 `loudnorm` 总混）及 `export-ducked`（回流 Hypit Studio）。

## 口播音效设计纪律（宁缺毋滥）

1. **人声永远是唯一主角**：音效只服务于**结构转换、视觉冲击落点、情绪锚点**，绝不每句话都贴音效，绝不盖过口播辅音和自然气口。
2. **与剪后语义事件绑定**：所有音效触发时间必须取自剪后 `edit.json` 的真实 `tokens` 或 `kinetic-captions` / `scenes.json` 的精确帧时刻，严禁凭字数猜秒数。
3. **先看时长与许可再下载**：
   - 使用 `sfx-sources` 优先走 `Pixabay（高赞、免署名） → Freesound（高下载量 + 读 uploader 描述判音质，商用必须 --license cc0|by，严禁 BY-NC） → Mixkit → Kenney（UI 音效首选）`；
   - 选中的素材必须用 `ffprobe` 检查实际时长、尾部衰减与能量分布（避免挑到一个 3 秒轰鸣拖尾的 "thud" 盖住下一句台词）。
4. **与炫酷动态字幕联动建议**：
   - `split-crack`（文字裂开）→ 短促清脆裂响 / 纸张撕裂 / 轻量晶体冲击（时长 ≤ 0.35s，触发帧提前 1–2 帧）；
   - `vox-paper-rip`（纸条拍屏）→ 实体纸张拍桌 / 荧光笔刷纸声（paper slap / marker swipe）；
   - `glitch-slice`（故障切片）→ 极短电子切片 / 静电脆响（≤ 0.25s，电平压低至人声下 -14 到 -18 dB）；
   - `impact-slam`（重磅砸屏）→ 低频闷击 + 干净收尾（避免长混响拖泥带水）；
   - `karaoke-pop`（逐词弹跳）→ **默认不逐词配音**（连续啵啵声极其吵闹），仅在整句/段落重点词可配极轻一次提示音。

## 推荐本地执行步骤

### 1. 检索并下载候选短音效

```bash
S="$HOME/.gemini/config/skills/sfx-sources/scripts/sfx.py"
python "$S" pixabay "paper rip short" --urls
python "$S" freesound "subtle whoosh transition" --license cc0 --urls
python "$S" kenney interface-sounds
python "$S" get ./project/sfx fs:<id1> px:<id2>
```

（若需要离线程序化合成过渡音/铺底，先确认 `procedural-audio` 虚拟环境已按其 `references/setup.md` 装好 `soundfile` 等依赖，再通过 `audio_kit.py doctor / find / probe / check` 验证频谱与逐拍响度。）

### 2. 按 `audio-mixing` 规范进行 FFmpeg 混音

执行前务必保留原始粗剪音轨 `roughcut.mp4` 不覆盖，中间轨使用浮点 WAV：

1. **探测与测量**：用 `ffprobe` 核对采样率/声道，用 `ffmpeg -af ebur128=peak=true` 测量人声基准 LUFS 与 True Peak。
2. **人声清理（克制处理）**：
   - 高通滤波去除低频空调/喷麦隆隆声（约 70–90 Hz `highpass`，不伤基频）；
   - 仅在明显浑浊（200–500 Hz）、刺耳（2–5 kHz）或齿音过重（5–9 kHz）时做 1–3 dB 精细削减；
   - 温和动态压缩（`acompressor`，约 2:1 起步，保留自然呼吸与语感起伏）。
3. **音效与配乐叠合**：
   - 使用 `adelay`（毫秒级，对齐剪后 `edit.json` 毫秒时刻）+ `volume` + 短淡入淡出放置各条短音效（通常比人声低 10–18 dB，视瞬态尖锐度而定）；
   - 若用户明确提供或要求了背景音乐，使用 `sidechaincompress` 让人声自动压低配乐，并留约 6 dB 总线余量；
   - 使用 `amix=inputs=N:normalize=0:duration=first` 显式电平求和（避免 `normalize=1` 导致音量随轨数跳变）。
4. **最终响度规范化与复测**：
   - 交付标准默认 **-16 LUFS-I、True Peak ≤ -1 dBTP、48 kHz**（短视频通用高安全标准；横屏长片/B站财经解说可用 **-14 LUFS**，内置 `engines/wallstreet/scripts/mix.py <dir> --lufs -14|-16 --two-pass --check` 已原生支持原声插段 `inserts` 与两遍线性 `loudnorm`）；
   - 音效密度纪律：整片短音效约 **30 个/分钟**，只点在形态切换、拍桌撞击（提前 2 帧）、荧光笔起笔（提前 1 帧）、大数落定处；默认不擅自加背景音乐（仅使用用户自带本地曲目或明确授权的 `reelcue` 编曲）；
   - 执行 **两遍 `loudnorm`**（第一遍测 `measured_I / LRA / TP / thresh / offset`，第二遍回填参数并使用线性模式）；
   - 导出后再次运行 `ffprobe` + `ebur128=peak=true` 核验真实响度、峰值与时长，并在具备原生音频理解能力时亲自听审确认齿音、气口自然度与主观听感。
