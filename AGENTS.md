# COOP26 项目持久记忆

**用户明确暂停（暂停记忆记录于2026-12-04 10:21:42 +08:00）。** 停止研究、开发、测试、GUI和常规提交；必须等待用户明确“继续”后再恢复。主任务未完成。最后实际100629-199已10:14:06全清，runtime10:21:00再次确认本任务game/entry/server/controller/observer活动0。当前实体overlay仍22dbe984871165948d66f011d02f21ea70b10aa76e8e43e41b85365d5b52ede2，Base180/ZONE55206，不部署新候选。

暂停未验证清单：仅工作区`core/build_character_scheduler_diagnostics.py`未跟踪；私有sandbox/character-scheduler-probes-v1/UTGame.character-scheduler.u及manifest.json已生成（SHA4c16770369c0712a731f8cbae86089ab72a735326abb498022e3f69129ea3dfe，115973244B，相对22dbe仅Show59差字节），**core tests尚未写/跑、独立review未完成、未部署/未运行，不是ready**，源码保留未纳本暂停提交，私包/manifest不入Git。拟新-239/PID bit0=IsProcessingAvatarData(queue非空)、bit1=PCCtimeractive，不能和已实测selector/local混用。用户继续后先补tests/继承override单名称核查+独立review，双PASS后才能停机部署，绝不直接launch4c。

作用范围：`D:\work\nz2026-multiplayer` 及子目录。此文件是项目级共享记忆；用户授权的全局开发偏好另存本机用户配置目录，不随仓库发布。会话日期与文档日期采用 Asia/Shanghai；当前阶段日期为 **2026-12-04**。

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

**最新material722e实测仍失败/回Map540普通房间，完整清理无实例。** [简报](reports/local-material-runtime-summary.json)/[raw](reports/admin-ordinary-20261204-090806-040.json)/[stop](reports/owned-stop-admin-ordinary-20261204-090806-040.json)/[postrun](reports/local-material-postrun.json)：49424→entry51792→held game39436、ZONE55206，09:09:13 start，24=11秒PID257gate1；09:12:13=180秒人物UIN100001/NM2、同PID257gate3，16统计183秒，09:14:45已回同Map540普通房间，无HUD/任务计时，owned7777已释放。09:15:54.997精确heldstop，474.116秒/428样本，09:16:20独立进程TCP55206等/观察UDP全0，sourcepkg/save/Base180原hash，overlay722e。原ByPRI实际选中/IsLocalPRI值/PCC实现/AvatarCharStatus/native调用命中未观测，不能声称真实material流程已执行或把阴性归native失败；0xab92仅FORBID_TALK非人物进展。

前一[ARM跨日结果](reports/arm-fallback-runtime-summary.json)仅fallback许可未改变180/183秒，无HUD；reach未证，不等DynamicLoad执行失败，428.325秒/388样本完整清理/原hash不变。

前一[object-state结果](reports/object-state-runtime-summary.json)也是早0/24不可关联、晚UIN100001/ID257=27，180/183秒后回大厅，无HUD，352.36秒/319样本完整清理。

**T39实际selector/local早晚同PID257均3、仍失败，完整清理无实例。** [简报](reports/character-route-runtime-summary.json)/[raw](reports/admin-ordinary-20261204-100629-199.json)/[stop](reports/owned-stop-admin-ordinary-20261204-100629-199.json)/[postrun](reports/character-route-postrun.json)：35932→entry3484→held game51832，10:07:33 Map540 start→44 postBegin新-239PID257=3（ByPRI1/local1），10:10:33=180s232/34=181s233 UIN100001/NM2及同257=3，37Stats184s，owned7777临时后释放；10:12:15失败结算，无HUD/任务计时/未观察回房。仅排两采样点许可false，不证实际PCCbody/material/Begin append-timer尾或native完成，authUID替代不实施。10:12:52.187精确heldstop/57finally，388.046s/349样本，10:14:06独立进程TCP/观察UDP全空，sourcepkg/save/Base180原hash，overlay22dbe。newschema非旧readycache/七bit，早PBP UIN0不合并，ab92仅FORBID_TALK。

**下一T40仅同位置Show helper单body换queue/timer两位，未候选定稿/双审/部署/GUI。** 最终bit0=原IsProcessingAvatarData()即AvatarCharStatus非空，bit1=GRI.IsTimerActive('ProcessCharacterCreation')；0/1/2/3分别none/queueonly/timeronly/both，仅nonnulltypedcontext解释，不代表PCCbodyhit。原StartpostBegin/late位置、typedPRI-GRIguard、报告通道、全部功能保留，26ref预算不加第三位，不清timer/强Restart。Begin内StarttimerActive对NM2可早退是有依据但未命中假设，下一区分状态而非已认根因。

