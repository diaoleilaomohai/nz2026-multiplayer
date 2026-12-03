# 接力入口：COOP26

更新：2026-12-03（Asia/Shanghai）。Project ID `nz2026-multiplayer`，代号 `COOP26`；工作目录 `D:\work\nz2026-multiplayer`，文档 `<projectId>/docs`。先读此页与根 [AGENTS.md](../AGENTS.md)，无需回看全部聊天。

**当前无活动游戏：v3失败/清理已闭环，实际初始化仍不可见。** [最终简报](../reports/local-host-v3-runtime-summary.json)、[原报告](../reports/admin-ordinary-20261203-211333-335.json)、[精确stop](../reports/owned-stop-admin-ordinary-20261203-211333-335.json)：controller37704/entry44676/TGame43264，Map540/mode260/sub4097于21:14:49真实start，约40%加载未完成/无可玩HUD。21:17:52统计423d、21:17:59失败a213（与v2 body相同127.0.0.1:65008/ReqCmda11a/FailReason0）；ownedUDP7777仅21:15:52/21:17:22阳性，21:18:22释放，21:19:15回房，target55108全334样本0。

10处选定Warn前缀和native abslog未观测，**不能据此认定函数未执行**；实际初始化步骤未观察到。367.601s授权held提前停，游戏exit/归属明确/cleanup0，独立进程/TCP/UDP全空，原save/原包hash未变。v3窄host guard适配没有解决同图加载；下一先审阅authenticated ZONE numeric no-store诊断路径，让初始化实际阶段可观测，先证不落库/精简字段/独立review再讨论候选，不继续泛guard或重复参数。新GUI先向root/runtime取调度。

**最新原包同Map540普通房间对照已成功进图并清理，无活动实例。** [最终简报](../reports/original-room-control-runtime-summary.json)、[原报告](../reports/admin-ordinary-20261203-204953-200.json)、[精确stop](../reports/owned-stop-admin-ordinary-20261203-204953-200.json)：controller41176/entry43588/TGame43512。仅workspace物理overlay UTGame从v2换私有原包hash3cb…748b，[准备](../reports/original-room-control-preparation.json)和[启动](../reports/admin-original-room-control-uac-launch.json)确认同账号/等级对照/DB/sourcecatalog/Map540 mode260 sub4097，其余不变，原包/原save未动。

20:51:02 room1→20:51:05同smokeStart AD43/65008；20:52:48真实普通PVE场景/人物HUD/“穿过下水道区域”任务、计时28:42→20:54:36为26:55，HP10000/attack200/雷达敌标可见。无known7777/55108/65008，9989与动态UDP仅作记录。未验伤害/共享AI/双端。319.788s受控提前清理、288样本、held退出/归属明确/无错误，独立game/entry/server/TCP/UDP空、原save/原包hash未变。

**对照结论**：相同图/账号/catalog/房间链原包能进入普通可玩PVE，v2 listen加载约40%报失败；问题收窄到候选listen路径，确切初始化机制仍未证。后续合并最小host-only init+诊断现已生成v3，但仍有下面动态override阻断，未修功能；下一GUI等完整审阅/组件与root调度，不自行重复实例。

**v3全部部署前阻断已解除，runtime已获新测试授权，实际运行待状态。** [组件验证](../core/reports/local-host-candidate-verification.json)/[独立review](../reports/local-host-v3-independent-review.json)：候选hash`28b0bf4647048c7237eddf43d983efec5973626729cc69db4406b6300f5262c4`，115973244B同长，3物理body，2048全byte NM×local真值/原native语义交叉/VM+jump/回读通过；对诊断base659B差异主要为指令位移，不是659B新逻辑。仅PBP原Client3分支加localNM2，loader原localPC0加2，DS1/remote3行为保留，无NetMode/Pawn/GRI/loading强写、无UI bypass。10处既有Log→Warn/消息AST不变，运行可见性仍待验。

实际`TGGfxUISceneClient.StartMatch`经只读LZO解析全解VM1965/跳转验证，无open/travel/ConsoleCommand/StartStandalone或NetMode访问；用途为关room UI/设in-match/清task与元数据，base StartMatch空stub。私人顺序解包缺640B逻辑padding，选体以header/signature定位而非错用原serial offset，已记review限制；deps/54MB展开包/115MB候选不入Git。用户已回复“方便，继续测试”，runtime获**停机实体overlay部署+Ordinary600/SourceCatalog/100级/同Map540**授权，先收实际launch/hallready；主机可玩HUD、人物OnlineDS/PC/GRI诊断、持续监听/NetMode和最终清理仍待本轮，不能提前标功能通过。

