# Arabic Short Drama · 阿语寓言解说剧

[English](README.en.md) · **中文**

> 把一篇你写的普通故事，自动制作成最长 **240 秒、16:9** 的阿语 AI 解说剧或寓言短片。

你不需要任何影视基础——**不用懂运镜、构图、灯光、剪辑、配音或导演方法**。
你只负责讲清楚故事，专业的镜头语言、表演节奏、声音和成片流程全部由项目自动完成。

---

## 文档导航

- [普通用户指南](#普通用户指南)：写故事、了解成片流程，并在四类人工停点做决定；
- [开发与运行](#开发与运行)：安装环境、运行八阶段命令、配置 Provider 和验证仓库。

普通用户读完第一部分即可；技术细节、部门职责和故障排查集中在第二部分，不再另设
开发者文档。

---

## 普通用户指南

### 你只需要做三件事

1. **写故事** —— 用日常语言写下你的故事，或直接在对话里讲出来；
2. **说明偏好** —— 默认是纯旁白；如需角色开口、调整画面风格或分辨率，直接说明；
3. **在停点拍板** —— 对关键创作、覆盖已有产物、每次视频生成和最终放行做决定。

> 其余专业环节——改写阿语剧本、设计角色与场景、规划镜头、让 Seedance 生成
> 画面、角色表演、临时可听人物声和原生环境/动作声；待全部画面完成并通过完整画面
> 审查后，再由独立配音部门把 Storyboard 台词作为参考、结合真实执行编写最终配音稿并生成 ElevenLabs 阿语语音，
> 完成声音/音画审查、修复接缝、精确字幕和成片导出——都由项目自动处理。

---

### 它适合什么故事

- 人物、动物、幻想角色、拟人化物体或混合角色；
- 默认纯旁白：所有角色不说话，由同一个画外旁白统一讲述；
- 可显式切换为非旁白模式：只让故事角色在画内说对白，不设置旁白。

---

### 成片规格

> 缺省值已经能出优质成片，你不用记；只有想调整时，才在对话里说一句即可。

| 项目         | 规则                                        |
| :----------- | :------------------------------------------ |
| 你要提供的   | 一篇故事；项目把制作要求一并写入 `story.md` |
| 画幅         | 固定 `16:9`（横屏）                         |
| 视觉风格     | `story.md` 必填；缺省「3D 治愈动画」，可指定其他风格 |
| 分辨率       | `story.md` 必填；缺省 `1080p`，可选 `480p` / `720p` / `1080p` / `4K` |
| 叙事模式     | 缺省 `narration`（纯旁白、角色不说话）；显式要求后可用 `non_narration` |
| 最长总时长   | `240` 秒                                    |
| 国家与语言   | `story.md` 固定 `Saudi Arabia`；语言固定阿拉伯语 |
| 声音         | 全部画面审查通过后，独立配音部门把 Storyboard 台词作为参考，根据真实动作/口型/落点改写并定稿唯一配音稿，再用唯一旁白或角色 Voice ID 录制；ElevenLabs 不生成非语音声音 |
| 字幕         | 自动生成外挂与烧录字幕，画面里不会硬塞文字  |

---

### 大致流程

```text
story.md（故事 + 国家 + 分辨率 + 画面风格 + 叙事模式）
        │
        ▼
项目自动：改写阿语剧本 → 设计角色与场景 → 规划镜头
        → 独立审计每段 Seedance 指令
        → 逐段 Seedance 生成，直至全部画面、尾帧和执行记录齐全
        → video-review 完整审查全部画面与视觉接缝
        → 独立 dubbing 部门结合 Storyboard 参考与真实执行编写最终配音稿并配音
        │
        ▼
video-review 完整声音/音画审查 → 接受 / 重做 / 暂停   ← 你在这里参与
        │
        ▼
项目自动：统一剪辑 → 修复接缝 → 加字幕 → 导出成片
```

整个流水线由系统自动推进；你只在下面四类人工停点参与，项目不会把专业步骤转交
给你，也不会在没有授权时生成或重试视频。

---

### 你和项目怎么配合

项目只在以下四类情况暂停；这是全仓库唯一的人工确认分类：

1. 无法安全推断的重要创作承诺；
2. 即将破坏性覆盖已有产物；
3. 每一次 Seedance 视频生成或重试之前——一次确认只授权一个 Segment 的一次尝试；
4. 放行决定——完整审查后的接受/修改/重试/停止、最终装配确认或最终交付接受。

进入视频生成后，是这样一个循环：

1. 项目展示某一段的生成摘要；
2. 你确认「只生成这一段一次」；
3. 项目逐段生成画面，直到当前 Storyboard 的全部视频齐全；
4. `video-review` 完整审查全部画面；通过后独立配音部门把 Storyboard 台词作为参考，
   结合真实执行改写、定稿并完成配音，再由 `video-review` 完成声音/音画审查；
5. 你选择接受、修改后重做、原样重试或暂停；
6. 全部片段接受后，你再确认最终成片方案。

> **重要：** 项目绝不会背着你批量生成或自动重试——每一次视频生成都需要你当场
> 授权一次。

---

### 核心特性

这是产品最值钱的地方，也是它和「随手 AI 生成一段视频」的根本区别。你**完全不用
懂、不用设置**，系统在背后替你执行专业剧组的镜头调度和质量把关。

#### 一、电影级镜头语言（自动运镜与调度）

系统不是随机拼画面，而是按一套统一的电影视觉语法来讲你的故事，让成片有「导演
拍出来」的观感：

| 能力           | 说明                                                         |
| :------------- | :----------------------------------------------------------- |
| 少人同框       | 默认只让必要角色出现在画面里，避免一堆人挤在一起、不知道该看谁 |
| 近景为主的表演 | 以特写 / 近景 / 中近景为主，抓住眼神、表情、嘴型和关键动作     |
| 视线与轴线连贯 | 谁看向谁、谁在左谁在右始终一致（即「对视轴 / 正反打」），对话不穿帮 |
| 克制用大景别   | 只有剧情需要交代「谁走到哪里、位置变了」时才短暂拉远，随即回到细节 |
| 画外角色不断线 | 角色被裁到画面外，仍通过视线、声音、前景和后续反应保持空间连续 |

> **你的收益：** 不学任何运镜、构图、剪辑知识，也能得到镜头讲究、视线连贯、
> 情绪到位的成片。

#### 二、全程自动质检与纠错（四道关卡守住质量）

系统在关键节点自动「查验收」，任何一关不通过就**不允许流程往下走**，从源头挡住
常见的 AI 视频翻车问题：

1. **剧本关** —— 检查每句台词在所在镜头时长里能否自然说完，避免「语速像吵架」
   「字幕追不上」。硬性上限：中文每秒不超过 **4 个字**、英文等每秒不超过
   **2.6 个词**，且每句都留起止呼吸余量。
2. **镜头关** —— 检查分镜是否符合上面的镜头语言（少人同框、近景主导、视线轴线
   正确、大景别只在必要时出现），并逐段核对权威说话人、说话方式和嘴部状态。
3. **成片指令关** —— 真正生成视频前，一次性复核所有片段的镜头顺序、景别、精确
   台词和该排除的元素，确保交给生成的是一份完整、自洽的「拍摄说明」。
4. **独立提示审计关** —— 由制片部门内部独立门禁核对三段式结构、八个核心要素、素材
   可读映射、每镜唯一主运镜、防畸变兜底以及“Seedance 提供原生环境/动作声和
   临时人物声，后期只用 ElevenLabs 替换为模式对应的精确阿语语音”的音频归属；
   指令或分镜一旦变化，旧 PASS 自动失效。

此外，每个片段先独立审查画面；画面通过即可作为下一段的连续性依据。当前段完成
阿语语音替换后，再**完整看一遍正常速度、带声音的成片**，逐项核对：

- 每句精确阿语是否只出现一次，并由 `story.md` 模式允许的说话人说出；
- `narration` 是否只有一个不可见外部旁白且所有角色闭口；
- `non_narration` 是否没有旁白、只让权威角色开口并匹配其 Voice ID 与口型；
- 身份、服装、道具、空间、灯光、色彩、阿语配音和动作阶段是否连续；
- 对视方向和正反打是否保持同一轴侧；
- 是否保持近景主导，宽景是否只服务于必要的位置变化；
- 是否出现多余角色、重复人物、字幕、Logo、水印、截断语音或回放尾帧。

发现问题会明确报告，而**绝不自动重试、绝不糊弄过关**——最终是否接受，永远由你
拍板。

> **你的收益：** 语速失控、口型错乱、角色穿帮、画面塞字幕等典型 AI 翻车，被系统
> 在你看到之前就大量拦下。

#### 三、`story.md` 明确二选一的声音模式

默认模式是 `narration`：全片只有一个看不见的旁白，所有故事角色只用动作、眼神
和表情演戏，不开口、不跟随旁白做口型。只有你明确要求“让角色说话”时，项目才切换
到 `non_narration`：这时没有外部旁白或角色讲述者，只允许故事角色在画内说对白并做
对应口型。两个模式不会混用，`story.md` 是唯一权威。

> **你的收益：** 不会出现“明明选了旁白，角色却突然开口”，也不会在非旁白模式里
> 莫名多出一个解说员。

#### 四、自动编辑（把片段自动剪成完整成片）

你逐段接受的片段，会被系统**自动剪辑成一条连贯、干净的完整成片**——接缝、转场、
声音衔接、片尾收音全部替你处理好，你**不用打开任何剪辑软件、也不用懂剪辑**：

| 能力           | 说明                                                         |
| :------------- | :----------------------------------------------------------- |
| 自动拼接时间线 | 按剧本与分镜的权威顺序，把每段已接受的片段依次拼成一条完整时间线 |
| 智能接缝与转场 | 在片段衔接处自动决定并执行硬切、叠化或淡入淡出，衔接自然不跳戏 |
| 音画自动对齐   | 全部画面生成并通过完整画审后，独立配音部门结合完整 Storyboard 与真实执行对齐 ElevenLabs 自然短语；环境与动作声只来自 Seedance 原生音轨，不改视频帧 |
| 去除 AI 瑕疵   | 自动裁掉回放尾帧、卡顿冻结帧、重复动作、多余画面和截断语音   |
| 有界画面顺滑   | 只做有限的亮度 / 对比 / 色彩技术归一化，绝不改动人物、台词与口型 |

> 全程只在你**已接受的片段**上做**无损、可逆**的编辑，绝不偷偷改动或替换原始片段；
> 遇到拿不准的接缝会停下来让你看，而不是硬糊过去。

> **你的收益：** 不用会剪辑，也能把一堆片段自动剪成一条干净、连贯、带同步声音和
> 精确字幕的成片。

---

### 最终你会拿到什么

一套可直接使用的成片文件：

- 无字幕成片（clean master）；
- 带字幕成片（captioned master）；
- 独立字幕文件（`SRT`、`VTT`）；
- 一份交付清单。

> 项目只有在你**观看并接受**这些文件后，才算真正完成。

---

### 遇到项目停下来问你时

| 现象                   | 你要做什么                             |
| :--------------------- | :------------------------------------- |
| 想更改画面风格或分辨率 | 直接在对话里说明；项目会先更新 `story.md` |
| 想让角色开口说话       | 明确要求角色对白；项目会把模式改为 `non_narration` |
| 某段生成后等你决定     | 看一眼片段，回复「接受 / 重做 / 暂停」 |
| 提示某句台词太长、语速过快 | 让它把台词说得更短，或分到更长的片段   |
| 生成失败               | 它不会自动重试，会报告问题并请你再授权一次 |
| 装配或最终交付等你放行 | 审查方案或成片后，明确回复「接受 / 修改 / 停止」 |

---

## 开发与运行

本部分面向需要自己搭建环境、运行脚本、配置远程服务或做二次开发的维护者。根
[`SKILL.md`](SKILL.md) 是唯一可触发入口；本节是人类可读的运行手册，不是第二个
系统入口。部门细节只由当前阶段的 `PLAYBOOK.md` 和对应校验器负责。

### 基本命令与环境

运行要求：

- Python 3.11 或更高版本；
- 媒体审查与后期需要 `ffmpeg`、`ffprobe` 位于 `PATH`；字幕烧录所用 FFmpeg
  必须支持 `movie`、`overlay` 滤镜和 H.264 编码；
- 阿拉伯文字整形必须启用 Pillow RAQM，宿主需要 FriBiDi 运行库；字幕只使用仓库
  内固定 SHA-256 的 OFL 版 Noto Sans Arabic，不回退到系统字体或未整形文本；
- 只有图片、声音和视频生成需要远程服务；上传本地参考媒体或持久化到 TOS 时需要
  官方 TOS Python 包。

所有 Python、测试、校验、Provider 和媒体操作只有一个命令入口：
`./scripts/repo.py`。不要激活临时环境、拼接 `PYTHONPATH`、直接调用裸 Python，
也不要绕过仓库适配器访问远程服务。

```bash
./scripts/repo.py bootstrap
./scripts/repo.py doctor
./scripts/repo.py validate
```

`bootstrap` 创建或修复 `.venv`，以 editable 方式安装当前 checkout、运行依赖、
TOS 依赖和开发工具；仅在 `pyproject.toml` 变化、仓库移动或环境损坏时重新同步。
`doctor` 检查 Python 包、RAQM、FFmpeg/FFprobe。运行器把 Python、pytest、Ruff、
pip、模型下载和临时缓存统一放在仓库根目录 `.cache/`。每次运行会删除逃逸到源码
目录的 `__pycache__` 和旧分发名 metadata；Python 文件路径发生移动时，只重置
可再生的 `.cache/pycache`，不会碰 `.venv`、`workspace/` 或 Provider 产物。

制作任务由根 `SKILL.md` 根据创作权威链和部门放行条件选择当前阶段。Python 不判断
“下一阶段”，只提供任务边界、确定性校验、动作指纹和 Provider 幂等执行：

```bash
./scripts/repo.py workflow init --task my-fable
./scripts/repo.py workflow inspect --task my-fable
```

恢复时，Skill 从 `story.md` 开始检查权威链，选择第一个缺失、失效或校验失败的环节，
只读取该部门 Playbook 和直接输入。安全本地动作直接执行；人工停点用 `approve` /
`reject` 绑定精确 `action_id` 和输入。远程动作还必须绑定完整命令，并用相同参数执行
`execute --allow-provider`；输入或命令变化会使旧批准失效，一次批准只能消费一次。

### 创建任务

先用 `workflow init --task TASK` 创建唯一任务边界，再由根 Skill 根据用户方向写入
`story.md`。任务位于 `workspace/tasks/`。完成接收后，任务根目录只放一个 UTF-8、
非空的 `story.md`；它必须
遵守 [`story-input-contract.md`](skills/screenplay-writer/references/story-input-contract.md)
中的固定标题、Production Requirements 表和 Story 正文。不要创建任务表单、旁白
JSON 或其他平行创作元数据。

```text
workspace/tasks/my-fable/
└── story.md
```

### 权威链与部门所有权

创作事实只沿下面的链向下传递；更改故事事实时先更新上游，再重建受影响的下游：

```text
TASK_DIR/story.md
-> screenplay-writer/screenplay.md
-> direct-production-design/production-design-plan.json + workspace/assets/assets.json
-> previsualize-cinematography/storyboard.md
-> 已审计的 virtual-production Segment Prompt
-> 全部已生成 Segment 画面
-> video-review 完整画面审查
-> dubbing/voice-casting.json + workspace/voices/voices.json
-> dubbing/dubbing-script.md（按最新已审画面 conform）
-> dubbing 已配音 Segment
-> video-review 完整声音/音画审查与接受
-> finish-postproduction 最终成片与字幕
```

七个部门只修改自己拥有的产物；`video-review` 在配音前后各出现一个检查点：

| 部门 | 输入 | 拥有的输出与职责 |
| --- | --- | --- |
| `screenplay-writer` | 固定格式 `story.md` | 唯一 `screenplay.md`；改编、精确台词、叙事模式、表演与状态变化 |
| `direct-production-design` | 故事、已验证剧本、共享视觉资产库 | `production-design-plan.json`；角色外观、服装、道具、场景和纯视觉共享资产目录 |
| `previsualize-cinematography` | 剧本、生产设计、资产目录 | 唯一 `storyboard.md`；表演、摄影、灯光、剪辑、Segment 划分、引用与连续性 |
| `virtual-production` | 已验证 Storyboard | 编写并审计 Prompt；生成全部不可变 Seedance 画面、尾帧和执行记录，不做最终配音 |
| `video-review` | 全部画面或全部已配音片段 | 配音前完整画面审查；配音后完整声音/音画审查；返回 `NO_ISSUES` 或最小修正 |
| `dubbing` | 剧本、Storyboard、全部已审画面和真实执行记录 | 编写 `voice-casting.json`；观看最新画面并生成电影工业 cue-sheet 格式的唯一 `dubbing-script.md`；选择音色与唯一 Voice ID；严格按配音稿执行精确阿语旁白/对白 |
| `finish-postproduction` | 已接受 Segment 和真实媒体证据 | 修复决策、装配、字幕、clean/captioned masters 和交付清单 |

部门规则只在当前阶段加载：

```text
skills/screenplay-writer/PLAYBOOK.md
skills/direct-production-design/PLAYBOOK.md
skills/previsualize-cinematography/PLAYBOOK.md
skills/virtual-production/PLAYBOOK.md
skills/video-review/PLAYBOOK.md
skills/dubbing/PLAYBOOK.md
skills/finish-postproduction/PLAYBOOK.md
```

所有模型工作单先遵循共享的
[Prompt 单一职责标准](references/prompt-design-standard.md)：Authoring、Audit、
Repair、Selection 和 Execution 必须分开，每次只拥有一个决定和一个输出。

### 八阶段运行手册

#### 阶段 1：故事接收与剧本

`story.md` 是任务根目录唯一创作权威。项目保留原故事的前提、人物关系、因果转折、
高潮、后果和结尾；未获明确授权时，只改善表演、节奏、清晰度和可拍性。文件必须
包含 `Target Country = Saudi Arabia`、受支持的 `Resolution`、非空 `Visual Style`
和 `Narration Mode`；缺省依次为 `1080p`、`3D Healing Animation`、`narration`，
另一个合法模式是 `non_narration`。

先验证输入：

```bash
./scripts/repo.py run skills/screenplay-writer/scripts/build_screenplay.py input \
  --task-dir TASK_DIR
```

Codex 随后编写 `TASK_DIR/screenplay-writer/screenplay.md`。它必须原样复制国家、
风格、分辨率和叙事模式，并记录 `Arabic`、`16:9`、预计时长与
`elevenlabs_dubbed`。每句台词必须为阿拉伯文字且不混入拉丁字母，并包含：

```text
L-NNN; speaker=<entity>; mode=<delivery-mode>;
gate=<visible/audible trigger>;
transition=<breath/reaction/J-cut/L-cut/action/silence handoff>;
delivery=<performance>; text="<exact target-language words>"
```

允许的说话方式为 `on_camera_dialogue`、`external_voiceover` 和
`embedded_character_dialogue`。`narration` 只允许 `external_voiceover`；
`non_narration` 只允许另外两种。`build` 与 `check` 都读取并验证 Codex 已写好的
剧本，不代替创作：

```bash
./scripts/repo.py run skills/screenplay-writer/scripts/build_screenplay.py build \
  --task-dir TASK_DIR
./scripts/repo.py run skills/screenplay-writer/scripts/build_screenplay.py check \
  --task-dir TASK_DIR
./scripts/repo.py run skills/screenplay-writer/scripts/build_screenplay.py \
  role-asset-scope --task-dir TASK_DIR
```

放行条件：输入、完整剧本语速和角色/资产范围门禁全部通过。

#### 阶段 2：视觉资产

生产设计写入 `TASK_DIR/direct-production-design/production-design-plan.json`；共享视觉
资产统一登记在 `workspace/assets/assets.json`，并按 `characters/`、`role-groups/`、
`locations/`、`props/`、`costumes/` 分类。每个需要出镜的 `Kind=individual` 都有独立
身份图，只有 `Kind=anonymous_ensemble` 使用群组图。外部旁白不进入视觉资产目录；
该部门不得编写音色、Voice ID、参考音频或声音生成参数。

任何 Seedream 调用前先检查语义复用和未登记文件：

```bash
./scripts/repo.py run skills/direct-production-design/scripts/build_initial_production_design.py \
  --task-dir TASK_DIR --inspect-semantic-reuse
```

确认复用、重新生成或接受新图片后再构建；以下参数可重复：

```bash
./scripts/repo.py run skills/direct-production-design/scripts/build_initial_production_design.py \
  --task-dir TASK_DIR --max-workers 4 \
  --codex-reuse-asset TARGET_ASSET_ID=SOURCE_ASSET_ID \
  --codex-regenerate-visual-asset TARGET_ASSET_ID \
  --codex-reject-generated-visual-asset ASSET_ID=CLASS:DETAIL \
  --codex-accept-generated-visual-asset ASSET_ID
```

拒绝语法只有三种：`visible_defect:REASON`、`prompt_mismatch:REASON`，以及仅在
`SUBJECT` 精确匹配该资产结构化 `verified_exact_counts` 权威时使用的
`verified_exact_count:SUBJECT`。普通缺陷理由不得推断身体部位数量或群组人数，也
不得用量化的“全部可见”、遮挡或隐藏解剖去反推数量/拓扑；来源 Prompt 明确要求的
可见特征被遮住，仍可作为 `prompt_mismatch`。

```bash
./scripts/repo.py run skills/direct-production-design/scripts/validate_production_design.py \
  --task-dir TASK_DIR
```

已有媒体不在 `assets.json` 时必须停止并恢复其语义和持久 URI，不能因为缺少资产 ID
覆盖磁盘文件。放行条件：角色范围、语义复用和生产设计门禁全部通过。

#### 阶段 3：Storyboard

Codex 把上游编排为唯一
`TASK_DIR/previsualize-cinematography/storyboard.md`。它拥有最终表演、摄影、灯光、
剪辑、ElevenLabs 配音窗口、参考图包含/省略、Generation Segment 划分和段间连续性；
不得给 Seedance 绑定声音参考。它逐句保留剧本的精确文本、说话人、说话方式、嘴部
状态、听者反应和音画交接。

```bash
./scripts/repo.py run skills/previsualize-cinematography/scripts/validate_storyboard.py \
  --task-dir TASK_DIR
```

放行条件：全部台词能在实际 Segment 局部窗口自然说完，并通过引用绑定、少角色、
对视轴、近景主导与位置变化例外检查。

#### 阶段 4：Segment Prompt 与逐段生成

每个 Generation Segment 编译为 Seedance 真正读取的完整自然语言 Prompt：

```text
TASK_DIR/.pending/virtual-production/seedance-segment-scripts/segment-NNN.md
```

Prompt 自包含镜头顺序、动作、表演、精确阿语、嘴部状态、引用、排除项、进入/结束
状态和唯一音频策略：Seedance 生成原生环境/动作声与临时可听人物声；当前段随后
立即移除所有人物声、以无人物声的原生声修补切口，并按叙事模式嵌入映射 Voice ID
的精确 ElevenLabs 阿语。创作意义不得转移到 JSON。

先写完全部首版 Prompt，再运行**不带 `--segments`** 的全量验证：

```bash
./scripts/repo.py run skills/virtual-production/scripts/validate_segment_scripts.py validate \
  --task-dir TASK_DIR
```

只有 `first_full_prompt_gate=PASS` 与 `speech_rate_gate.status=PASS` 同时成立，Codex
才逐段执行独立语义审计，并显式提交工单列出的每项 `PASS`/`FAIL` 判断：

```bash
./scripts/repo.py run \
  skills/virtual-production/scripts/audit_segment_prompts.py \
  --task-dir TASK_DIR \
  --segment segment-NNN \
  --review-summary "独立审计结论" \
  --check three_section_structure=PASS \
  ...为工单列出的每项检查分别传入 --check NAME=PASS|FAIL
```

模型指令必须是英文，只有 `{...}` 中的精确对白是阿语。审计检查三段式结构、八个
核心要素、可读引用映射、每镜唯一主运镜、角色生命周期、视线轴、嘴部/旁白归属、
质量兜底、Storyboard 权威和音频归属。Python 只绑定哈希并验证记录结构，不能自动
生成语义 PASS。Prompt、Storyboard、引用或规则变化都会使旧 PASS 失效。

生成前预检当前段：

```bash
./scripts/repo.py run skills/virtual-production/scripts/preflight_segment.py \
  --task-dir TASK_DIR \
  --segment-script TASK_DIR/.pending/virtual-production/seedance-segment-scripts/segment-NNN.md
```

把当前 Prompt、直接输入与完整 Provider 命令绑定到一次明确确认后，只提交这一段的
一次尝试：

```bash
./scripts/repo.py workflow approve --task TASK \
  --action-id seedance.segment-NNN.attempt-NNNN \
  --confirmation-class provider --input SEGMENT_PROMPT -- PROVIDER_COMMAND
./scripts/repo.py workflow execute --task TASK \
  --action-id seedance.segment-NNN.attempt-NNNN \
  --input SEGMENT_PROMPT --allow-provider -- PROVIDER_COMMAND
```

其中 `PROVIDER_COMMAND` 是下面这条完整命令：

```bash
./scripts/repo.py run skills/virtual-production/scripts/preflight_segment.py generate \
  --task-dir TASK_DIR \
  --segments segment-NNN \
  --human-confirmed-segment segment-NNN
```

依赖前段时，虚拟制作先观察前段确切 provider 画面，并把必要连续性修正写入后继
Prompt，才可按预检要求附加
`--observed-predecessor SEGMENT_ID=PROVIDER_ATTEMPT_ID`。这只是生成连续性观察，
不替代全部画面生成后的正式 `video-review`；后继提交仍需新的即时确认。

成功后只发布不可变 `seedance-source.mp4`、尾帧、`PICTURE_GENERATED` 和技术执行
记录。虚拟制作先完成全部当前 Segment；不得在本部门创建 `video.mp4`、旁白、对白
替换、声音身份门禁或最终混音。

```text
TASK_DIR/.pending/virtual-production/generation-segments/segment-NNN/
├── seedance-source.mp4
├── last-frame.png
└── production-record.json
```

放行条件：Prompt 全量门禁、独立审计、当前段预检、一次性人工确认，且完整画面集
全部生成并通过技术探测。

#### 阶段 5：完整画面审查

`video-review` 完整观看所有不可变源画面、尾帧和视觉接缝，核对故事动作、身份、
构图、连续性、对视轴、特写主导与位置变化。任一画面失败即退回虚拟制作；只有全部
画面得到 `NO_ISSUES` 后才开放配音。

#### 阶段 6：独立配音

`dubbing` 先根据故事、剧本和已审画面编写唯一任务级
`TASK_DIR/dubbing/voice-casting.json`，为每个实际说话者定义音色方向和阿语试听文本。
Skill 为每个说话者声明三个有界 ElevenLabs 预览动作，由 Codex 听取并选择后，才把唯一
Voice ID、正式参考 WAV 和字级时间证据发布到配音部门拥有的
`workspace/voices/voices.json` 与 `workspace/voices/<entity-id>/voice.wav`：

```bash
./scripts/repo.py run skills/dubbing/scripts/generate_elevenlabs_role_voices.py \
  --task-dir TASK_DIR --inspect
```

随后 `dubbing` 同时读取完整剧本、Storyboard、全部最新真实画面、尾帧和执行记录，先
生成唯一 `TASK_DIR/dubbing/dubbing-script.md`。该文件采用电影 ADR/Dubbing Cue Sheet
结构，固定当前剧本/Storyboard 哈希，逐 Segment 固定最新画面哈希和时长，
逐 Cue 记录 TC In/Out、说话人、同步类别、Storyboard 参考台词、最终录音台词、
改写理由、发音稿、语义分句、表演目标、触发/气口/重音/画面同步/尾点及有界
ElevenLabs 参数。配音稿完整校验并独立审查通过前，不得调用语音 Provider：

```bash
./scripts/repo.py run skills/dubbing/scripts/dubbing_script.py inspect \
  --task-dir TASK_DIR
./scripts/repo.py run skills/dubbing/scripts/dubbing_script.py validate \
  --task-dir TASK_DIR
```

之后所有配音候选只能读取这份配音稿，不再通过命令行临时参数生成表演逻辑。
每段生成三个独立语音候选，由多模态模型按正常速度完整比较；只有被选中的候选才会
原子发布并进入声音身份门禁。三个候选都不合格时，可回到配音稿对受影响 cue 的
最终录音台词或有界参数做有依据的修订；整稿重新校验、审查后才能开启新一轮，
最多三轮。同一轮内最终台词锁定；故事含义、说话人、Voice ID、顺序、模式和画面不得改变。
`narration` 在数字静音上加入唯一旁白；
`non_narration` 清除生成角色声并保留切口外原生非对白声音。配音失败只重做声音，
不得重新生成已经审查通过的画面。

#### 阶段 7：完整声音与音画审查

`video-review` 先盲听一次，再以正常速度完整观看两次，并与全片声音连续性比较，检查精确阿语、Voice ID、声线、节奏、
口型/动作同步、说话人所有权和模式化声音政策。即使返回 `NO_ISSUES`，仍等待用户
接受、修改后重做、原样重试或暂停；绝不自动重试。

#### 阶段 8：最终装配与交付

全部当前 Segment 都有已接受的 `video.mp4` 和匹配的 `production-record.json`，且
用户确认装配计划后，先生成真实媒体证据：

```bash
./scripts/repo.py run skills/finish-postproduction/scripts/finish_actions.py inspect \
  --task-dir TASK_DIR
```

Codex 查看每个相邻边界前后各 3 秒的画面与声音证据，再编写
`TASK_DIR/.pending/finish-postproduction/llm-repair-plan.json` 并验证：

```bash
./scripts/repo.py run skills/finish-postproduction/scripts/finish_actions.py validate \
  --task-dir TASK_DIR \
  --evidence-manifest \
    TASK_DIR/.pending/finish-postproduction/llm-evidence/evidence-manifest.json \
  --repair-plan TASK_DIR/.pending/finish-postproduction/llm-repair-plan.json
```

剪点、溶解、颜色或声音交接不确定时，先渲染短候选并人工检查，不能让脚本自动做
创作决定。最后执行：

```bash
./scripts/repo.py run skills/finish-postproduction/scripts/finish_postproduction.py \
  --task-dir TASK_DIR \
  --evidence-manifest \
    TASK_DIR/.pending/finish-postproduction/llm-evidence/evidence-manifest.json \
  --repair-plan TASK_DIR/.pending/finish-postproduction/llm-repair-plan.json
```

字幕文本直接来自已验证配音稿的“最终录音台词”，Storyboard 台词只是上游参考；
ASR 不是文本权威。clean/captioned
master 必须等长并保留同步 ElevenLabs 阿语。最终放行需要两份 master、SRT、VTT、
交付清单以及用户观看后的明确接受。

### 四次全量门禁与运行数据边界

1. **剧本门禁：** 完整剧本、角色范围和每句台词所属 Shot 时长；
2. **Storyboard 门禁：** 完整分镜、局部说话窗口、参考绑定、构图、对视轴、近景
   主导与位置变化例外；
3. **Prompt 门禁：** 全部首版 Prompt 完成后一次性检查完整集合、逐镜景别、引用、
   精确台词、排除项与局部说话窗口；
4. **独立 Prompt 审计：** 检查实际 Prompt 的结构、核心要素、引用映射、主运镜、
   质量/防畸变兜底、Storyboard 权威和阿语音频归属。

统一语速硬上限：CJK 每秒不超过 4.0 个字符，非 CJK 每秒不超过 2.6 个词，每句另
需 0.25 秒起止余量。任何失败都阻断下游，不能作为警告跳过。

配音部门的创作产物只能是唯一的 `voice-casting.json` 和唯一 Markdown 配音稿。
其他 JSON 只能记录视觉资产规划/查找、共享声音目录、provider 当前尝试、生成媒体、
技术 QC/修复参数和最终交付清单。
禁止创建第二份剧本、Storyboard JSON、第二份配音稿、重复的旁白/声音计划、翻译追踪、Prompt manifest 或私有创作
账本。`.pending/workflow/events.jsonl` 只保存 `action_id`、直接输入摘要、命令摘要、
技术退出状态和人工决定，不得复制故事、对白、镜头、Prompt、命令输出或创作计划；
输入或命令变化后旧决定自动失效。

### 仓库与任务目录

```text
arabic-short-drama/
├── AGENTS.md                         # 定位、检索和修改规则
├── README.md / README.en.md          # 用户指南 + 开发者参考
├── SKILL.md                          # 唯一入口、语义阶段选择和人工确认分类
├── agents/                           # 根 Skill 的界面元数据
├── references/                       # 全项目规范
├── scripts/validate_repository.py    # 仓库结构校验
├── src/arabic_short_drama/          # 安全协议、跨部门契约和共享基础设施
├── skills/                           # 七个部门的 Playbook 与确定性实现
├── tests/unit/                       # 单元测试
└── workspace/
    ├── assets/                       # 跨任务共享视觉资产库
    ├── voices/                       # 配音部门拥有的共享音色目录与参考 WAV
    └── tasks/                        # 制作任务
```

`src/arabic_short_drama/` 不包含部门业务实现或阶段注册表。根 Skill 根据权威链进入
部门 Playbook；`video-review` 在配音前后复用同一部门规范。ElevenLabs 与配音业务只在
`skills/dubbing/`，Seedance 和 Seedream 也留在各自所属部门；只有动作安全协议、
Provider transport、媒体工具和跨部门产物契约保留在 `src/`。

```text
TASK_DIR/
├── story.md
├── screenplay-writer/screenplay.md
├── direct-production-design/production-design-plan.json
├── previsualize-cinematography/storyboard.md
├── dubbing/voice-casting.json
├── dubbing/dubbing-script.md
├── .pending/
│   ├── virtual-production/
│   │   ├── seedance-segment-scripts/
│   │   └── generation-segments/
│   └── finish-postproduction/
│       ├── llm-evidence/
│       └── llm-repair-plan.json
└── finish-postproduction/
    ├── final-clean-master.mp4
    ├── final-captioned-master.mp4
    ├── final-delivery-manifest.json
    └── subtitles/
        ├── subtitle-cues.json
        ├── master.srt
        └── master.vtt
```

### Provider 配置

Provider 只读取宿主进程环境，不自动加载仓库 `.env`；不要提交密钥。

| 能力 | 必需环境变量 |
| --- | --- |
| Seedream 图片 | `ARK_BASE_URL`、`SEEDREAM_API_KEY`、`SEEDREAM_MODEL` |
| Seedance 视频创建 | `ARK_BASE_URL`、`SEEDANCE_API_KEY`、`SEEDANCE_MODEL` |
| Seedance 查询/取消 | `ARK_BASE_URL`、`SEEDANCE_API_KEY` |
| ElevenLabs 阿语语音 | `ELEVENLABS_API_KEY` |
| TOS 持久化 | `STORAGE_TOS_REGION`、`STORAGE_TOS_ENDPOINT`、`STORAGE_TOS_BUCKET`、`STORAGE_TOS_ACCESS_KEY_ID`、`STORAGE_TOS_SECRET_ACCESS_KEY`、`STORAGE_TOS_KEY_PREFIX` |

`ARK_BASE_URL` 必须是 HTTPS；Seedream 只接受代码声明的固定模型 ID。配音创作判断只读
`TASK_DIR/dubbing/voice-casting.json`；逐 Cue 的 TC、发音、分句、表演和最终 Eleven v3
Prompt 只读
`TASK_DIR/dubbing/dubbing-script.md`；Voice ID、来源、身份设置和参考音频只读配音部门
拥有的 `workspace/voices/voices.json`。视觉资产目录不含 `voice`、声音资产或参考音频。
TTS 模型固定为 `eleven_v3`。配音稿先由专门模型依据最新画面和导演字段转写 Audio-Tag
Prompt，再通过独立审计；Provider 请求体只发送该精确 Prompt 与 `model_id`，代码不自动
选择标签或数值参数。可选 `ELEVENLABS_OUTPUT_FORMAT` 必须为 `mp3_*`，缺省
`mp3_44100_128`。阿语口音由角色配音方案中的中性城市利雅得沙特音色 Prompt 约束；
模型可在不改变权威台词的前提下编写可逆注音。

安全检查配置状态而不打印密钥：

```bash
./scripts/repo.py run skills/direct-production-design/scripts/production_design/seedream.py --pretty config
./scripts/repo.py run skills/virtual-production/scripts/generation/seedance.py --pretty config
./scripts/repo.py run skills/dubbing/scripts/elevenlabs.py --pretty config
```

远程访问只能通过共享 Provider 模块或部门自有 Provider 适配器；所有适配器必须
复用 `src/arabic_short_drama/provider_runtime.py`，不得在业务脚本复制认证、HTTP、
上传或持久化逻辑。如需移动仓库或 workspace，使用 `ARABIC_SHORT_DRAMA_ROOT`、
`ARABIC_SHORT_DRAMA_WORKSPACE`；自定义根目录必须包含 `pyproject.toml` 和
`SKILL.md`。

### 常见阻断

| 现象 | 原因与处理 |
| --- | --- |
| 写剧本前停止 | `story.md` 缺失或违反固定 Production Requirements；修复后重新验证 |
| `Cannot find the Arabic short-drama repository` | 从仓库内运行，或设置有效的 `ARABIC_SHORT_DRAMA_ROOT` |
| 无法导入共享包 | 运行 `./scripts/repo.py bootstrap --force` 修复 editable 安装 |
| `speech_rate_gate` 失败 | 在不改变故事含义的前提下修订最终录音台词，或增加所属 Shot/Segment 的说话时间 |
| 角色/资产范围失败 | 检查 `Kind`、角色定义和最多 8 种视觉类型限制 |
| 发现未登记资产 | 把目录语义和 provider URI 恢复到 `assets.json`，不要覆盖生成 |
| `first_full_prompt_gate` 不是 `PASS` | 不带 `--segments` 重验完整首版 Prompt 集合 |
| Provider 缺少环境变量 | 运行对应 `--pretty config` 并在宿主环境补齐 |
| 生成或审查失败 | 不自动重试；报告问题并重新取得当前 Segment 的一次授权 |
| 后期缺少当前媒体 | 确认每个 Segment 都有匹配的 `video.mp4` 与 `production-record.json` |
| 找不到 FFmpeg | 安装 `ffmpeg`/`ffprobe` 并加入 `PATH` |
| 字体缺失或哈希不符 | 恢复 `skills/finish-postproduction/assets/fonts/` 中固定的 Noto Sans Arabic |
| Pillow RAQM 不可用 | 安装 FriBiDi 与官方 Pillow wheel，再运行 `doctor` |
| 字幕烧录失败 | 确认 FFmpeg 支持 `movie`、`overlay` 和 H.264 编码 |

### 开发与验证

先运行最接近改动的测试，再扩大验证：

```bash
./scripts/repo.py test tests/unit/test_relevant_file.py -q
./scripts/repo.py test tests/unit -q
./scripts/repo.py validate
```

```bash
./scripts/repo.py lint src skills scripts tests
```

定位与检索遵循 [`AGENTS.md`](AGENTS.md)：先按路径地图缩小范围，再搜索符号并只读
命中附近内容；默认不要递归扫描大型 `workspace/`。

### 进一步阅读

- [`SKILL.md`](SKILL.md)：唯一公共入口、权威链、语义阶段选择和人工确认分类；
- [`references/arabic-short-drama-production-standard.md`](references/arabic-short-drama-production-standard.md)：全项目制作标准；
- [`references/human-in-the-loop-guided-workflow.md`](references/human-in-the-loop-guided-workflow.md)：对话式导演控制和逐段授权；
- [`src/arabic_short_drama/provider_runtime.py`](src/arabic_short_drama/provider_runtime.py)：共享 Provider transport、凭证、TOS 与脱敏基础设施；
- `skills/<department>/PLAYBOOK.md`：当前阶段的部门输入、输出、职责和硬规则。
