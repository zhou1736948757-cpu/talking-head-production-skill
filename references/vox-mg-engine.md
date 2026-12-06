# Vox 编辑部纸媒 MG 引擎（`engines/vox/`）

目录：何时选用 → 六条底层视觉法则 → 色票与红线 → 四套非对称防撞母网格 → 结构跃迁与 8 种范式 → 建片与 4K 超采样命令。

本引擎沉淀自已验证通过的纯正 Vox 纸媒编辑部设计圣经与确定性代码库，复用共享的 Playwright 逐帧渲染底座（`film_base.js` + `render.mjs`），**零 Hypit 依赖、100% 离线确定性渲染**。

---

## 一、两套 Vox 动画的清晰分工（不乱用）

| 口播内容需求 | 推荐引擎 | 原因 |
|---|---|---|
| **数据图、文献原文荧光笔、对比表、因果路径、新闻剪报墙、动力学大字、带左下小头的长口播包装** | **`engines/vox/`（本引擎）** | 4K 锐利印刷字形、真实 PDF 荧光笔坐标、12+30 混帧手工质感、零生成费、帧级精准卡词 |
| **约 4–6 秒的抽象概念隐喻**（如“胶片时钟剪辑师”“雪球”“多米诺骨牌”） | **`gbro-collage-broll`**（见 [vox-broll-integration.md](vox-broll-integration.md)） | AI 半调纸拼贴首尾帧组装动画，表现代码画不出的具象隐喻；走三阶段审批，交付无声 MP4 嵌入主时间线 |
| **保留真人全屏画面时的单句强爆点** | **`kinetic-captions`**（`vox-paper-rip` / `split-crack`） | 不离开真人画面，透明通道叠加 12fps 撕纸拍屏或文字裂开特效 |

---

## 二、纯正 Vox 纸媒的六条底层法则

> **一句话总纲**：画面是一张被翻拍台摄影机俯拍的编辑部桌面。纸就是舞台（满画幅），不是浮在深蓝织物上的一张圆角卡片；物理世界不存在的东西（霓虹发光、渐变字、圆角卡片、慢慢淡入的纸）一律禁止。

1. **翻拍台共面法则**：所有桌上物件共面，不做 2.5D 漂浮视差；只有正在被拍下/拿起的纸片短暂离桌（`height > 0`），阴影随高度变大变虚。
2. **单一左上暖光**：所有阴影一律落向右下（`+x, +y`），使用暖棕 `rgba(58,42,24,…)` 双层 `drop-shadow`（接触影 + 环境影），禁用纯黑 `box-shadow`。
3. **真证据原则**：真实 PDF 高清渲染页（400dpi）+ 真官方矢量 Logo（`SOURCES.md` 登记，禁止纯色圆球写汉字）+ 真实物俯拍抠图；只在证据上动笔（荧光笔/红笔）。
4. **12 + 30 混帧率（两只手法则）**：
   - **12fps 定格（手，`D12`/`hold12`）**：纸片滑入 `slide12`、撕纸 `tear12`、手写回放 `replay`、红笔抖动 `boilPath`、累积滚数；
   - **30fps 丝滑（摄影机/光/机器印刷）**：翻拍台推拉摇 `camKeys`、荧光笔 `highlight`、柱子/折线生长（**数据线绝不抖动**）、胶片颗粒 `grainMarkup`、小头视频；
   - **帧级撞击例外（30fps 逐帧表）**：`slap`（拍桌 2–4 帧干脆落定，撞击帧比字音**提前 2 帧 = 66ms**，相机微震无回弹）、`stamp`（2 帧 Ink Stamp 硬显）、`rubberStamp`。
5. **油墨正片叠底**：文字与图形一律 `mix-blend-mode: multiply`，纸纤维透过油墨可见；禁用纯黑 `#000` 和纯白 `#fff`。
6. **确定性不完美**：禁用 `Math.random` / `Date.now` / `performance.now` / CSS `@keyframes` / `transition`；一切倾斜与手绘抖动由确定性 32-bit `hash` 驱动，同一个 `t` 永远画出同一帧。

---

## 三、色票、字体与面积用量红线

- **色票**（已定义于 `vox.css`）：纸族 `--paper #EFE8DA` / `--paper-hi #F6F1E7` / `--fiber #FBF8F1`；墨族 `--ink #1F1D1A` / `--graphite #5A554D` / `--pencil #8A8377`；功能色 `--hl #F9E547`（荧光黄 multiply）/ `--hl-card #F4D81C`（满幅砸屏黄纸）/ `--red #D2462F` / `--red-pen #C23A2B` / `--slate #5E7A86`；反差页 `--dark #1C1B19`（炭黑卡纸）/ `--green #1F3A31`（深绿账簿章节页）。
- **每帧面积红线**：纸族 **≥ 60%**（大留白是高级感来源）；荧光黄 **≤ 7% 且 ≤ 2 处**；朱红 + 红笔 **≤ 4%**；反差页总时长 **≤ 全片 8%**、单次 **≤ 6s**。
- **印刷字体**：中文标题/大字 **思源宋体 Heavy（Noto Serif SC 900）**；巨数 **Source Serif 4 Black**；中文标签 **MiSans Medium/Semibold**；数据/出处 **MiSans Regular + Cascadia Mono**。禁用 Bebas Neue、渐变字、字体描边；画面关键词大字每次 **≤ 8 字**。

---

## 四、左下固定 Ø248 暖纸圆窗与四套防撞母网格