[多人分配静态证据](../reports/multiplayer-room-allocation-static.json)还明确：非smoke路径的现有ZNStartMatch仍Count1/单成员，DSKey在builder随机生成，与allocator token/共享owner endpoint关系未证；关闭smoke不是多人实现。后续需窄范围恢复真实成员迭代、共享endpoint/token及peer connect，保留真实ready/生命周期，不盲port/key、不重写整个server。Git只收稳定源码和精简证据，排除core/deps/展开包/115MB候选/回滚/DB/截图。

**最新里程碑：真实room1已创建并收到Start0xa113，索引阻塞后已受控停止。** [v2启动](../reports/admin-listen-v2-uac-launch.json)、[358.532秒原报告](../reports/admin-ordinary-20261203-201642-654.json)、[精确stop](../reports/owned-stop-admin-ordinary-20261203-201642-654.json)：本轮房间mode260/map540/sub4097，强制练习门槛越过；不把level100对照当唯一原因。runtime/root确认Go localmatch catalog的WalkDir不follow overlay `Maps`根Junction，造成假missing；原AD43/AD34文件实际存在，不能写资产缺失已实锤。20:22:35精确提前停/全清，正常进图/监听仍未验。

此前**v2 SourceCatalog轮已完整清理，未有PVE就绪结论**：[最终简报](../reports/listen-v2-room-runtime-summary.json)、[545样本原报告](../reports/admin-ordinary-20261203-202647-884.json)，controller31472→entry30084→TGame28240。20:30:49 room1 mode260/map540/sub4097，20:30:52 realStart members1 smoke（广告65008非真实DS），20:30:58客户端local参数，影溯加载约40%。准确端口时间线为20:31:52/20:33:02 owned7777、20:34:38释放、20:35:56回大厅；target55108全545样本0，非持续到清理。

**地图从未确认完成、NetMode未核、无双端**，临时UDP不是listen/联网通过。Port未SetPort→默认7777仍只静态解释；[TDR与core独立解析补证](../reports/room-load-return-tdr.json)确认20:33:55的423d为ClientMatchStat，20:34:02的a213为ReqStartMatchFail，42B解析指向127.0.0.1:65008/ReqCmd0xa11a/FailReason0/TeamMemberNum0。客户端明确报开局失败，**准确机制仍未证，不猜确定超时**；memory_bytes不是wire offset。605.893s后held退出/归属明确/cleanup0，独立game/entry/server/controller/TCP/7777/55108/65008全空，原save/原包hash未变。

索引根分离已让真实开局到达：仅server只读原Client资产，Ordinary/smoke=true禁native allocator；entry仍workspace v2候选，DB/config/log仍workspace。`SourceCatalog`代码在80bfb5a，未改原包/原save。勿另起GUI/UAC、不热改，先取runtime实时状态。

core20:10:43用真实IsFinishTrain循环确认native150/0x96为整数`<`；旧v1“<=2”与旧evaluator误标，实际`NetMode<2`排除ListenServer2，guard通过结论撤销。v1于20:10:42刚起controller43716/entry36984/TGame43324后静态阻断，[精确held stop](../reports/interrupted-candidate-owned-stop.json)让entry退出/原controller finally清理，[226.352秒更正](../reports/listen-overlay-v2-correction.json)确认独立进程/TCP/目标UDP0、原save未变；没有有效房间/功能结论，不是从未运行。

[正式更正](../core/reports/listen-guard-correction.json)保留v1报告/包；源码改`NetMode<3`，v2完整hash见启动记录，[6项重测](../core/reports/listen-candidate-v2-verification.json)新增真实IsFinishTrain array-loop独立交叉；[v2独立复现review](../reports/listen-v2-independent-review.json)已另立，旧v1review保留错误不沿用。20:15停服替换物理overlay，v2/原包hash匹配、原包未改。当前guard以<3为准，新的功能证据另验，禁止热改或重复GUI/UAC。

[600秒人工练习简报](../reports/human-pve-practice-summary.json)、[原报告](../reports/admin-ordinary-20261203-194837-234.json)、[启动记录](../reports/admin-human-pve-uac-launch.json)：controller23248→entry38680→TGame38708，窗口1053106，459样本目标UDP55108阳性0、约607秒结束，持句柄确认退出/归属明确/清理错误0，独立游戏/entry/TCP/本次游戏所有UDP空、原save未变；该轮无客户端补丁/image采样，已经结束。

