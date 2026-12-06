# 来源、固定版本与许可

核验日期：2026-10-19。当前仓库新增 Python/JS 适配脚本按根目录 MIT；下列依赖及第三方素材按各自许可。没有无必要复制上游整库进 Skill。

## Hypit

- 仓库：https://github.com/hypit-ai/hypit
- 固定提交：`dc2b7a8f31b1ef1443a79ca448548d69e3ceb6a0`
- 本轮 CLI：`@hypit/hypit 0.3.1`。原生 `ANALYSIS.md` / `TIMELINE.md`、Script / Selection / Moment、NarrativeAlignment / Projection、SVML/SVS/SVRun 为集成依据。
- 核对的接口：[参考分析](https://github.com/hypit-ai/hypit/blob/dc2b7a8f31b1ef1443a79ca448548d69e3ceb6a0/skills/hypit/references/creation/reference-video.md)、[语义时间](https://github.com/hypit-ai/hypit/blob/dc2b7a8f31b1ef1443a79ca448548d69e3ceb6a0/skills/hypit/references/production/timing.md)、[Run Candidates](https://github.com/hypit-ai/hypit/blob/dc2b7a8f31b1ef1443a79ca448548d69e3ceb6a0/skills/hypit/references/production/runs.md)、[媒体](https://github.com/hypit-ai/hypit/blob/dc2b7a8f31b1ef1443a79ca448548d69e3ceb6a0/skills/hypit/references/production/media.md)、[公开 Author SDK](https://github.com/hypit-ai/hypit/tree/dc2b7a8f31b1ef1443a79ca448548d69e3ceb6a0/examples/minimal-author-package)、[NarrativeTemporal](https://github.com/hypit-ai/hypit/blob/dc2b7a8f31b1ef1443a79ca448548d69e3ceb6a0/packages/narrative-temporal/README.md)、[本地 HTML Provider](https://github.com/hypit-ai/hypit/blob/dc2b7a8f31b1ef1443a79ca448548d69e3ceb6a0/packages/provider-html-local/README.md)。
- 许可是带附加条款的 Apache 2.0 修改版，**不是纯 Apache 2.0/MIT**。上游 LICENSE 原文随附在 `licenses/Hypit-LICENSE.txt`。包括多租户托管、商业分发及标识保留等限制，商业部署/分发前按原许可审阅，不在此替用户作法律结论。本文不重写其条款。

## browser-use/video-use

- 仓库：https://github.com/browser-use/video-use
- 固定提交：`43cfc566833548093455c9d4a46bd69913b7e552`
- 核对：[Skill](https://github.com/browser-use/video-use/blob/43cfc566833548093455c9d4a46bd69913b7e552/SKILL.md)、[Scribe 上传接口与缓存](https://github.com/browser-use/video-use/blob/43cfc566833548093455c9d4a46bd69913b7e552/helpers/transcribe.py)、[字幕及私有 JSON 渲染](https://github.com/browser-use/video-use/blob/43cfc566833548093455c9d4a46bd69913b7e552/helpers/render.py)。
- MIT，版权 © 2026 Browser Use；原文随附在 `licenses/video-use-LICENSE.txt`。本包借鉴可逆删留、word-timestamp 导入及字幕末层处理思想，独立实现中文及指纹适配；未复制上游查密/上传脚本。
- 此项目属于 browser-use 组织，不等于已安装或实测浏览器自动化服务。网页证据/录屏可用当前 Hypit `capture screenshot/run` 的实际接口或现有可用浏览器工具，必须查看真实页面并标明执行范围，不能虚构网站状态。原生 capture 使用现有 Chrome 时需显式指定 browser/channel；录屏要求 Chrome 153+，这不意味着本轮已实测网页录屏。

## 现有参考库与输入

保留原仓库 41 片/282 方法、125 张原创重绘/机制图及完整来源索引。用户提供的 Hypit 官方参考 ZIP、标准化参考档案和六例 SAMPLES 用于核验集成；其中私人归档报告留在仓库外，本分支不公开它们。旧档案中缺原始视频/台词/词时的项不因集成而补成已知。图像不因保留而声称本轮重新逐图视觉验收。

## 可选 Huashu / 画术

- 准确身份：`huashu-art-motion`，作者 alchaincyf（花叔），[上游仓库](https://github.com/alchaincyf/huashu-art-motion)。本轮本地主副本声明 version 1.0.0；另一个 Codex 安装副本内容较旧，不能凭目录名假定接口完全相同。
- 本地 LICENSE 与公开上游 [LICENSE](https://github.com/alchaincyf/huashu-art-motion/blob/main/LICENSE) 核对为 MIT，版权 © 2026 alchaincyf；保留原文于 `licenses/Huashu-LICENSE.txt`。字体不属于该 MIT，按其 `lib/fonts/LICENSES.md` 与各自 OFL 等说明处理。本仓库不分发这些字体、人物、示范媒体或引擎源码。
- 接口依据为本地 Skill、`references/09-视频动画语法.md`、`references/12-口播整片与经验回流.md`、三种被选语法卡、`clip.html/clip.js` 与相关绘图库。`render.py --spec` 的契约是 grammar/duration/fps/size/theme/safe/cues，其中 at 是片内局部时间。本包从当前剪后 token 生成这些时间，不搬源片秒数。
- 独立适配器使用现有 Chrome/Puppeteer 运行已审阅本地 Canvas 片段，阻止外部浏览器请求；没有执行上游 render.py/qa.py/deliver.py，也不采用其浏览器放宽安全选项。独立验证范围与未运行项单列，不能声称通过上游完整 QA。
- 引擎按本地文件内容指纹绑定；更新/更换安装后须重新审阅。此指纹是可复现标识，不是上游签名或安全认证。

## 可选 Vox 纸拼贴 B-roll（gbro-collage-broll）

- 准确身份：`gbro-collage-broll`，原始仓库 [pyang5166/gbro-collage-broll](https://github.com/pyang5166/gbro-collage-broll)（中文半调纸拼贴 B-roll 工作流，锁定 `gemini-omni-flash-preview` 首尾帧组装动画）。
- 本 Skill 仅通过 `references/vox-broll-integration.md` 协同本机已安装的 `gbro-collage-broll` 目录，不复制其脚本或凭据，并严格沿用其三阶段审批门禁（Gate 1 隐喻 → Gate 2 静帧 → Gate 3 视频生成与无声 QA）。

## 可选音频与音效套件（Sound-Skills 完整版）

- 来源仓库：[sxhzju/sound](https://github.com/sxhzju/sound)（2026-11-15 打包完整版，固定提交 `11f673bfda422b27a4d467e38f72fc72d24724e8`），包含 `sfx-sources`、`procedural-audio`、`audio-mixing` 三个独立安装于本地全局目录的子 Skill。
- 本 Skill 不捆绑第三方音源库（如 VSCO 2 CE / VCSL）或 VST3 插件（Surge XT / sfizz），按 `references/sound-integration.md` 协同调用；第三方音效素材的版权许可（CC0 / CC-BY 等）由使用者在下载时逐项核验。

## 本地透明动态字幕渲染器（Kinetic Captions）

- 原创扩展脚本：`scripts/kinetic_captions.py` 与 `scripts/kinetic_caption_render.mjs`，采用本仓库根目录 MIT 许可；运行时仅依赖本机已安装的 Node.js、Playwright / Puppeteer（自动探测本地 Chrome / Edge）与 FFmpeg，无外部网络请求与收费 API。

## Wallstreet / 小Lin说精装口播与解说引擎（`engines/wallstreet/`）

- 来源：本地 `wallstreet-explainer`（MIT 许可，原文随附在 `licenses/wallstreet-explainer-LICENSE.txt`）。
- 整合内容：横屏 16:9 35 场景 + `host.js`（主持人 7 种形态）、竖屏 9:16 29 `v-` 场景 + `vpro`（20 精装组件与 4 种道具动画）、Playwright 逐帧渲染器 `render.mjs`、真素材取证与逐帧抠像脚本（`footage.py` / `snap_news.mjs` / `matte*.py` / `cut_img.py` / `pick_accent.py`）、`motion_check.py` / `strip.py` / `sheet.py` 及 12 份方法论文档（`references/wallstreet/`）。
- 字体文件与 `node_modules`（Playwright）不随仓库分发，通过 `.gitignore` 忽略的 `engines/wallstreet/scripts/local.json` 引用本机已安装的字体与包路径。

## Vox 编辑部纸媒 MG 引擎（`engines/vox/`）

- 基于本地验证通过的 `vox-demo` 与 `vox_mg_master_spec` 抽象为通用确定性纸媒 MG 模块（`det.js` / `paper.js` / `slap.js` / `ink.js` / `cam.js` / `pip.js` + `paper_prep.py` / `grain.py` / `halftone.py` / `pen_capture.html` / `check_vox.mjs` + `new_vox_clip.mjs`），采用本仓库根目录 MIT 许可；共用 `film_base.js` + `render.mjs` 渲染底座，字体（Noto Serif SC / Source Serif 4 / MiSans / Cascadia Mono）遵循各自 OFL / 厂商许可并通过 `local.json` 引用。