1. **左下固定作者圆窗（`VOX.pip`）**：直径 248px，外围 10px `--paper-hi` 暖纸衬圈（外径 268px，位置 `left:72px, top:748px`），**全片锁死左下不换角、不随相机震动缩放**；分段录制跳切用 0.4s「沾纸过渡」（`dipTimes`）。
2. **KO 禁区**：`x < 388 且 y > 708` 严禁放任何文字、数据与批注（纸纹与剪报边角可从下方穿过）。
3. **12 栏母网格**（页边 96、栏宽 122、间距 24；第 3 栏起 `x = 388` 天然避开 KO）：
   - **网格 A｜L 形横展**（数据图、文献放大、时间轴）：展品占栏 3–12（`x: 388–1824, y: 220–860`），出处右对齐 `x=1824, y=1018`。
   - **网格 B｜对角张力大字页**（标题、砸数字、引语）：主大字占左上（栏 1–8 × 行 1–3），证据剪报占右下（栏 8–12 × 行 3–6），右上留 ≥60% 透气区。
   - **网格 C｜偏心双页对照**（A vs B）：装订沟右移至 **`x = 1010`**（补偿左下小头面积，令左右可用面积精确平衡）。
   - **网格 D｜满幅出血重心上移**（黄卡砸屏、深绿章节页、炭黑反差页、片尾页）：文字块居中于 `x: 388–1824`，视觉重心 `(1106, 470)`。

---

## 五、动态节奏与 8 种镜头范式

- **节拍硬指标**（与 [rhythm-and-pacing.md](rhythm-and-pacing.md) 对齐）：结构跃迁 **4–6s（上限 ≤ 7.0s）**；状态变化 **≤ 2.5s**；刻意留白静帧每分钟 ≤ 1 次、≤ 4s 且圆窗真人在画。
- **6 种结构跃迁**：`J1` 翻纸硬切（`VOX.flipShadow` 2 帧阴影带）· `J2` 剪报拍桌（`VOX.slap`）· `J3` 翻拍台推镜 ≥1.3×（`VOX.camKeys`）· `J4` 推镜落定 +1 帧荧光笔（`VOX.highlight`）· `J5` 满幅黄卡砸屏（每 45–60s ≤ 1 次）· `J6` 12fps 撕纸（`VOX.tear12`，每 2 分钟 ≤ 1 次）。
- **8 种纯正范式**（及严禁退化雷区）：
  - `P1 动力学大字页`：宋体大字 + 红笔划词改写（禁打字机/弹跳/金色渐变）；
  - `P2 真文献剪报 + 荧光笔`：400dpi PDF + 精确 bbox 刷黄（禁 HTML 假论文）；
  - `P3 编辑部数据页`：单位图 / 真实比例横条 / 纸带时间轴，直接标注无图例（禁圆头甜甜圈/3D 柱/编中间点）；
  - `P4 实物隐喻`：真实俯拍抠图物件 12fps 定格（禁廉价 SVG 矢量插画）；
  - `P5 半色调阵营拼贴`：`tools/halftone.py` 45° 网点 + 15° 错版专色 + 真 Logo 剪报（禁发光圆球）；
  - `P6 手绘笔记本路径`：亲笔轨迹 `VOX.replay` + 12fps `boilPath` 箭头 + 直角便签（禁圆角流程图）；
  - `P7 多图拼贴墙`：散放压叠剪报连拍 + 30fps 冷白复印机扫描光带 + 红色橡皮章（禁整齐圆角网格）；
  - `P8 片尾温暖留白页`：≥55% 留白 + 相机锁死 + 手写收尾（禁慢推蠕动“感谢观看”）。

---

## 六、常用命令（建片 / 资产制备 / 红线扫描 / 4K 超采样渲染）

```bash
# 1. 新建 Vox 纸媒工程（自动拷贝 lib/vox + 生成 4K 底纸与 24 张颗粒 + 联接字体）
node engines/vox/new_vox_clip.mjs /path/project/vox-film --pip live

# 2. 如果已有粗剪 edit.json + roughcut.mp4，直接桥接精准词时时间线（免重转写）
python scripts/timeline_bridge.py edit-to-timeline /path/project/edit.json \
  --roughcut /path/project/roughcut.mp4 \
  --out-dir /path/project/vox-film --extract-host

# 3. 照片转 45° 编辑部半色调网点透明 PNG（可选 15° 错版专色）
python engines/vox/tools/halftone.py photo.jpg /path/project/vox-film/assets/docs/photo_ht.png --pitch 7 --duotone "#5E7A86"

# 4. 亲笔手写采集：浏览器打开 engines/vox/tools/pen_capture.html，导出的 JSON 放进 assets/pen/

# 5. 无浏览器静态红线自检（必过）+ 节奏审计
node engines/vox/tools/check_vox.mjs --dir /path/project/vox-film
python scripts/rhythm_audit.py /path/project/vox-film/rhythm-plan.json --style vox

# 6. 预览出帧 / 4K 2× 超采样渲染（消除细墨线与小字锯齿）再 Lanczos 下采样到 1080p
node engines/wallstreet/scripts/render.mjs --dir /path/project/vox-film --stills 0.5,2.5,4.8
node engines/wallstreet/scripts/render.mjs --dir /path/project/vox-film --video --h 2160
ffmpeg -y -i /path/project/vox-film/out/visual_2160.mp4 -vf "scale=1920:1080:flags=lanczos" -c:v libx264 -crf 17 -pix_fmt yuv420p /path/project/vox-film/out/visual_1080p.mp4

# 7. 光流自检（--mode vox）
python scripts/motion_check.py /path/project/vox-film/out/visual_1080p.mp4 --mode vox
```