**路径更正：用户尝试自建房间，被新账号流程强制带入练习。** 19:50:45见PVE过场、19:51:58及19:54:11见新手HUD/计时/“穿过下水道区域”任务；用户称“大都会”，精确Map/Mode/Sub与NetMode未核。正常房间start/NotifyStartMatch/travel日志未观测，因此不是正常建房或房间路径通过。运行时曾见7个归属本次游戏的未分类UDP端口，未做主动包探测，不能把UDP55108=0写成全程无任何UDP，也不能把这些端口当NetDriver。

下一最小工作：runtime的测试账号成熟进度对照经core审阅无阻断，方案仅修改workspace测试DB一行到level100/exp9574910，保留本机备份/前后/恢复；原个人存档不动，不让用户刷练习。**是否解除强制练习仍待真实UI核验**，不发布不必要的原等级/原账号行。

当前v2在私有`sandbox/listen-candidate-v2`，候选/回滚同为115973244B，306B差异仅4个函数体（双表NotifyStartMatch、双表TGGame.InitGame）；31B `?listen?MaxPlayers=8?Port=55108`利用NOP空间等长加入，原NZ选项保留；InitGame仅NZLocalRoom opt-in的整数`NetMode<3`允许Standalone0/DS1/Listen2并拒绝Client3，不写NetMode。6项组件包括真实循环native语义交叉、两图URL与jump检查。包表/offset/serialized/VMsize不变不等于引擎已监听；未知active表选择仍未解码。

实体overlay原20:09准备记录仍留[历史v1报告](../reports/listen-overlay-preparation.json)；[20:15更正](../reports/listen-overlay-v2-correction.json)确认已停服将物理UTGame替换v2。195文件symlink/28目录junction、D盘实体UTGame/原E盘不同fileID/卷与原包hash不变的隔离结构继续有效；旧源CookedPC.source-link保留。回滚停机后用[脚本Restore](../host/prepare-cooked-overlay.ps1)，只移除精确CookedPC junction本身并将source-link改回，不递归删除/写入链接目标。候选115MB/回滚/DB/完整manifest均ignore，Git只存源码/精简证据；门槛/正常房间/监听分项验，启动前问runtime实时状态。

## 目标与分工

- 用户要求主代理**只指挥**，技术工作全部由 subagent 执行。
- 为 `E:\夸克\NZ2026\本体\NZ26`（NZ26 v105/UE3 Win64）实现 LAN/Radmin 多人；**PVE 优先**，PVP与更多模式随后，公网后续。
- 当前 host/运行负责人 `pve_runtime_v2`（接替 game_recon），核心负责人 `pve_core_v2`（接替 sync_recon），文档/Git负责人 `project_docs_v2`（接替 project_docs，独占index/commit/push）；toolchain_recon 的玩家端组件已交付。历史报告保留原负责人名，不覆盖他人实现。
- 原游戏/个人存档不改；大资源联接只读。VMware 在 `D:\VM`，已有用户 VM 仅盘点，未改动。

## 必须使用真实 PowerShell 7

禁止 PS5 与任何 `powershell.exe`/`WindowsPowerShell` 间接调用。本机实际执行文件：

```text
C:\Program Files\WindowsApps\Microsoft.PowerShell_7.7.0.0_x64__8wekyb3d8bbwe\pwsh.exe
```

也可可靠发现 `pwsh` 并校验版本 >=7。标准 `C:\Program Files\PowerShell\7\pwsh.exe` 不存在：工具执行器曾解析到Store版，但 ShellExecute 不会。首次 RunAs因此找不到文件，未弹UAC/未启动；[失败证据](../reports/admin-uac-launch.json)保留。

## 已完成与当前实际状态

