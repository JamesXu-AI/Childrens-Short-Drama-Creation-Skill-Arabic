# AGENTS.md

本文件适用于整个仓库。核心目标是在很长、被多次压缩或频繁插入新要求的对话中，
始终围绕当前交付物工作，同时避免把源码、长篇规范和近 1 GB 的 `workspace/`
反复装入上下文。

## 制作任务的 Skill 控制入口

当用户要求创建、继续、恢复、检查或推进一部短剧时，由根 `SKILL.md` 判断当前阶段，
不得调用代码路由器代替语义判断：

- 新任务先运行 `./scripts/repo.py workflow init --task TASK`，再根据用户方向创作并
  校验 `story.md`。
- 恢复任务时按创作内容权威链从上游开始，选择第一个缺失、失效或未通过放行条件的
  阶段；一次只读取该部门 `PLAYBOOK.md`、它声明的直接输入和明确引用。
- 部门 Playbook 决定动作和校验命令；Python 只负责确定性契约、媒体操作、Provider
  适配、动作指纹和幂等性，不得维护阶段注册表或返回“下一工单”。
- 安全本地动作直接通过 `./scripts/repo.py` 执行。人工停点使用模型声明的精确
  `action_id`、直接输入和确认类别执行 `workflow approve` 或 `workflow reject`。
- Provider 动作必须把同一 `action_id`、直接输入和完整命令同时绑定到批准与
  `workflow execute --allow-provider`；一次批准只能消费一次。
- `.pending/workflow/events.jsonl` 只保存输入/命令摘要、技术结果和人工决定，不得保存
  故事、对白、镜头、Prompt 内容或另一份创作计划。

## 首要规则：始终守住当前任务

任何时刻只维护一个“当前任务状态”，至少明确以下六项：

```text
目标：用户当前真正要得到的结果
范围：本轮允许读取或修改的目录、阶段和文件
约束：用户要求、上游事实、部门规范和禁止事项
进度：已经完成且有文件或命令结果证明的工作
下一步：唯一正在推进的动作
完成条件：需要通过的检查和最终应交付的内容
```

- 以用户最新一条明确请求为当前目标。旧计划、旧总结和较早消息只提供背景，
  不能覆盖新请求。
- 新消息到来时先判断它是：替换当前任务、补充当前任务、询问状态，还是纠正
  约束。替换时立即丢弃失效计划；补充时只合并相关内容；询问状态后继续原任务。
- 一次只推进一个主要目标、一个制作阶段和一个下一步。不要顺手重构、清理或
  扩展用户未要求的相邻内容。
- 开始修改前先用一句话确定可验证的完成条件；发现工作已超出该条件时立即收缩。
- 计划是临时导航，不是事实来源。任务方向变化后更新或重建计划，不要在旧计划
  后面不断追加步骤。
- 对复杂任务使用短计划，通常 3–7 步，且最多一个步骤处于进行中。简单检索、
  单文件小改或解释性回答不需要为了形式创建计划。

## 长对话中的事实优先级

当聊天记录、计划、文件或运行结果互相矛盾时，按以下顺序判断：

1. 系统、开发者和用户的最新明确指令。
2. 当前磁盘状态、目标文件内容、`git diff` 和刚完成的验证结果。
3. 本文件、根 `SKILL.md`、当前部门的 `PLAYBOOK.md` 以及它直接引用的规范。
4. 下文列出的创作内容权威链。
5. 较早对话、压缩摘要、旧计划和模型记忆。
6. 未验证的假设。

不得仅凭“前面似乎已经做过”判断完成；用目标文件、差异或测试结果确认。也不得
因为压缩摘要遗漏细节就重做已经能在磁盘上确认的工作。

## 对话压缩或失焦后的恢复

出现上下文摘要、长时间中断、任务切换、相互矛盾的信息，或无法准确说出当前
目标时，先执行一次窄范围恢复：

1. 从最新用户请求重建“目标、范围、约束、完成条件”。
2. 只对目标范围运行 `git status --short` 和必要的 `git diff -- <paths>`，
   确认真实进度并保护用户已有改动。
3. 重读本文件中与任务相关的章节。若执行或修改某个制作部门，再完整读取该部门
   的 `skills/<department>/PLAYBOOK.md`。
4. 按创作内容权威链重读当前阶段的直接上游产物；不要从日志、媒体或旧聊天反推。
5. 用已验证的完成项重建短计划，只保留尚未完成的步骤，然后继续最近的安全动作。

恢复时不要重新生成全仓库目录树、扫描整个 `workspace/`、重复读取无关规范，或
重新执行已经有可靠结果且输入未变化的昂贵命令。

## 开始任务的最短流程

从仓库根目录工作，并依次完成：

1. 用用户请求写出当前目标和完成条件。
2. 将任务归入一个主类别：共享代码、某个制作部门、规范、测试或运行产物。
3. 从路径地图选择一个主目录，必要时只加入一个相邻目录或 `tests/unit/`。
4. 修改前检查目标文件的状态和相关差异，区分用户已有改动与本轮改动。
5. 只读取当前动作需要的文件；命中足够证据后停止扩大上下文。

