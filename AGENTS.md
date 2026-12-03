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

**单owner hostUI失败/清理完整，无游戏或observer实例**（[简报](reports/host-ui-runtime-summary.json)）：22:23:38start/43正控260NM2guardLocal0，22:26:38 -232/-233均2→41统计/52markhalo；无a213却7777于22:27:16已释放、47回Map540普通房，无HUD/计时。22:29:03heldstop/08finally/23独立进程TCP观察UDP全空，395.188s/357样本、strict1owner/1start持续成立、原save原包不变。UI只改失败呈现，底层180秒回退未解，不是人物/联网修复。下一[静态nativePing证据](core/reports/pingds-endpoint-static.json)+localhost65008只收/不回复observer方案会诊，先证实际旧endpoint活动，不跑GUI/伪握手/抓系统流量/改port或timeout；actual native原因仍未证，新功能候选未调度。

observer[独立静态/API review](reports/owned-ds-observer-independent-review.json)已PASS（未bind/未GUI）：固定127.0.0.1:65008 UDP exclusive/noresponse，held query-only游戏身份+逐包源UDP表唯一PID归属，unknown只计数/不留元数据，已归属只time/sourceport/lenhash，无payload/key；TCP仅本PID remote127:65008每秒状态，600秒/4096包上限，controller持子句柄/精确finally。实际运行必须先JSON bound+identityready再人工start，当前尚未运行。silent bind改变闭端口ICMP/retry、TCP阴性漏短RST限制保留，不将观察器当DS/ready；[配置](reports/runtime-netdriver-config-static.json)类名TcpNetDriver不证明runtime TCP或active driver。

**observer最终组件/增量review已PASS，生产65008尚未绑定/无游戏实例。** exact observer`2d84dce0…8248d277`/controller`21e95b8e…d2f1da92`，[真实自造child fixture7](reports/owned-ds-observer-fixture.json)用临时UDP检查身份/错父创建/真PID/unknown及ambiguous拒绝/noresponse/timeout释放rebind/child退出；synthetic mapping和额外ambiguous row注入限制作实，非游戏证据。[最终review](reports/owned-ds-observer-independent-review.json)/[preflight](reports/owned-ds-observer-preflight.json)同hash、PS7 Parse/ValidateOnly/当前runtime0及65008空通过；生产CLI固定65008/exactTGame无fixture绕验，receive_started_utc可对齐ZONE。可供后续限定诊断运行，实际先bound+identityready/noerror才人工start；无DS/ready/新功能成功结论，root尚未新GUI调度时不空起。

**有效probe-v3 run220518-913已清理闭环，无活动实例**（[简报](reports/zone-probes-v3-runtime-summary.json)）。8132→38240→TGame36868：22:06:20 map540 start，26 -229260/-2302/-2390 guard紧前各一次；**22:09:20 -232=2普通timer、21 -233=2 RealCharacter晚到**，人物阶段未执行/localfalse单项根因均不能成立。23统计423d/30失败a213同default0/65008；22:10:35 7777释放仍65%loading，无HUD/未观察回房。22:11:37held stop/42finally，383.327s/348样本独立全空/原save原包未变；31856首次未进engine原因未得非功能失败。下一root已批准**单owner私有hostUI实验**：保diag/loader不变，只两PBP UIguard NM2/3走既有StartMatch+SetInMatch；static UIRoot共享对象不隔离remote，仅本次1owner smoke实验，后续产品需严格host identity。候选静态review/部署已完成并活动测试（见上），实际功能未验，不新增全体PC或UIbypass。

本轮-239已在真正guard紧前（Super/setup之后），因此可证**此PC在该次guard处不满足IsLocalPC条件**；仍不能推“无LocalPlayer”或所有PC/全部时间点。旧probe-v2入口false在Super前的限制继续保留，不与新位置混用。

probe-v2真实证据/覆盖缺漏保留（[简报](reports/zone-probes-v2-runtime-summary.json)）：988781…741b39于21:47:31起，21:48:47 map540 start、52 -229260/-2302/-2390入口PBP；21:49:13精确stop，106.623s/96样本独立全空/原save原包不变。无加载成败/可玩世界结论；入口Local0在Super前，不能推guard值0或未走。Return前rootNone风险未证引擎后果，旧VM/表达式/mask审阅不足，已由[padding更正](core/reports/zone-padding-correction.json)关闭，旧错不抹。缺-231/232/233不等函数未执行，运行probe-v3可见性仍待验。

**位置限制更正**：旧-230/-239在PBP入口VM0/15，SuperPBP在VM167..177，真正host guard在VM288/IsLocalCall327；入口LocalPC0不能推guard时值为0，也不能断言该guard未走。下一仅诊断将-239移到guard前的UIClient非None分支，保入口NetMode/Init正控，Return后不可达padding/完整review一轮闭环，不新增功能。新源码稳定后与已实测NM2历史同节点Git，不等下一功能结果。

