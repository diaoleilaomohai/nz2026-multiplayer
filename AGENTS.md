# COOP26 项目持久记忆

作用范围：`D:\work\nz2026-multiplayer` 及子目录。此文件是项目级共享记忆；用户授权的全局开发偏好另存本机用户配置目录，不随仓库发布。会话日期与文档日期采用 Asia/Shanghai；当前阶段日期为 **2026-12-03**。

Project ID：`nz2026-multiplayer`；代号：`COOP26`。ID 稳定唯一，保持独立目录/仓库/产物，文档在 `nz2026-multiplayer/docs`，无需移动现有目录。全局用户记忆另由文档 agent 按用户授权维护，只存本机，不提交仓库。

**跨会话接力先读 [docs/next-session.md](docs/next-session.md)，再按其中链接查看证据。**

## 用户目标与硬性要求

1. 用户要求主代理只指挥、分派和汇总，所有调查、实现、测试与文件操作由 subagent 执行。
2. 为 `E:\夸克\NZ2026` 中的 NZ26 单机整合版制作多人联机 Mod。已定位本体：`E:\夸克\NZ2026\本体\NZ26`。
3. **优先处理 PVE 联机。** 目标仍包含现有多种 PVE 与 PVP 模式，PVP 排在 PVE 首条可用链路之后。
4. 优先局域网及 Radmin 等虚拟局域网。公网连接留待后续。
5. **禁止调度 PowerShell 5。** 所有后续 shell 命令显式使用已核实的 PowerShell 7，或可靠发现 `pwsh` 并校验版本 >=7；生成脚本、启动器和间接子进程也不能调用 `powershell.exe` 或 `WindowsPowerShell`。本机实际为 Store 安装：`C:\Program Files\WindowsApps\Microsoft.PowerShell_7.7.0.0_x64__8wekyb3d8bbwe\pwsh.exe`。标准 `C:\Program Files\PowerShell\7\pwsh.exe` 字面不存在，不能假定；工具执行器此前虽解析至真 PS7，ShellExecute 不会这样解析。版本更新后重新可靠发现，禁止回退旧版。
6. 项目代号 **COOP26**，工作目录保留为 `D:\work\nz2026-multiplayer`。专职文档 agent 维护 `docs/` 与本文件，记录任务目标、负责人、依赖、验收与证据。
7. 用户提供 VMware 位置 `D:\VM`。目前仅做只读盘点；不得把用户正在运行的虚拟机当作可随意重置的测试机。

## 协作职责

| 角色 | 负责人 | 写入范围/职责 |
| --- | --- | --- |
| 指挥与用户沟通 | `/root` | 分派、决策协调和汇总；不亲自执行技术工作 |
| 主机、运行与集成 | `pve_runtime_v2` | 接替 `game_recon`；`host/`、`sandbox/`、相关运行报告；协调引擎实验和端口 |
| 原生启动与协议核心 | `pve_core_v2` | 接替 `sync_recon`；`core/`、相应分析证据；恢复 DS/helper/入口与真实协议 |
| 玩家启动器与工具链 | `toolchain_recon` | `launcher/`、工具链报告；本阶段实现完成，已交接审阅项 |
| 文档、进度与Git | `project_docs_v2` | 接替 `project_docs`；根 `README.md`、本文件、`docs/`；全局偏好、Git快照/推送与接力；不改核心代码 |

所有权冲突先直接向负责人协调。不要重命名或移动他人正在工作的目录。开发 agent 应把关键完成、失败、验证证据和阻塞直接发给当前文档/Git负责人。历史报告保留原 agent 名；下文的 host/sync/project_docs 为职责名称，当前执行者以上表为准。

## 已确认事实