执行或修改某个制作部门时，必须先完整读取该部门的
`skills/<department>/PLAYBOOK.md`，再按其中的直接链接读取必要资料。不要为了了解
整个系统而顺带读取其他部门的技能文件。

`workspace/` 是可变任务数据和二进制媒体目录，不是源码检索入口。

## 上下文和检索预算

首轮定位通常只需要：

- 本文件；
- 一个主目录；
- 一个部门 `PLAYBOOK.md`（仅当任务涉及该部门）；
- 目标实现文件、直接调用点和最相关测试；
- 当前阶段的一份直接上游权威产物。

超出这个范围前，先说明缺少哪条证据，再只扩大一个相邻范围。每次工具输出应尽量
限制到能支持下一决策的内容，避免把长文件、重复日志或大段测试输出带入上下文。

## 最短定位流程

按以下顺序检索，命中后停止扩大范围：

1. 根据下方路径地图选一个主目录，必要时再加 `tests/unit/`。
2. 找文件名：

   ```bash
   rg --files <scope> | rg '名称或关键词'
   ```

3. 找 Python 定义、调用或文档标题：

   ```bash
   rg -n 'class |def |函数名|字段名' <scope> -g '*.py'
   rg -n '^#{1,4} |关键词' <scope> -g '*.md'
   ```

4. 只读取命中附近的行，例如 `sed -n '80,150p' FILE`。只有必须理解完整契约的
   指令文件（如根 `SKILL.md` 或选中的 `PLAYBOOK.md`）才全文读取。
5. 未命中时先换同义词，再加入一个相邻范围；最后才扩大到全仓库文本。

不要使用 `find .`、`grep -R`、`tree`、`rg PATTERN .` 作为默认起手式。不要反复
执行全仓库 `rg --files`；本文件已经给出稳定目录结构。全局检索确有必要时至少
排除：

```bash
rg -n 'PATTERN' . \
  -g '!workspace/**' -g '!.git/**' -g '!.pytest_cache/**' \
  -g '!**/__pycache__/**' -g '!dist/**' -g '!build/**'
```

## 路径地图

| 要找的内容 | 首选位置 | 常见相邻位置 |
| --- | --- | --- |
| 唯一入口、语义阶段选择、人工确认分类 | `SKILL.md` | `README.md`、`references/` |
| 人工决定、动作指纹、Provider 幂等执行 | `src/arabic_short_drama/workflow/` | 根 `SKILL.md`、当前部门 `PLAYBOOK.md` |
| 路径、项目上下文、JSON、通用校验、语速 | `src/arabic_short_drama/core/` | `tests/unit/` |
| `story.md` 输入契约 | `skills/screenplay-writer/scripts/story_contract.py` | `skills/screenplay-writer/scripts/build_screenplay.py input` |
| 剧本 schema、解析、对白/表演契约 | `src/arabic_short_drama/contracts/screenplay/` | `skills/screenplay-writer/` |
| Storyboard 契约 | `src/arabic_short_drama/contracts/storyboard.py`、`src/arabic_short_drama/contracts/segment/storyboard.py` | `skills/previsualize-cinematography/` |
| Segment prompt、handoff、execution、media 契约 | `src/arabic_short_drama/contracts/segment/` | `skills/virtual-production/` |
| 资产目录、角色范围 | `src/arabic_short_drama/contracts/asset_catalog.py`、`src/arabic_short_drama/contracts/role_scope.py` | `skills/direct-production-design/` |
| 共享 Provider transport | `src/arabic_short_drama/provider_runtime.py` | 各部门 Provider 适配器 |
| Seedream 适配 | `skills/direct-production-design/scripts/production_design/seedream.py` | `generate_visual_asset.py` |
| Seedance 视频生成 | `skills/virtual-production/scripts/generation/` | `skills/virtual-production/` |
| 音色选择、ElevenLabs、阿语配音 | `skills/dubbing/scripts/elevenlabs.py`、`skills/dubbing/scripts/` | `skills/dubbing/references/` |
| 电影工业格式配音稿与画面 conform | `skills/dubbing/scripts/dubbing_script.py` | `skills/dubbing/references/dubbing-script-authoring.md` |
| 剧本生成与校验 | `skills/screenplay-writer/scripts/` | 对应 `references/` |
| 生产设计与纯视觉资产 | `skills/direct-production-design/scripts/` | 对应 `references/` |
| 分镜与摄影预演 | `skills/previsualize-cinematography/scripts/` | 对应 `references/` |
| 视频生成、尝试记录、边界预检 | `skills/virtual-production/scripts/` | 对应 `references/` |
| 视频审查证据 | `skills/video-review/scripts/` | `skills/video-review/PLAYBOOK.md` |
| 装配、字幕、修复、最终 QC | `skills/finish-postproduction/scripts/` | 对应 `references/`、`assets/` |
| CLI 入口 | `src/arabic_short_drama/cli.py` | `pyproject.toml` |
| 仓库结构校验 | `scripts/validate_repository.py` | `pyproject.toml` |
| 回归测试 | `tests/unit/` | 与测试名对应的 `src/` 或 `skills/` 文件 |