1. 玩家端已编译，20+10项组件检查通过；[交付记录](../reports/toolchain-launcher.md)。不等于联机游戏完成。
2. 隔离基础ROLE/ZONE/GM回环端口 `55105/55106/55180` 在PS7真实起停通过，原save未变；[报告](../reports/host-infrastructure-ps7.json)。smoke模式禁用native DS。
3. 原安装 [说明](<E:/夸克/NZ2026/安装说明.txt>) 原文要求：“解压完成后右键管理员启动打开【GM登录器】，选择【使用原有单机存档】，启动游戏”。此前RunAsInvoker早退不满足该权限条件，不能据此判UE3不支持server。
4. 修正真实PS7并正常RunAs后，Ordinary隔离客户端确实初始化并产生真实ZONE大厅查询。该历史轮只验到**普通引擎/大厅协议**、未直接看画面，见[更正汇总](../reports/admin-ordinary-corrected-summary.json)；[180秒原报告](../reports/admin-ordinary-20261203-183847-538.json)保留其false标志，不改历史。后续F8/image轮才确认当前大厅画面，见下文。
5. Ordinary曾漏清受保护TGame36588：`ExecutablePath=null` 导致路径过滤漏清并误报残留0。后来[专门管理员核验清理](../reports/admin-ordinary-owned-game-cleanup.json)确认退出。新脚本持句柄/不可见路径不当0已在有效Native运行检验：退出确认、归属明确/无错误，独立游戏/入口/TCP/UDP0，原save未变；见[最终汇总](../reports/native-server-valid-summary.json)。
6. 专用账号为 `COOP26_baseline`，按当前隔离库解析；preflight历史UIN100003，Ordinary实际UIN100001，不硬编码。隔离Data与原个人存档分开。
7. 配置解码曾生成任务自身的Python缓存，前agent已清除，原decoder源码未改；后续读取器已禁用bytecode。保留[缓存更正](../reports/decoder-cache-correction.json)，不把原源码/存档未改扩大为原目录历史绝对零写入。

## 当前原生实验与命令

首测 `AD34-Capital_340_Main`（配置名“庆典狂澜”）：ModeId **260**、MapId **457**、普通SubModeId **4097**；英雄4099。已由[原配置必要行及哈希](../core/reports/ad34-mode-config.json)确认，不再是猜测；实战支持仍未验证。

首轮管理员NativeWorld运行（`185125-179`）被控制器错误中断：[报告](../reports/admin-nativeworld-20261203-185125-179.json)中samples为空/ownership_unresolved=true，原因是Get-Content空stdout返回null，Regex.Match抛错，finally提前停入口。该退出可能由控制器诱发，**不能判断server能力**。独立复查游戏/入口/TCP/UDP均0、原save未变。

host已抽出 [entry-ownership.ps1](../host/entry-ownership.ps1)，九项[组件检查](../reports/live-read-verification.json)通过并经sync复审。**有效重跑已经完成**：[最终汇总](../reports/native-server-valid-summary.json)、[151样本原始报告](../reports/admin-nativeworld-20261203-185643-803.json)。真实引擎做ZONE大厅查询/Pandora UI，目标UDP55108阳性0，AD34地图完成/listen未观测；控制器含清理约186秒。结论是“目标原生世界未证实”，不是引擎没运行，不泛化server能力。句柄清理通过，独立进程/端口均0，原save未变。

随后root调度过受控直接listen URL替代实验（同地图/模式，其余不变），也已完成：[listen汇总](../reports/native-listen-valid-summary.json)、[149样本报告](../reports/admin-listenworld-20261203-190513-333.json)。149样本目标UDP阳性0，仍为大厅协议，目标AD34世界未证实；清理确认退出/无残留、原save未变。不是原缺helper内部实现的复刻。

两轮已清理。会诊停止猜argv；[配置证据](../reports/console-config-evidence.json)确认F8/UTConsole/TGEngine/LocalMap UTFrontEnd。后续**F8最小实验已完成**：[运行简报](../reports/console-f8-runtime-summary.json)、[180秒原报告](../reports/admin-ordinary-20261203-192026-629.json)。精确自有窗口397936/TGame40608已截图确认真实大厅/专用账号，19:21:41一次F8后及延迟刷新仍大厅，无Console；未执行open。144样本UDP55108阳性0；持句柄确认退出、归属明确/清理错误0，独立游戏/entry/TCP/UDP空、原save未变。原始截图仅sandbox，不入Git。F8无响应不等于无Exec，不将LocalMap线索写成启动URL被覆盖结论。

补充限制：后续定点“自建房间/单机训练”点击也未改变画面，computer-use向受保护管理员游戏的输入投递尚未证实。因此这只是未观察到Console，不能宣称F8不可用；下一轮先确认输入实际生效，不盲重复点击。

**只读image真实尝试已完成，结果是访问拒绝**。工具[7项验证](../core/reports/image-sampler-verification.json)对象仅一次性复制Python child/模拟handoff；[runtime独立review](../reports/image-sampler-independent-review.json)通过后，host一次采样集成已由core复审并运行。最新[300秒运行简报](../reports/image-ui-runtime-summary.json)、[原报告](../reports/admin-ordinary-20261203-192707-499.json)：真实游戏PID33936/父40712/创建时间/路径与mapping已核验，OpenProcess(0x410)后首个PEB8B的ReadProcessMemory报Win32=5、read=0、sections为空，没有dump/改保护/绕过。236样本目标UDP0；约307秒控制器完成，同轮游戏/entry/controller/sampler与TCP/UDP独立无残留，归属明确/清理错误0、原save未变。

