# 炫酷动态字幕引擎（Kinetic Captions）

目录：预设菜单 → 克制搭配原则 → Plan 配置格式 → 命令与导出模式 → 与 Hypit / 剪辑软件协作。解决纯静态字幕表现力单一的问题，支持“文字裂开”等高能矢量动效，同时 100% 离线确定性渲染并严格绑定剪后词级时间戳。

## 内置 6 套预设菜单

| 预设名 | 视觉效果 | 适用口播句子 | 推荐联动音效（Sound-Skills） |
|---|---|---|---|
| `clean-base` | 精致深色胶囊底 + 清晰白字描边 + 强调词提亮 | 普通稳定讲述段（默认基线） | 无 |
| **`split-crack`** | **斜向 SVG 锯齿裂纹劈开文字，上下两半反向错位旋转 + 发光裂缝 + 几何碎屑飞溅；可选 `reveal_text` 从裂缝正中央强势弹出** | 打破常识、情绪爆点、“表象裂开露真相”的核心金句 | 极短裂响/撕裂脆声（≤0.35s，提前 1–2 帧） |
| **`vox-paper-rip`** | **12fps 拍屏不规则撕边米黄纸条 + 暖棕落影 + Vox 荧光黄笔触横扫 + 红笔下划线** | 搭配 `gbro-collage-broll` 纸拼贴，或引用概念/名言/出处 | 实体拍纸声 / 荧光笔刷纸声 |
| **`glitch-slice`** | **5 条水平切片瞬间撕裂错位 + 红/青双色 RGB 色散重影 + 扫描撕裂条** | 痛点警示、反常识反转、AI/科技冲突句 | 极短静电切片声（≤0.25s，-14 至 -18 dB） |
| **`impact-slam`** | **2.35× 透视重磅砸屏 + 4 帧阻尼微震 + 冲击波扩散环 + 厚重硬底影** | 巨额数字、百分比、强结论短句（≤8 字为佳） | 干脆低频闷击 / 盖章声 |
| **`karaoke-pop`** | **按真实词级时间戳逐词果冻弹性缩放 + 微倾角 + 当前词高饱和胶囊高亮** | 快节奏钩子开场、短视频金句收尾 | 默认不逐词配音 |

## 审美与克制原则（防止做成廉价花字大杂烩）

- **默认基线 + 重点爆破**：一条 60 秒口播，70% 以上的常规讲述建议保持 `clean-base`（或统一 `karaoke-pop`），仅在**开场 3 秒钩子、反常识转折、核心数字结论** 3–5 处切换 `split-crack` / `vox-paper-rip` / `impact-slam` / `glitch-slice`，才能形成强对比冲击力。
- **字数决定冲击力**：`split-crack` 和 `impact-slam` 建议精简为 **2–8 个核心汉字**（可借助 `text` 覆盖原句提炼爆点大字，用 `reveal_text` 承接裂缝里弹出的副行真相词）。
- **严禁遮脸**：默认安全位按 9:16 / 16:9 居中偏下排布；如果某句启用了高位 `split-crack` 或 `impact-slam`，须通过 `y`（如 `0.68` 或 `0.78`）结合实拍人物脸位调整并抽帧检查。

## 特效方案 `caption-plan.json` 格式

时间必须由剪后 `edit.json` 的真实 `tokens`（`first` / `last`）或 `cue_index` 驱动，禁止填写粗剪前的源片秒数：

```json
{
  "default_preset": "clean-base",
  "overrides": [
    {
      "id": "hook-crack",
      "first": "w00004",
      "last": "w00008",
      "preset": "split-crack",
      "text": "彻底裂开了",
      "reveal_text": "其实你在替工具打工",
      "color": "#FFFFFF",
      "accent": "#FF3B30",
      "glow": "#FFE600",
      "y": 0.66
    },
    {
      "id": "vox-quote",
      "first": "w00014",
      "last": "w00020",
      "preset": "vox-paper-rip",
      "accent": "#F9E547",
      "y": 0.74
    },
    {
      "cue_index": 4,
      "preset": "impact-slam",
      "text": "效率反降40%",
      "reveal_text": "真实统计数据",
      "accent": "#FFE135"
    }
  ]
}
```

## 常用命令

```bash
# 1. 查看所有内置动态字幕预设
python scripts/kinetic_captions.py presets

# 2. 基于剪后 edit.json 生成确定性字幕 spec（自动绑定 edit_key 防错位）
python scripts/kinetic_captions.py prepare /path/project/edit.json \
  --plan /path/project/caption-plan.json \
  --font /path/AlimamaShuHeiTi-Bold.ttf \
  --sub-font /path/NotoSerifSC-VF.ttf \
  --output /path/project/caption-spec.json

# 3A. 导出透明通道独立轨道（ProRes 4444 .mov，可直接拖进剪映 / PR / DaVinci 或作为透明轨复用）
python scripts/kinetic_captions.py render /path/project/caption-spec.json \
  --edit /path/project/edit.json \
  --output /path/project/captions-alpha.mov

# 3B. 或直接透明叠合到口播粗剪视频（保留原声直通，同时导出检查帧）
python scripts/kinetic_captions.py render /path/project/caption-spec.json \
  --edit /path/project/edit.json \
  --composite /path/project/roughcut.mp4 \
  --stills-dir /path/project/caption-stills \
  --still-times 0.4,1.2,2.6 \
  --output /path/project/final-with-captions.mp4
```

- **渲染依赖**：Node.js + 本地 Chrome/Edge（自动探测，也可用 `--browser` 指定）+ 本机已有 `playwright-core` / `playwright` / `puppeteer-core`（自动读取 `engines/wallstreet/scripts/local.json` 的 `playwright_from`，也可用 `--package-root` 覆盖）+ FFmpeg。
- **自动 QA 证据**：每次渲染均强制执行重复时间戳像素一致性检验，并拦截一切外部网络请求，在输出文件旁生成 `.qa.json`。
- **与 Hypit / Vox / Wallstreet 引擎协同**：
  - 接入 Hypit 工程时，可保留基础字幕只管常规段，或在粗剪 + B-roll 合片后叠加 `kinetic-captions` 透明层；
  - 接入 `engines/wallstreet/` 或 `engines/vox/` 成片时，先用 `python scripts/timeline_bridge.py timeline-to-edit timeline.json --media out/visual_1080.mp4 --output edit-for-captions.json` 导出精确词时，并在 `FB.init({..., subMask: [[t0, t1], ...]})`（或 `sub: false`）中屏蔽对应爆点区间的内置静态字幕，彻底杜绝双层字幕重叠。