## 创作内容的权威链

定位故事事实时按以下顺序查找，不要从运行日志或媒体文件反推：

```text
workspace/tasks/<task>/story.md
-> screenplay-writer/screenplay.md
-> direct-production-design/production-design-plan.json
   + workspace/assets/assets.json
-> previsualize-cinematography/storyboard.md
-> .pending/virtual-production/seedance-segment-scripts/segment-NNN.md
-> dubbing/voice-casting.json + workspace/voices/voices.json
-> dubbing/dubbing-script.md
-> 已接受的 Segment 媒体
-> finish-postproduction/ 最终交付
```

- 故事、说话人、对白、镜头和剪辑语义以 Markdown 创作链为准。
- `story.md` 必须遵守
  `skills/screenplay-writer/references/story-input-contract.md` 的固定格式，并在
  剧本生成前通过 `skills/screenplay-writer/scripts/build_screenplay.py input`；国家、分辨率和
  画面风格只从该文件读取。
- 生产设计 JSON 只管理视觉资产规划与查找；配音音色判断只在
  `dubbing/voice-casting.json`，逐 Cue 的画面 conform、TC、发音、分句和表演判断只在
  `dubbing/dubbing-script.md`，可复用 Voice ID 与参考 WAV 只在
  `workspace/voices/voices.json`；provider/QC JSON 只记录技术事实。
- 修改某一阶段时，只读取该阶段的直接上游和必要下游影响，不默认加载整条链。
- 尊重上游权威和部门产物所有权；不要在下游重复维护另一份创作真相。
- 如果用户的新要求主动改变上游事实，先修改权威上游，再识别并更新受影响下游；
  不要只在最终成片或日志中打补丁。

## `workspace/` 的窄范围规则

- 先用 `ls -1 workspace/tasks` 确定任务名，不要递归列出整个目录。
- 已知任务和阶段后，只列文本元数据：

  ```bash
  rg --files --hidden workspace/tasks/<task>/<stage> \
    -g '*.md' -g '*.json' -g '*.srt' -g '*.vtt'
  ```

- 查共享资产时先读 `workspace/assets/assets.json`；只有任务确实涉及某个资产时，
  才查看对应的 `workspace/assets/<kind>/<id>/`。
- 查共享音色时先读 `workspace/voices/voices.json`；只有配音任务确实涉及某个说话者
  时，才查看对应的 `workspace/voices/<entity-id>/`。
- 不要对 PNG、WAV、MP4 等二进制文件运行文本搜索或批量读取；使用仓库已有的
  media probe、审查或 finishing 脚本检查它们。
- `.pending/` 是流程中的有效隐藏目录。只在已知任务和阶段内用 `--hidden`，
  不要用 `rg --hidden` 扫全仓库。
- 除非用户明确要求处理运行产物，否则不要修改 `workspace/`。
- 不要创建额外的“记忆”“总结”或“状态”文件污染任务目录；只有现有流程明确
  要求或用户明确请求时才落盘保存会话状态。

## 修改纪律

- 修改前先搜索目标符号的定义、直接调用点和对应测试，不要凭文件名猜测影响面。
- 先查看目标范围的 `git status` 和 `git diff`。现有改动默认属于用户，保留无关
  改动；发生重叠时先理解再编辑。
- 优先做满足完成条件的最小改动，并在现有测试文件中补充最贴近行为的测试。
- 每完成一个实质阶段就检查一次差异是否仍在范围内。不要等到长任务末尾才发现
  误改了无关文件。
- 不要因验证失败而立刻扩大修改面；先区分是本轮回归、环境问题还是原有失败。

## 验证与完成

所有仓库 Python 命令都通过 `./scripts/repo.py` 执行；它会复用并按需同步
`.venv`。不要临时设置 `PYTHONPATH`、在短生命周期 shell 中依赖 `activate`，
或逐个安装缺失包。

先运行最窄验证，再根据风险扩大：

```bash
./scripts/repo.py test tests/unit/test_relevant_file.py -q
./scripts/repo.py test tests/unit -q
./scripts/repo.py validate
```

- 涉及阶段产物时，使用对应部门脚本的校验命令；常用入口见 `README.md` 的
  “基本命令”，不要自行重写一套校验逻辑。
- 只有直接相关的窄验证通过后，才运行更宽验证。输入未变化时不要重复昂贵检查。
- 仅文档或检索规则改动不需要运行媒体生成，也不要调用远程 provider。
- 宣布完成前确认：用户请求已满足、改动仅在目标范围、必要验证已执行、剩余风险
  已说明。

## 长任务中的沟通

- 工具运行前简要说明当前目标和接下来要验证的内容；持续工作时只报告新的进展、
  决策或阻塞，不重复整段历史。
- 状态更新使用“已完成 / 正在做 / 下一步 / 阻塞”中的必要部分，保持短而可核验。
- 需要假设时明确写出假设及依据；若假设会实质改变范围、交付物或外部状态，停止
  并向用户确认。
- 最终答复以结果开头，只列关键改动、验证结果和仍存在的风险。不要复述完整执行
  过程，也不要把旧计划当成交付物。
