---
name: write-edit-talking-head
description: 中文口播与深度解说全链路制作：写稿/改稿、分析参考、华尔街/小Lin说式量化剪辑节奏编排与光流死屏自检、气口保护原片帧率可逆粗剪、纯正 Vox 编辑部纸媒 MG 动画（12+30 混帧率/撕纸/拍桌/荧光笔/手绘抖动/左下暖纸圆窗）、Wallstreet/小Lin说精装包装（16:9 横屏 35 场景+挂墙换世界、9:16 竖屏 vpro 20 组件与真道具、支持有真人与无人出镜）、Vox 纸拼贴隐喻 B-roll（gbro-collage-broll）、炫酷动态字幕（split-crack/vox-paper-rip/glitch-slice/impact-slam/karaoke-pop）、Sound-Skills 音效混音与 Hypit 可编辑工程。用户提到口播稿、口播剪辑、口播节奏、小Lin说风格、财经/科技解读、wallstreet-explainer、Vox 动画、纸媒 MG、纸拼贴 B-roll、动态字幕、裂开字幕、排分镜/导演表、口播音效混音或口播成片时使用；先沿用已知信息，再按轻任务与制作轨道渐进加载。
---

# 口播写作、节奏与动画制作

把用户真正要讲的内容变成**说得清、节奏稳、画面高级、剪得出来**的口播或深度解说成片。只交付这次需要的部分；先跑 `python scripts/doctor.py` 可一眼确认本机工具与轨道就绪状态。

## 一、先确定任务类型（渐进加载，不堆无关上下文）

从用户和现有材料提取：主题、给谁看、平台/画幅（16:9 或 9:16）、目标时长、已有稿件、是否出镜与可用素材。已明确的信息不重问；缺失信息只有会改变方案时才问。

- **写稿或改稿**：读 [writing-and-delivery.md](references/writing-and-delivery.md)。给可直接说的正文与少量改动理由，不顺带展开后期工程。
- **审校现有稿件或成片**：只读相关参考；评估成片节奏与死屏时，直接对视频跑 `scripts/motion_check.py` 与 `scripts/strip.py` 取实证，未听音不评价表演或混音。
- **剪辑方案、分镜 / 导演表或解决“节奏不好”**：**必读 [rhythm-and-pacing.md](references/rhythm-and-pacing.md)** 与 [visual-and-editing.md](references/visual-and-editing.md)；涉及静态构图参考时按 [visual-reference-guide.md](references/visual-reference-guide.md) 实际打开对应图片再设计。所有分镜/方案必须先定「一句话主旨、全片唯一 `hero`、轻中重三档呼吸、段落门形态切换、每镜 `says` 与承接」，并用 `scripts/rhythm_audit.py` 过红线检查。
- **解释“方法从哪里来”**：查 [corpus-evidence.md](references/corpus-evidence.md)，按方法文件中的 BV 检索对应条目。

## 二、量化剪辑节奏硬骨架（所有成片必守）

详细规范与自检命令见 [rhythm-and-pacing.md](references/rhythm-and-pacing.md)，进入制作前必须先立住五条底线：

1. **段落门换形态（治窗口乱跳）**：先把口播分成「大段真人讲」与「大段证据/动画」交替块；真人的形态（全屏/挂墙/换世界/圆窗/竖窗）只在段落门上换，每种形态停留 **≥ 3.0 秒**，每 30 秒换形态 **≤ 4–5 次**，完全离开真人 **≤ 3.0 秒（短片）/ ≤ 4.5 秒（长片）**，证据连出 **≤ 3 镜**必回真人。
2. **开头与唯一高潮（治平铺直叙）**：**0.5 秒内开口**、第一帧就有主体、**开头前 4 秒只做一件事**；全片只留 **1 个最重 `hero` 镜**，重镜前必放轻镜，一段内最多 1 种大动作。
3. **不死屏微节奏**：真人全屏连讲 4–8 秒（短片 2–4 秒）靠**景别硬切（缩放差 ≥ 0.15）**或身边挂物造落点；通用/Wallstreet B-roll 每 **2–4 秒**一个落点（P75 2.4–3.0s）；Vox 纸媒 MG 每 **4–6 秒**一次结构跃迁（上限 7.0s）、**无状态变化 ≤ 2.5 秒**；撞击类动效比字音**提前 2 帧（66ms）**、荧光笔**提前 1 帧**。
4. **原片帧率粗剪（治顿挫卡顿）**：真人口播可逆粗剪一律传 `--fps source` 保持原片帧率（24fps 原片绝不硬转 30fps）。
5. **先审计再渲染**：排完镜头立刻跑 `scripts/rhythm_audit.py`；出 720p 预览后必跑 `scripts/motion_check.py` 查死屏率与定住 >2s 段落。

## 三、分析后接入制作：按视觉风格选引擎轨道

先读 [production-workflow.md](references/production-workflow.md)，确认模式为 **只分析 / 给剪辑方案 / 制作成片**。若有毛坯真人素材且剪辑策略未明，先补齐**节奏预期、呼吸/气口/情绪停顿保留程度、必留内容**（用 `scripts/production.py questions request.json` 检查缺项），确认后按授权执行可逆粗剪（`--fps source`），再用 `scripts/timeline_bridge.py` 无损桥接时间线进入对应视觉引擎：