- 本体是 NZ26 **v105、UE3、Win64**，`TGame.exe` 版本侦察记录为 `1.0.1.154`；不是 Unity/BepInEx 项目。
- 现有包包含 Go 服务端、ROLE/ZONE/GM、房间及原生 DS 分配代码。`-local-match-smoke` 明确禁用 native DS；单机本地跳图不能作为联机实现。
- 现有说明记录 UTGame 双导出表约束，随意改变函数体长度、导出 offset/size 会导致进图崩溃。没有可直接重建的完整源码；不要盲目重打包覆盖原包。
- 原生服务端需要的 `../nz-re/probe_engine_command.py` 缺失。已恢复其 CLI 并编写 `core/probe_engine_command.py` 兼容初版；目前不是已验证的原生 DS 修复。
- 服务端原始 `waitReady` 约 55 秒，检查 ready JSON 的地图名称与 UDP 端口状态。helper 采用更严格的本次进程端口所有权及地图完成/监听日志，不能通过伪造 ready 证明成功。
- 隔离基础服务已在回环地址 `55105`（ROLE）、`55106`（ZONE）、`55180`（GM）实际起停，独立 `Data/save.sqlite3`，未复制原个人存档。默认 DS 起始端口 `55108`、注册端口 `55181`；后两项未因此得到实战验证。
- 用户要求 PS7-only 后，基础服务已在 PS7 7.7.0 下重新启停验证：[host-infrastructure-ps7.json](reports/host-infrastructure-ps7.json)，2026-12-03 18:30（+08:00），端口归属正确、停止后无残留、原 save 哈希未变；仍是 native DS 禁用的基础设施验证。
- 原配置解码器导入曾生成任务自身的 Python 字节码缓存；前 agent 已删除该缓存，原解码器源码未改，后续读取禁用 bytecode。更正记录为 [decoder-cache-correction.json](reports/decoder-cache-correction.json)；不要把源码/存档未改扩大成原目录历史上绝对零写入。
- 玩家启动器在显式 PowerShell 7.7.0 下重编译，20 项内置检查与 10 项独立 CLI 检查通过；默认 TCP 端口已与主机统一。
- 第一条 PVE 候选为 `AD34-Capital_340_Main`（配置名称“庆典狂澜”）。TDR 常量确认 MapId=`457`；`_A` 单 Boss 变体为 `546`。只读配置已确认 ModeId=`260`、普通 SubModeId=`4097`、英雄=`4099`，见 `core/reports/ad34-mode-config.json`；参数确定仍不等于实战通过。
- 裸 `TGame.exe server <AD34 URL>` 实验失败：先遇 WinError 740，进程级 `RunAsInvoker` 后约 3.77 秒退出码 0，无 native log、UDP、ready。原始报告保留当时尚未恢复 MapId 的历史状态。
- `client-entry.exe` 的额外 argv 转交、挂起创建、`TCLS_SHAREDMEMEMORY<PID>` 映射、恢复线程已得到真实对照确认（4077B blob）。但 server 与普通窗口启动都约 4 秒早退，无引擎日志/ROLE 连接；补齐一批隔离依赖后结果相同，不能据此认定原生 server 不受支持。
- helper 可选 `NZ_NATIVE_ENTRY`/`NZ_NATIVE_UIN` 入口桥接已实现，核对真实 TGame 子 PID/路径并用进程句柄约束清理；组件测试通过，不是引擎验收。原 helper 的未知进程内 Exec/初始化/解码模块仍未恢复，标准命令行兼容实现不能假称完整复刻。
- 历史日志可能分块加密；当前 helper 的 `log_format`/`observation_limit` 会明确无法观察的证据。无明文完成日志表示“就绪未观察到”，不能单独判定引擎不存在；也不能因此放宽为仅 UDP 占口就绪。核心当前汇总见 [core-status.md](core/reports/core-status.md)。
- **尚无原生 DS 成功、双客户端同局、AI/伤害/死亡/进度同步成功证据。**

## 当前继续工作入口

**当前无活动游戏，v3本轮失败/清理闭环**（[简报](reports/local-host-v3-runtime-summary.json)）：同Map540/mode260/sub4097于21:14:49真实start，40%加载；21:17:52 423d/59 a213同v2失败body（smoke127.0.0.1:65008/ReqCmda11a/FailReason0），7777于15:52/17:22阳性、18:22释放、19:15回房。无可玩HUD/地图完成/NetMode/双端；10Warn前缀及abslog未观测，**不等于所选函数未执行**。367.601s/334样本held exit/归属明确/无错，独立进程TCP/UDP全空、原save/原包未变。最小guard适配没解决加载；下一先审阅authenticated ZONE numeric诊断的no-store路径以观测真实初始化，证明不落库后才候选/独立review，不泛guard/不自行GUI。

**最新原包同图对照成功且已清理，无活动实例**（[简报](reports/original-room-control-runtime-summary.json)）：只把workspace物理overlay UTGame从v2换私有原包hash3cb…748b，同账号/Map540/mode260/sub4097/sourcecatalog。20:51:02 room1→20:51:05同smokeStart AD43/65008，20:52:48真实普通PVE场景/人物HUD/任务“穿过下水道区域”/HP及计时28:42，20:54:36计时26:55；无7777、仅9989/动态UDP。319.788s授权精确提前停、288样本/独立进程TCP/UDP全空、原save/原包未变，未验伤害/共享AI/双端。原包可进与v2加载失败形成同图区分，回归收窄到候选listen路径，确切初始化原因未证。core/runtime会诊下一合并**最小host-only初始化适配+诊断**，尚未候选完成/功能未修，避免为纯诊断再多占用户一轮；不泛改guard/不UI bypass。