[LocalPRI身份静态更正](core/reports/local-pri-identity-static.json)：IsLocalPlayerPRI实际Engine脚本74disk118VM（Owner→PC.Player→LocalPlayer非None），非旧称native；旧artifact/审阅调用安全结论不变。FindLocalPlayer原脚本224/332按GRI.PRIArray的PRI.Uin==LoginUIN返回首匹配，无LocalPlayer依赖；仅未来非空exact当前PRI+typed reciprocalOwner方案准备，未预算/实现/测试，不当独立认证/唯一玩家/多人证明。current22dbe不变/无GUI。

[GRI watchdog实际证据](core/reports/character-processing-watchdog-static.json)完整11tags/6819B证MaxSetCharTime typedFloat180；缺臂/unprocessed elapsed>Max时设1秒ForceReturnRoom并跳过Cache/PreLoad/BeginProcess。与180/183相符但实际GRI类型/本轮命中未正控，不写已确证根因；不改watchdog/菜单SkipAllProcessing/强资源LoadingRestart或造PC。

runtime[独立arm静态](reports/first-person-arm-fallback-static.json)已核3实际函数：NM2 local缺原NM0 arm fallback许可，setter先赋arm资源再通知已有Pawn，不先依赖Pawn。前置cache/readiness仍可阻断，不能同时改多处。RestartPlayer先等loading完成通知再spawn，viewport仍需first-player/Pawn；晚人物回调不等加载完成。

**上轮timeout15诊断阴性且已精确恢复180/清理闭环。** [简报](reports/timeout-probe-runtime-summary.json)/[raw](reports/admin-ordinary-20261203-230813-031.json)/[stop](reports/owned-stop-admin-ordinary-20261203-230813-031.json)/[恢复](reports/timeout-probe-postrun-restore.json)：31580→entry32436→held game46644，23:09:32 Map540 start→23:12:32人物232/233均2（180秒）→34统计（182秒），7777于23:13:09已释放；23:14:02仅失败结算/未通关，无HUD/任务计时。与同observeroff的22:22 hostUI基线相比人物时序偏移0，不支持所选文件/property直接控制该180秒事件；in-process有效值未直读，仍不能断言实际driver或排除全部网络等待。23:14:04heldstop，356.556秒/324样本，23:14:29独立game/entry/server/controller/端口全空，workspace config exact回原180 SHA39a359…e4750a7，overlay0baba/源config/包/save不变。15不保留默认，不继续猜改其他timeout。

对象状态[组件](core/reports/object-state-diagnostics-verification.json)/[独立review](reports/object-state-independent-review.json)/[部署](reports/object-state-deployment.json)证candidate`b18d0d6b85cffc3d04aa8fd1a577094daee9ae5f272f3a710c718938bcb59e17`基于0baba仅3scripts/238B，768/12288+131独立cases、typedcontext/native原点/完整mask通过。新`-239`七bitmask/itemPRI.PlayerID，不再旧localbool；NMstage item为PC.TGPRI.Uin、正控仍map540。身份0/冲突不合并PC，限定关联不是native对象地址唯一性证明。no-store/strict1owner/observeroff/Base180，无新增guard或强写；late在原InitialComplete=true前。[InitInputSystem静态](core/reports/local-player-interface-static.json)可由GRI ready调用Character，不证明晚回调来自ServerLoad query失败。

此前[65008 observer实测](reports/owned-ds-observer-runtime-summary.json)提前start66.269秒identity/bound就绪，覆盖358.813秒归属UDP0/unknown0/TCP采样[]，仍180秒人物/183秒统计、仅失败结算；365.962秒/331样本完整清理、65008可独占重绑，原hash不变。阴性限此IPv4端点窗口，TCP每秒样本可漏短尝试，bind改变ICMP/retry，未定位native根因。timeout准备/review/可逆部署证据保留于[配置层](core/reports/timeout-config-layer-static.json)/[独立review](reports/timeout-probe-independent-review.json)/[preflight](reports/timeout-probe-preflight.json)，均非修复。

[最终fixture7](reports/owned-ds-observer-fixture.json)/[独立review](reports/owned-ds-observer-independent-review.json)/[preflight](reports/owned-ds-observer-preflight.json)同exact hash通过，仅组件：真实自有Python child/临时UDP、synthetic mapping与额外ambiguous row注入，生产65008未被fixture绑定。正式observer固定127.0.0.1:65008/exact隔离TGame、UDP exclusive/noresponse、held query-only身份及逐包源UDP唯一PID归属；unknown只计数，已归属只time/sourceport/length/SHA256，无payload/key；TCP只本PID remote127:65008每秒状态；600秒/4096包与精确finally。silent bind改变closed-port ICMP/retry、TCP阴性漏短connect/RST限制保留，不当DS/ready或因果证明。[nativePing静态](core/reports/pingds-endpoint-static.json)/[配置](reports/runtime-netdriver-config-static.json)仍未证真实transport/active driver/180秒根因，不改port/timeout或伪握手。