| 制作轨道 | 适用场景与画面风格 | 必读文档与入口 |
|---|---|---|
| **轨 A｜Vox 编辑部纸媒 MG（16:9 主推）** | 深度观点/数据/文献/逻辑解说；满幅 4K 再生纸桌面、**12fps 手作 + 30fps 翻拍台混帧**、双层撕纸边、2–4 帧拍桌 Slap、油墨正片叠底、12fps 红笔抖动与荧光笔、**左下固定 Ø248 暖纸作者圆窗**（支持 4K 超采样下采样到 1080p） | [vox-mg-engine.md](references/vox-mg-engine.md) · `engines/vox/new_vox_clip.mjs` · `engines/vox/tools/check_vox.mjs` |
| **轨 B｜Wallstreet / 小Lin说精装（16:9 & 9:16 竖屏 `vpro`）** | 财经/科技/商业拆账；**竖屏 9:16 默认用 `vpro` 20 组件 + 4 种真道具动画 + 自动抽口播强调色**；横屏 16:9 支持主持人逐帧抠像（证据挂头发后/身后换世界/圆窗竖窗）+ 35 场景；**有真人出镜和无人纯配音均原生支持**；附带 `footage.py` / `snap_news.mjs` / `matte.py` / `cut_img.py` 真素材取证工具链 | [wallstreet-track.md](references/wallstreet-track.md) · `engines/wallstreet/scripts/new_film.mjs` · `engines/wallstreet/scripts/render.mjs` |
| **轨 C｜泛口播可编辑工程（Hypit + Huashu）** | 个人 IP 轻包装快剪、需要交付可编辑 `.svml/.svs/.svrun` 工程或局部白板/产品图卡动效 | [production-workflow.md](references/production-workflow.md) · [huashu-integration.md](references/huashu-integration.md) |
| **轨 D｜胡泊式深度科技/商业拆解（16:9 双挡位）** | 4–9 分钟横屏科技/AI/财报拆账或深度认知科普；**挡位 A 热点商战快切（2.5–3.6s/切） / 挡位 B 亮白学术科普慢切（5–6s/切）**、8 大可复用母组件（画内双卡/荧光文档/聊天剧场/三卡目录/小人矩阵/人群分层/辐射图/结尾 Callback）+ ReelCue 分段配乐与 Sound-Skills 音效 | [hubo-tech-explainer.md](references/hubo-tech-explainer.md) · [sound-integration.md](references/sound-integration.md) |

### 跨轨道通用增强模块（按需插拔，均不破坏原声与粗剪切点）

- **抽象隐喻 Vox 纸拼贴 B-roll**：遇到约 4–6 秒代码画不出来的抽象比喻句，读 [vox-broll-integration.md](references/vox-broll-integration.md) 协同本机 `gbro-collage-broll`（强制三阶段审批：Gate 1 隐喻 → Gate 2 静帧 → Gate 3 `gemini-omni-flash-preview` 生成无声组装视频），嵌入任意轨道。
- **真实实拍/新闻档案/人物原声 B-roll**：需要已有真实世界影像、人物访谈原声、影视台词或情绪实拍 B-roll（带授权核验、宿主 Agent 抽帧复核与本地裁剪导出）时，调用本机 `video-material-finder`（`~/.agents/skills/video-material-finder/SKILL.md`），导出裁剪后的本地 MP4 接入任意轨道素材槽。
- **炫酷动态字幕**：常规段保持克制清晰，仅在钩子/反转/重点数字 3–5 处触发 `split-crack`、`vox-paper-rip`、`glitch-slice`、`impact-slam`、`karaoke-pop`，读 [kinetic-captions.md](references/kinetic-captions.md)。叠加到轨 A/B 成片时，通过 `timeline_bridge.py timeline-to-edit` 对齐词时，并在 `FB.init({subMask: [...]})` 屏蔽对应区间基础字幕防重叠。
- **统一音频、真实短音效与混音**：读 [sound-integration.md](references/sound-integration.md)，协同本机 `Sound-Skills`（`sfx-sources` / `procedural-audio` / `audio-mixing` / `reelcue`）与 `engines/wallstreet/scripts/mix.py`（支持原声插段、`--lufs -14/-16` 两遍线性 `loudnorm`）。音效密度约 **30 个/分钟**，默认不擅自加 BGM（仅用用户自带本地曲目或明确授权的 `reelcue` 编曲）；**若片中混有 AI 视频模型生成的原生有声叙事镜头，该区段严禁后期贴片覆盖（严格遵守 `video-native-sfx-only.md`）**。

## 四、组织交付与最终审校

- **可直接说的稿**：保留事实、立场、必要条件与自然语感，不补造数据/经历；预估时长标明需试读校准，停顿与重读只标关键处。
- **视听方案与证据边界**：涉及原库静态参考必须实际打开图片查看，不凭文件名臆造；静态图不证明动画与声音表现；区分真实内容重绘与原创方法示意（见 [visual-reference-cases.md](references/visual-reference-cases.md)、[visual-method-diagrams.md](references/visual-method-diagrams.md)、[visual-coverage.md](references/visual-coverage.md)）。
- **转录与隐私边界**：不隐式调用收费 ASR 或上传私人音轨；可用用户已有转录 JSON、显式命令调用的本机离线 `faster-whisper`（`host_timeline.py`），或无人模式 `timeline_stub.mjs` / `temp_voice.py`。改台词后必须重新校验锚点与 `edit_key`。
- **交付验收**：完成前必读 [production-review.md](references/production-review.md)，执行 `rhythm_audit.py` + `check_vox.mjs`/`render.mjs --check --sheet` + `motion_check.py` + 实际看帧与听审；交付成片、可编辑工程与素材、删留理由、时间映射、出处清单及运行/未运行项。完整上游版本与许可见 [third-party-sources.md](references/third-party-sources.md)。