该历史轮真实大厅可见，但“自建房间/单机训练”定点点击工具返回无错、画面未转换；输入投递未证实，不能判PVE按钮或F8不可用。[CUA静态复核](../reports/cua-input-review.json)未见明显坐标/遮挡错误，但缺foreground/DPI/送达确认，未证明UIPI根因。所读computer-use指导明确要求同回合不混用直接PowerShell UI Automation，仅用支持的Computer Use JS API；不写自造Win32/UIA替代来绕过限制。当前人工基线见页首；不重复被拒绝的采样、不盲按/猜argv。

**不能自行重复启动或弹UAC**；先向host取得实时状态。下面命令是已完成的可复现实验，不是要求下一agent立即重跑。

当前实验脚本是 [host/admin-baseline.ps1](../host/admin-baseline.ps1)，在已经取得的管理员PS7上下文中的命令为：

```powershell
& 'D:\work\nz2026-multiplayer\host\admin-baseline.ps1' -Mode NativeWorld -Seconds 180
```

查看不运行的计划可加 `-DryRun`；现有[Native计划](../reports/admin-native-dryrun.json)已落盘。**这只是直接原生世界探测，不是两个玩家加入的真实房间。** 脚本没有自动请求提权；正常RunAs由root协调。不要将另起第二次进程作为进度检查。

## 下一验收顺序与常见误判

1. v3运行失败与清理已完整：下一先收authenticated ZONE numeric诊断方案的真实不落库控制流、可观测初始化标记/精简字段与独立review，不能把Warn不可见当函数未执行或继续扩大guard。原包同图可玩、v2/v3失败的对照均保留；候选/测试计划稳定后由root/runtime调度，非smoke Count1/DSKey绑定仍后续，不跳到双端完成。
2. 真实房间链路：两个不同身份create/join/ready/start，双方收到同一DS endpoint，再完成真实UE3连接。[核心接口与限制](../core/README.md)、[房间TDR静态表](../core/reports/room-tdr.json)可用；`memory_bytes`不是wire偏移，认证/加密封包不能假定已恢复。
3. 两端共同观察玩家、敌人、伤害/生命、死亡/复活、波次/目标、结算，随后跨LAN/Radmin再测。验收逐项在[矩阵](validation.md)记录，最后再扩PVE/PVP与人数。

原缺失helper的CLI已兼容，但原脚本未知的进程内Exec/初始化/解码配套仍缺。现实现是标准UE3命令/现有入口桥接，不能声称完整恢复。Go分配器约55秒超时，首次shader加载可能超时，不能靠降低判据通过。

**截至此页更新，没有native DS成功、双客户端同局或AI/伤害/进度同步成功证据。** TCP可达、进程存活、UDP占口、单机地图和伪ready都不能当多人就绪。历史Launch.log可能加密，未见明文表示可观测性不足，不单独证明引擎不存在；也不能因此只靠占口宣告就绪。

全部任务与负责人见 [taskboard.md](taskboard.md)。新证据先保留原始报告，再更新本页与AGENTS，避免未来会话沿用已撤销结论。

## Git与治理接力

用户已授权推送上述远端，project_docs_v2独占index/commit/push，作者`Codex <codex@openai.com>`仅仓库本地配置。最新已push main并SSH复核为[1b0bec8](https://github.com/diaoleilaomohai/nz2026-multiplayer/commit/1b0bec8ecde935619f39d075477828dc8a7269c5)：12文件/134399B，原包同图正常房间基线/精确清理与后续host-only候选边界。前序80bfb5a保留v1错误/v2修正，5fe5a24保留v2失败完整端口/协议/清理；原始包/候选/DB/沙箱均未入库。后续按完整实质节点固定稳定清单，以git log及远端复核为准，不把暂存当已上传。

仅提交源码、项目文档和必要精简证据；不纳入sandbox/资产/存档/依赖/复制或构建EXE/个人全局指令。文档有稳定快照窗口，暂存前与project_docs协同。用户全局开发偏好已在本机用户.codex/AGENTS维护，不入仓库；工程规范见[development.md](development.md)。后续新事项先由模型评估Git价值，成熟工程实践/必要测试review/可靠回滚推进；默认用户不会编码，agents负责执行，遇阻先开相关agent技术讨论，不把困难甩给用户。