**上轮单owner hostUI已完整失败/清理。** [简报](reports/host-ui-runtime-summary.json)：22:23:38start/43正控260/NM2/guardLocal0，22:26:38 -232/-233均2→41统计/52markhalo；无a213却7777于22:27:16释放、47回Map540普通房，无HUD/任务计时。395.188s/357样本，22:29:03heldstop/08finally/23独立进程/TCP/观察UDP全空，strict1owner/1start持续成立、原save/原包不变。UI只改失败呈现，底层约180秒回退未解；UIRoot共享对象也不是产品host/remote身份隔离。

[有效probe-v3](reports/zone-probes-v3-runtime-summary.json)已证22:06:26 NM2/guard紧前此PC Local0、22:09:20普通timer及21 RealCharacter晚回调确实执行；不能再推人物未执行、所有PC不local或localfalse唯一根因。旧probe-v2入口false在Super前不能推guard值，旧context/Return-padding错误及更正均保留于[证据矩阵E48–E54](docs/validation.md)。[原包同图对照](reports/original-room-control-runtime-summary.json)正常Map540/Mode260/Sub4097普通PVE世界/HUD/下水道任务/计时28:42→26:55成功，非练习；仍无双端/共享AI/伤害/死亡/进度成功。

当前物理overlay为character-route-probes-v1，SHA`22dbe984871165948d66f011d02f21ea70b10aa76e8e43e41b85365d5b52ede2`，回滚local-material722e；只停机替换。SourceCatalog只server只读原Client资产，entry/DB/config/log仍workspace，Ordinary/smoke=true禁native allocator；ROLE/ZONE/GM=55105/55206/55180、register55181（默认ZONE55106未迁移）。新-239两位selector/local非readycache/七bit，smoke65008非DS，临时7777非ready。AD43Map540/AD34Map457分开，UIN100001隔离DB，原个人save不动，非smoke成员/endpoint/token仍待解。

Git最新已SSH push并通过只读HTTPS远端引用精确复核为`73a1010644dbd61b33cb59ba86547c81d7959255`（selector/local实测及完整清理，11files/194252B）。`23b560b`为ARM准备/启动（该次SSH读回超时后HTTPS精确复核），`3b55536`为watchdog/arm静态；其他历史以`git log`及矩阵为准。`project_docs_v2`独占index/commit/push，稳定allowlist阶段提交；全局个人文件/备份只本机.codex，不入库。

## 运行与记录规则

- 用户已授权把相关进度、研究源码/文档/精简证据提交并推送 `git@github.com:diaoleilaomohai/nz2026-multiplayer.git`。当前 Git 负责人为 `project_docs_v2`；按稳定快照 allowlist、小步提交、复核暂存范围/敏感信息/大文件后推送，记录真实 commit 与远端结果。不上传 sandbox、个人存档、游戏资源/复制EXE、第三方依赖、构建二进制、全局个人AGENTS。详细规范见 [development.md](docs/development.md)。
- 新研究先按可复用产物/持续迭代/多agent接力/审计回滚需求评估Git价值，给简洁理由；轻量问答不机械建库，已有仓库先检查上下文避免嵌套init。本项目明确值得Git且用户已授权。用户选定本次及后续agent提交署名 `Codex <codex@openai.com>`，采用仓库本地设置，不擅改全局Git配置。
- 使用证据和最小可逆变更，必要测试与独立审阅后推进；遇阻先由主会话召集相关 agent 共享证据/列假设/定最小区分实验与负责人并落文档，不反复盲试，不把困难直接交给用户解题。
- 默认用户不会编码，agents承担构建、运行、诊断和可用交付；仅确实缺失信息或用户必须完成的系统确认交给用户，不把修代码/跑命令当成用户义务。
- 路径/命令使用安全引用与结构化参数，文件操作用 LiteralPath；不将 JSON 序列化当 shell 转义，不跨壳拼接危险操作，原生 cmd 仅确需且正确转义。不重用 HOME/CODEX_HOME 等系统变量；后台进程隐藏，合理超时、精确归属、可靠清理。

- 原始游戏、原个人存档不作为实验写入目标。运行壳位于工作区；大型素材联接只按只读方式使用，补丁不得写穿联接。
- 只停止本任务启动并记录身份的进程；不能结束用户已有游戏或虚拟机。不要修改全局防火墙、系统代理或系统级配置来掩盖问题。
- 证据分为静态分析、组件验证、真实引擎运行、双客户端实战。报告必须明确属于哪一级。
- TCP 探测、UDP 占口、进程存活、日志出现或 ready JSON 单独均不等于多人 PVE 完成。
- 原始失败报告不可被后续结果覆盖成成功；新实验使用新记录，文档注明已被哪条新证据更新。