**最新SourceCatalog轮已闭环，无活动游戏实例**（[简报](reports/listen-v2-room-runtime-summary.json)）：真实room1 mode260/map540/sub4097→realStart1 smoke→local参数，影溯加载约40%后回大厅。ownedUDP7777仅20:31:52/20:33:02见、20:34:38释放，20:35:56回大厅；545样本target55108阳性0。605.893s后held exit/归属明确/无清理错误，独立game/entry/server/controller/TCP/7777/55108/65008全空，原save/原包未变。地图完成/NetMode未核/无双端，不凭临时UDP验成功。[TDR补证](reports/room-load-return-tdr.json)：423d=ClientMatchStat，a213=ReqStartMatchFail，core独立42B解析指向127.0.0.1:65008/ReqCmd0xa11a/FailReason0，**客户端明确报开局失败，但确切机制仍未证**。

原包同图对照现已完成，下一是下面v3阻断核查。NetMode2不走本地初始化而走DSPing、ServerLoadPlayerCharacter缺OnlineDS是静态强线索，未证根因/未修复；不泛guard/不UI bypass，后续GUI仅root/runtime协调。

**v3阻断已解除并获本轮测试授权**：hash28b0…5262c4，同长3物理body，2048个全byte NetMode×local真值/原native语义/VM+jump/回读通过，[独立review](reports/local-host-v3-independent-review.json)重构逐字节一致。实际`TGGfxUISceneClient.StartMatch`已全解VM1965/跳转通过，无travel/NetMode写，只关闭UI/设in-match等，保护包逻辑padding限制已记；解包仅sandbox。v3只加mode2 localPC现有初始化分支，保DS1/remote3/no NetMode/Pawn/GRI/loading强写；10处既有Log→Warn诊断。用户已“方便，继续测试”，runtime获停机实体overlay部署+Ordinary600/SourceCatalog/100级/同Map540授权，实际启动/hallready/PVE HUD/人物日志/listen与清理仍待报告，勿抢完成或另起GUI。非smoke Count1/DSKey共享绑定仍[未解决](reports/multiplayer-room-allocation-static.json)，不是关smoke即多人。

**候选更正：** native150/0x96真实为整数`<`，v1误标`<=2`/实际<2排除Listen2；v1刚启动静态阻断后精确held stop，226秒清理通过/无功能结论。[core更正](core/reports/listen-guard-correction.json)保留旧错，v2`NetMode<3`/hash2af8…3d96的[6项重测](core/reports/listen-candidate-v2-verification.json)含真实循环交叉，[v2独立复现review](reports/listen-v2-independent-review.json)另立（旧v1review不沿用）。20:15停服物理overlay替换/原包未改；后续真实房间遇catalog漏索引尚未验listen，不热改。

600秒人工基线已闭环（[简报](reports/human-pve-practice-summary.json)）：459样本目标UDP0、清理通过/原save未变；真实练习HUD/过场不算正常房间或多人通过，精确Map/Mode/Sub/NetMode未核。仅workspace测试DB一行成熟进度对照level100/exp9574910已应用，经core review，门槛仍待验。当前v2同大小115973244B/306B四体，只双表Notify加31B listen URL、双表InitGame以`NZLocalRoom` opt-in的`NetMode<3` guard允许0/1/2拒绝Client3，不写NetMode/表/offset/size。overlay已实体隔离，其他素材链接只读、旧源CookedPC.source-link保留；候选/回滚/DB/沙箱不入Git。下一启动等root/runtime协调；[接力页](docs/next-session.md)列当前证据及回滚。

1. 有效server/listen探测151/149样本、目标UDP均0，目标AD34世界未证实。后续F8轮已确认真实大厅，一次F8未见Console/未执行open，144样本UDP0、清理通过（[简报](reports/console-f8-runtime-summary.json)）。只读image工具7项非游戏fixture及独立review通过；host一次采样集成已复审并完成真实300秒轮次：[最新简报](reports/image-ui-runtime-summary.json)。当前游戏身份核验成功，但首个PEB 8B读即Win32=5、read=0/sections空，没有dump，未绕保护；236样本UDP0、控制器约307秒后持句柄清理通过，游戏/entry/controller/sampler/TCP/UDP独立无残留、原save未变。PVE“自建房间/单机训练”定点点击无可见变化，输入投递未证实。下一步先由root/相关agent区分受支持的输入投递和正常进图路径，不重复访问拒绝采样、不盲猜argv或另起GUI/UAC；静态复核未证明UIPI根因。仅用受支持的computer-use API控制UI，不自行混用PowerShell UI Automation替代。仍无native世界或双端PVE成功。
2. 修正 host/core 的环境变量、helper 位置和 stop-file 生命周期契约；审阅项必须在 native 托管验收前闭环。
3. 引擎真正加载地图并监听后，再连接真实房间/角色链路；随后安排两个不同身份的客户端进入同一 PVE 实例。
4. 分别验收玩家、敌人、伤害、死亡/复活、波次/任务进度与结算，再扩展模式。