- 原包同Map540/mode260/sub4097/sourcecatalog/账号对照，正常房间进入普通PVE场景/人物HUD/下水道任务，计时28:42→26:55；319.788s精确提前清理/独立无残留/原save原包不变。未验共享AI/伤害/双端。见[原包对照](reports/original-room-control-runtime-summary.json)，矩阵E43。
- v2、v3 listen候选都真实room/start后约40%加载报失败，owned7777仅临时出现后释放、回房，地图完成/NetMode未核。v3于21:14:49 start、21:17:52统计423d/59失败a213同v2 body（smoke127.0.0.1:65008/ReqCmda11a/FailReason0），7777于21:15:52/17:22见、18:22释放、19:15回房；334样本target55108=0，367.601sheld退出/独立进程TCPUDP空/原save原包不变。见[v3简报](reports/local-host-v3-runtime-summary.json)，矩阵E46；临时端口不是ready。
- v3 2048全byteNM×local真值/真实native语义/VM+jump/独立byteexact通过，动态UIStartMatch完整VM1965无travel/NetMode访问。仅localNM2增加既有PBP/loader初始化，保DS1/remote3，不强写NetMode/Pawn/GRI/loading，10处既存Log→Warn；**真实运行仍失败，Warn/abslog不可见不等函数未执行**。组件/静态强线索不当确证根因/修复。
- 下一先只读核查authenticated ZONE numeric诊断的no-store路径：精简字段/标记、真实不落库控制流、日志链路与回滚，经独立review才候选/新运行。实际OnlineDS/PC/GRI阶段不可见，不再泛改guard、不UI bypass/盲猜URL/端口。root只指挥，runtime/core执行，用户不负责编码。
- 探针旧ac9f曾4096参数通过却因context skip55/31小于完整call56/32在复制前被独立阻断，旧失败保留/从未部署。新hash988781…741b39修两uint16并新增真实AST跨度交叉/4096重测，[独立review](reports/zone-probes-independent-review.json)已PASS：9scripts/799B精确mask、全包无既有caller/3输入配置无binding、每helper单次报告。真实server0xa017 key[-240,-200]仅log.Printf后return，无store/reportLocalMatch，-260/结算另路不发。复用exec报告-229正控/-230实际NM/-239local/-231Query失败/-232普通nonchallenge分支/-233RealChar，不改新功能guard/system状态；缺-232或-231不等函数未执行，正控可见而stage缺仍查site/helper。
- 当前workspace实体overlay为v3 `28b0bf4647048c7237eddf43d983efec5973626729cc69db4406b6300f5262c4`；原包`3cb93b6907601755cea433a6bc7406e7f5ad64d89353f355f38dfc93ffaf748b`未改，旧源CookedPC.source-link保留。替换/Restore只停机，精确junction不递归，禁止写穿其他只读素材。账号只workspace测试DB，level100/exp9574910一行对照有本机备份/精确恢复，原个人save未动。
- SourceCatalog仅server只读原Client资产，限Ordinary/smoke=true禁native allocator；entry/DB/config/log仍workspace。Go WalkDir不follow Maps根junction造成过假missing，AD43/AD34原文件实有；当前实际图为AD43 Map540，首候选AD34 Map457不能混用。
- 失败保留：v1将native150/0x96误标<=，真实<，旧guard<2排除Listen2；旧测试/evaluator镜像通过结论撤销，刚起后精确停/226.352s清理。v2<3经真实IsFinishTrain循环独立交叉更正，见[更正](core/reports/listen-guard-correction.json)。旧包/报告绝不改成功。
- 非smoke ZNStartMatch仍Count1/单成员、随机DSKey与allocator token/共享owner endpoint绑定未证。见[有限静态证据](reports/multiplayer-room-allocation-static.json)，不是关smoke即多人；host可运行后再窄恢复真实成员/广播/peer connect，保留真实ready与生命周期，不重写server或盲改port/key。
- F8/CUA投递未证实不判Console不可用；真实image首PEB8B读Win32=5/read0/无dump，不绕保护。历史加密日志/原helper进程内Exec配套缺失仍是可观测限制；旧server/listen argv仅大厅/UDP0不证明UE3不支持。详见矩阵E25–E32。

原说明要求管理员GM→原有单机存档→启动游戏，但COOP26仅用隔离专用账号/DB复现权限条件，不碰原个人save。实际账号按当前库核映射，历史preflight100003与真实100001分开；UIN424242未证有效。普通管理员旧清理误报保留，后续持句柄/未知归属不报0已闭环，见[已知启动条件](docs/known-startup.md)。

Git最新已push main并SSH远端复核为`39c633af61402a3de1a22149e602fa50a816c81e`（v3失败完整节点，9files/144932B）；`63d199d`为v3源码/验证、`1b0bec8`为原包同图成功。当前`project_docs_v2`独占index/commit/push，稳定allowlist后阶段提交；全局个人文件/备份只本机.codex，不入仓库。当前更精简接力编辑随下一实质节点纳，不为文字单独commit。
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