F8结果有输入投递限制：后续定点UI点击同样未改变大厅画面，computer-use输入是否进入受保护管理员游戏尚未证实。不能把未观察到Console当成F8不可用；后续先区分输入投递与游戏功能。

用户将正常启动说明指向 `E:\夸克\NZ2026\安装说明`。已完整核实实际文件 `安装说明.txt`（单行）：**解压后右键管理员启动 GM 登录器，选择“使用原有单机存档”，再启动游戏。** 此来源明确要求管理员；当前普通权限实验没有复现该条件。如何执行管理员隔离对照由主代理协调，不能把 `RunAsInvoker` 视作等价。详见 [已知启动条件](docs/known-startup.md)。

`host/admin-baseline.ps1` 已准备，Ordinary/NativeWorld 分离；四项独立审阅已由 `sync_recon` 复核闭环。专用账号 `COOP26_baseline` 已在隔离库注册；preflight 的历史输出为 UIN100003/4077B handoff，但本次真实 entry/ZONE 日志为 UIN100001，账号映射须按当前库核验，禁止硬编码。早期未证实存在的 UIN424242不作有效基准。`reports/admin-preflight-verification.json` 的组件检查通过，不代表后续提权游戏清理成功。首次 RunAs 因误用不存在的标准 PS7 路径立即失败：无 UAC、无 PID、无游戏，见 `reports/admin-uac-launch.json`。修正为真实 Store PS7 后正常 RunAs 已运行，180 秒原报告为 `reports/admin-ordinary-20261203-183847-538.json`；已见 shader 初始化与 ZONE 大厅类查询、原 save 未变，但原清理核验误报，后来通过专门管理员清理确认进程退出。普通引擎/大厅协议已恢复，画面未直接验收；原报告仍`ordinary_baseline_verified=false`，不得擅改历史。

完整状态见 [任务看板](docs/taskboard.md)，实测边界见 [证据矩阵](docs/validation.md)。

Git首快照`ca22cc6`、Listen/F8/image组件`31fc13d`及真实image/UI节点`c363424d464676e0a56691920725546df9c71e9f`均已推送main并经SSH远端复核；后两次分别22文件/155829B、12文件/123201B，无dump/截图/沙箱/全局个人文件。后续实际运行节点继续阶段提交，以git log和远端复核为准。当前`project_docs_v2`独占index/commit/push，开发agent声明稳定清单后才纳入，禁止并行写index。全局个人文件及备份仅在本机`.codex`，绝不暂存本仓库。

## 运行与记录规则

- 用户已授权把相关进度、研究源码/文档/精简证据提交并推送 `git@github.com:diaoleilaomohai/nz2026-multiplayer.git`。当前 Git 负责人为 `project_docs`；按稳定快照 allowlist、小步提交、复核暂存范围/敏感信息/大文件后推送，记录真实 commit 与远端结果。不上传 sandbox、个人存档、游戏资源/复制EXE、第三方依赖、构建二进制、全局个人AGENTS。详细规范见 [development.md](docs/development.md)。
- 新研究先按可复用产物/持续迭代/多agent接力/审计回滚需求评估Git价值，给简洁理由；轻量问答不机械建库，已有仓库先检查上下文避免嵌套init。本项目明确值得Git且用户已授权。用户选定本次及后续agent提交署名 `Codex <codex@openai.com>`，采用仓库本地设置，不擅改全局Git配置。
- 使用证据和最小可逆变更，必要测试与独立审阅后推进；遇阻先由主会话召集相关 agent 共享证据/列假设/定最小区分实验与负责人并落文档，不反复盲试，不把困难直接交给用户解题。
- 默认用户不会编码，agents承担构建、运行、诊断和可用交付；仅确实缺失信息或用户必须完成的系统确认交给用户，不把修代码/跑命令当成用户义务。
- 路径/命令使用安全引用与结构化参数，文件操作用 LiteralPath；不将 JSON 序列化当 shell 转义，不跨壳拼接危险操作，原生 cmd 仅确需且正确转义。不重用 HOME/CODEX_HOME 等系统变量；后台进程隐藏，合理超时、精确归属、可靠清理。

- 原始游戏、原个人存档不作为实验写入目标。运行壳位于工作区；大型素材联接只按只读方式使用，补丁不得写穿联接。
- 只停止本任务启动并记录身份的进程；不能结束用户已有游戏或虚拟机。不要修改全局防火墙、系统代理或系统级配置来掩盖问题。
- 证据分为静态分析、组件验证、真实引擎运行、双客户端实战。报告必须明确属于哪一级。
- TCP 探测、UDP 占口、进程存活、日志出现或 ready JSON 单独均不等于多人 PVE 完成。
- 原始失败报告不可被后续结果覆盖成成功；新实验使用新记录，文档注明已被哪条新证据更新。
