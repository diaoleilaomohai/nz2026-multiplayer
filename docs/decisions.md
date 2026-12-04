# 决策记录

更新：2026-12-04（Asia/Shanghai）。

| ID | 决策 | 原因与影响 |
| --- | --- | --- |
| D01 | 主代理仅指挥，开发/验证交给 subagent | 用户明确要求；文档也由独立 agent 维护 |
| D02 | 项目代号 COOP26，保留现有工作目录 | 在 `D:\work` 内形成可持续项目，避免移动开发中的产物 |
| D03 | PVE 首先，PVP 与其他模式随后 | 用户最新优先级覆盖最初的 PVP 优先选择；目标仍是多模式多人参与 |
| D04 | LAN/虚拟 LAN 首先，公网后续 | 用户希望借助 Radmin 串联；当前不引入公网发现、穿透或服务 |
| D05 | 优先恢复现有原生房间/DS，而非另建脱离游戏的网络演示 | 二进制已有房间与 DS 分配代码；原生协议更可能覆盖 PVE 状态与结算 |
| D06 | 不以 `local-match-smoke` 作为原生联机路线 | 服务端帮助明确该选项禁用 native DS；本地地图跳转不能证明多人复制 |
| D07 | 使用隔离服务端和客户端写目录 | 保留原个人存档与游戏；CookedPC 等大资源联接仅供只读使用，不是完整隔离副本 |
| D08 | 不随意重打包 UTGame | 既有修复记录说明双导出表与等长补丁约束；原包结构改变可导致崩溃 |
| D09 | helper 就绪必须关联本次引擎与真实网络监听 | 避免旧日志、伪占口或仅 LoadMap 开始造成误判；即便就绪也仍需双端验收 |
| D10 | 所有后续 shell/脚本使用经核实的 PowerShell 7 | 用户明确禁止 PS5；使用本机真实 Store pwsh 或可靠发现并校验 >=7。标准 Program Files/PowerShell/7 路径不存在，不能假定；不调用旧版 |
| D11 | VMware 当前只盘点，不操作已有 VM | 已发现用户正在运行的 VM；盘点不构成双端测试，也不允许随意改变其状态 |
| D12 | 先按原说明建立管理员普通启动基线，再判断 native server | 原安装说明明确管理员启动 GM；此前 RunAsInvoker 普通权限对照不满足该条件。先完成可审阅隔离脚本，由主代理协调实际 Windows 确认 |
| D13 | server与listen受控替代均未观察目标世界后，停止盲猜启动参数 | 两轮真实引擎可运行/进入大厅协议，但151/149样本目标UDP均0、无AD34/listen证据。下一步由sync/host会诊正常进图与runtime Exec路径，先确定可区分假设/最小实验，不将结果泛化为UE3不支持 |
| D14 | 用户将后续Git与全局记忆协调交给文档agent | project_docs独占index/commit/push，sync专注PVE核心；阶段性稳定快照提交，排除游戏/沙箱/个人全局指令，避免并行改index和无必要commit |
| D15 | 下一最小区分实验为自有隔离引擎只读可执行image采样 | 两轮argv路线均到大厅但未见目标世界，原始helper可能涉及的内部命令机制仍未知。sync实现只读工具、host独立review并普通管理员180秒采样一次，目标找Exec/LoadMap/内部cmdline/NetMode入口；限定QUERY+VM_READ、完整归属/句柄，失败留Win32证据，不读heap/凭据/存档、不注入写入/禁保护。原始image仅sandbox私有，不入库；定位线索不等于联机通过 |
| D16 | 配置线索出现后，优先更小的真实F8控制台验证 | 只读配置确认ConsoleKey=F8/UTConsole/TGEngine/LocalMap UTFrontEnd，但不能推定运行可用或启动URL被覆盖。先确认自有隔离窗口身份/焦点并截图，真实控制台可用才一次open AD34?listen；不盲发按键、F8无响应不等于无Exec。可同轮image采样，不为工具延迟最小实验 |
| D17 | F8阴性闭环后，下一轮结合一次只读image采样与合法PVE UI观察 | 自有隔离大厅已截图确认，一次F8后仍大厅、未见控制台，未执行open；144样本目标UDP0且清理通过。采样工具7项非游戏fixture及runtime独立审阅通过；host一次采样集成（30秒上限）待core复审后，准备300秒Ordinary观察。工具组件不替代真实游戏采样/地图/双端验收，不绕过保护或盲注入Exec |
| D18 | 真实采样首读拒绝后不重复读/绕保护；先确认受支持的输入投递 | 300秒轮身份核验通过，首PEB8B读取Win32=5、read0，无dump；236样本UDP0且清理通过。CUA两次PVE页签点击无可见变化，工具无错不等于输入送达，静态复核未证UIPI。遵守computer-use支持的JS接口及不混用直接PowerShell UI Automation指导，先会诊最小输入/正常进图区分实验，不把阴性当功能不存在 |
| D19 | 一次600秒人工辅助正常PVE基线与只读双表研究并行 | 用户已表示可协助必要UI；agents继续承担启动/窗口身份/日志/清理，不把命令或修代码交给用户。本轮不改客户端、不启image，先确认房间→开局→地图实际路径。当前GM完整25路由无room/start，/api/push只既有publish/state刷新，不伪造“直接开局HTTP”捷径。core独立验证双导出表的当前body并准备可逆listen方案；人工单人进图不能升格双端PVE |
| D20 | 强制练习不算正常房间基线，测试账号门槛由agents在隔离DB处理 | root转述用户自建房间尝试被新账号带入练习，地图未精确命名；没有正常房间/NotifyStartMatch成功证据。runtime先核实tutorial字段/GM/schema定义，备份后仅修改workspace测试DB并记录前后/恢复；不碰原个人存档、不让用户刷练习。core双体Notify等长listen与InitGame NetMode authority guard仍候选，先独立review/组件验证/可逆隔离试验 |
| D21 | 等大小listen候选只在实体overlay中对照，Git只存源码/精简证据 | 115973244B同大小/306B四体、31B URL使用NOP空间/NZ选项保留，包表/offset/size不变；v1原“<=2”语义已由D22撤销，当前正确guard为NZLocalRoom opt-in且NetMode<3、不写NetMode。独立review/overlay隔离先行，正常房间开局再验监听；禁止写穿原CookedPC，静态候选不称联网，成熟账号门槛待实测 |
| D22 | v1整数比较误标立即阻断，精确停服后更正v2，保留旧错 | core从真实IsFinishTrain循环证实native150/0x96为<，旧<=2/evaluator错误，实际<2排除Listen2。v1刚起43716后静态阻断，精确held stop/226.352s清理通过/独立无残留，未有效开局功能结论。v2改<3/6项含真实循环交叉通过，20:15停服物理overlay替换/原包未改，旧包/报告保留审计；v2独立review/新功能实验另验，不热改 |
| D23 | 真实房间Start后遇地图漏索引，分离只读catalog根与候选客户端根 | v2 room1 mode260/map540/sub4097/Start0xa113已证，练习门槛本轮越过但level100因果未隔离。WalkDir不follow overlay Maps根Junction使catalog报missing，原AD43/AD34存在，先停机；下一仅server catalog读原Client资产、smoke=true禁native allocator，entry仍workspace候选、DB/log仍workspace，不以改原游戏来解决索引问题。SourceCatalog修订与运行验证另记，不拖延已稳定Git节点 |
| D24 | 临时ownedUDP7777及释放/回大厅的完整时间线保留，不凭占口通过 | SourceCatalog真room/start/local参数后约40%加载，20:31:52/20:33:02见7777、20:34:38释放、20:35:56回大厅，非持续到清理；地图从未完成/NetMode未核。Port未SetPort→默认7777仅静态解释，cmd423d/a213映射中不猜确定超时；下一只读查listen加载/玩家Init guard，限时精确清理，不强改进度 |
| D25 | 明确客户端开局失败后，先同图原包对照/最小日志诊断，避免泛改guard | 423d已映射ClientMatchStat，a213为ReqStartMatchFail且独立42B解析指向smoke65008/ReqCmda11a/FailReason0，精确机制未证。下一只撤候选overlay UTGame、保留账号/sourcecatalog做Map540原包真实房间；core仅Log→Warn诊断人物OnlineDS/PC/GRI，不UI bypass。NetMode2未本地Init而DSPing/缺OnlineDS是强静态线索，不能先写根因或修复完成 |
| D26 | 原包同图对照成功后，合并最小host-only初始化适配与诊断 | 相同Map540/mode260/sub4097/账号/sourcecatalog/房间链，原包能进入普通PVE场景/人物HUD/任务计时推进，v2 listen加载失败，回归收窄到候选路径；精确初始化机制仍未证。core/runtime会诊合并最小host-only init与诊断，关注OnlineDS/PC/GRI，不泛guard/不UI bypass，先组件/独立review后真实实验，避免纯诊断后再功能两轮用户成本 |
| D27 | 先核动态UI StartMatch再部署；阻断解除后授权同图受控v3测试 | v3三body同长/2048全byte×local/原native语义/VM+jump/独立byteexact通过；实际TGGfxUISceneClient.StartMatch完整VM1965无travel/NetMode访问，解除原唯一阻断。只扩mode2 localPC现有init，保DS1/remote3，无强写/泛guard/UIbypass。用户可配合，runtime获停机实体overlay部署+Ordinary600/SourceCatalog/100级/Map540；实际HUD/人物日志/监听仍待本轮，不当组件通过等于修复，不纳依赖/展开包 |
| D28 | v3同样失败且Warn不可见后，先补实际初始化观测，不继续扩大guard | v3约40%加载→423d/a213同v2失败body→临时7777释放→回房，367.601s精确清理/原save原包不变。10Warn/native abslog未观测不等函数未执行；窄host init未解决，具体阶段仍不可见。下一先只读核查authenticated ZONE numeric诊断的no-store路径与精简标记，独立review后再候选，不泛guard/不盲重试 |
| D29 | 数值探针修正必须完整执行结构闭环，先定稿审阅再部署 | 旧ac9f context少1复制前阻断；9887更正后真实收-229260/-2302/-2390却因可达rootNone风险受控停，无加载成败，入口Local0又在Super前不能推guard0。f3fd探针把report后立即Return/padding不可达、-239移Super后guard紧前；4096/CFG/全root-child四坐标/精确mask与独立专家review闭环后22:01停机部署，无新增功能guard。旧错/覆盖缺漏/实测信号均保留，未新运行，待明确单轮诊断 |
| D30 | 人物阶段晚到已实测，下一收窄UI开局状态路径而非继续归咎未初始化 | 有效probe-v3收正控/NM2/guard前local0，约180/181秒后普通人物timer与Real回调到达，随后仍423d/a213；释放7777后约65%loading，无HUD/未观察回房，383.327s精确清理通过。不能再说人物阶段没执行或localfalse唯一根因；聚焦PBP UIStartMatch→SetPlayerInMatch/ConnectDSFailed真实分支，最小hostUI适配仅准备，不强制加载/不泛PC或guard，先完整结果Git |
| D31 | 仅当前单owner私有UI分支对照，wrapper持续核实验边界，不能升产品remote guard | 原探针guardLocal0使当前UI StartMatch/SetInMatch块不走，人物晚回调仍失败；候选只两PBPguard NM2/3共36B，保loader/diag。1024/AST-CFG-context/独立byteexact通过，wrapper只读私DB1账号/每秒核owner/member/smoke/无第二game，22:22:32获授权正常RunAs600。UIRoot共享/重复StartMatch幂等未证，产品须严格host identity；真实可玩HUD/任务/持续监听才验，不靠无a213/InMatch |
| D32 | UI实验只改变失败呈现后，先有限loopback端点只收观察，不猜协议/改timeout | hostUI无a213却仍180s晚Char/183sStats、7777释放/回房，无HUD/计时，395.188s清理通过。GetDSDirectPing实际用原SAP/nativeEcho字符串/180配置不足以定位transport/native因果；下一仅65008 localhost noresponse observer方案，来源归属held游戏/有限时间/lenhash分类，不发包/伪握手/系统抓流量/留payloadkey，先独立review，无新GUI或功能候选调度 |
| D33 | 65008实测阴性后，下一仅隔离连接超时单变量时间诊断 | observer提前start66.269s identity/bound就绪并覆盖358.813s，归属/unknown UDP均0、TCP采样[]，180s人物/183s统计和失败结算仍在；只排除本端点窗口UDP到达，不泛全网或native根因。root选择sandbox InitialConnectTimeout180→15，保包/endpoint/其他值；配置层/单行diff独立review和23:05 apply-restore-apply已通过，23:08 controller31580已启动/实际结果待证。主要对照22:22同observeroff hostUI180秒基线，提前165秒仅支持timer依赖；非修复、不界面bypass，结束恢复180 |
| D34 | timeout15未移180秒事件后，恢复180并转同PC只读对象状态，不再猜其他timeout | 实测人物仍180秒/统计182秒、7777释放及失败结算，无HUD；356.556秒完整清理，23:14:29 exact回原config180/源hash不变。有效值未知使阴性不排除全部native timer，但不足继续轮改。root调core设计PBP guard或PostLogin与晚RealComplete两时点最小bitmask/同PC身份，复用no-store模板/严格null-context-length，不新增guard/强写/造玩家；runtime限具体TG watchdog/MaxLoadingTime线索，当前仅方案/未candidate/未新GUI |
| D35 | 晚LocalPlayer存在而Pawn位0后，先只读追Pawn/RestartPlayer/first-player现有生命周期 | object-state实测早ID0=24不能关联晚UIN100001/ID257=27，晚Player/LocalPlayer/PRI/GRI存在、Pawn位0，180s人物/183s统计后仍回大厅无HUD。first位0也可cast失败，Initial0在原true前预期，不据位值定根因。352.36s完整清理，原Base180/hash不变；下一core/runtime有界查现有调用/PVE spawn/NetMode guards，不CreatePlayer/SpawnPlayActor造新PC或强写Pawn/GRI，未新候选/未GUI |
| D36 | 窄arm fallback未改变失败后，先前置数据/缓存可达性区分，不逐guard盲加 | 实测跨日仍180s人物/183s统计、lateID257mask27无Pawn位、无HUD，428.325s精确清理/原Base180/hash不变。实际fallback/DynamicLoad未标记，不能判加载本身失败；先ProcessCharacterCreation replication/cache/PRI数据到达与最小reach信号，形成有证据修复方案，再完整审阅。保watchdog/本地身份/资源真实加载，不多个guard齐放或让用户无区分空轮，当前只读会诊/未新候选GUI |
| D37 | 前置gate诊断先解决native参数类型边界，独立通过后才部署 | 旧c45e72validcase未测None/wrongPRI，native接受未知，复制前阻断不抹失败。v2入口TGPRI非None/否则voidReturn无queryreport，216core+72独立/全结构通过，08:30:51停机部署a461。两位schema与七bit分开，Owner/GRI缺错与asyncfalse/同PID限制保留，原资源序/门槛/watchdog不动；实际信号/PVE待单轮，不逐guard盲放 |
| D38 | readiness同PID晚两真仍失败后，撤一直未就绪推论，不继续纯probe空轮 | 有效ZONE55206实验13s PID257 gate1→180s同257 gate3/183s统计，失败结算无HUD，473.865s全清/原hash不变。cache最终真但首次转真与watchdog/PCC/ARMhit先后未知，不能绕cache或认late3整加载完成；下一专家会诊一条原Standalone合法资源路径同PRI本地listen适配或最小reach证据，必须有信息量和真实修复可能，不逐guard盲扩/让用户无限点击，未新候选GUI |
| D39 | material权限未变结果后，先实际类选择/继承/override/activebody，不叠新guard | 722e实测同PID257早1→晚3、180/183秒后回Map540普通房，无HUD，474.116s全清/原hash。实际PCC/selector/LocalPRI/Avatar/nativehit未知，不能把结构通过当执行或判native失败；先mode540 GameInfo/GRI/PVEGame/TGAD43压缩包exports限域核查、必要最小关联信号，当前假设非根因，不新GUI/无限无区分空轮 |
| D40 | 早晚selector/local同真后，不实施authUID替代，下一同位置queue/timer二分 | 22dbe实际postBegin与晚phase PID257均3，仍180-181s人物/184s统计/失败结算noHUD，388.046s全清/原hash。只排采样许可false，不证Begin尾/PCCbody或native完成。下一仅Show单body两位bit0原IsProcessingAvatarData(queue非空)、bit1PCCtimeractive，原位置/typeguard/全部功能保，不加第三位/清timer/强Restart。StarttimerActive对NM2可早退只是有依据未命中假设，当前候选准备/未GUI |
| D41 | 冻结Listen功能补丁，转正常专服入口评估 | T40确认早采样队列非空且PCC定时器已注册。控制器从启动计时自然到期，开局后约75秒结束，晚期与根因未分辨。此前须有可信加载断点且能预言用户可见改进，才重新评估Listen；本轮不再请用户重复。第一关仍为房主可操作、任务推进、跨180秒，第二关为不同玩家同局共同看到战斗。 [运行摘要](../reports/character-scheduler-runtime-summary.json) |
| D42 | 明确外部分发材料的依赖范围 | 正常专服入口仍缺v105匹配组件与说明。双人大厅验收可基于现有smoke主机和两台隔离客户端准备，房主差分可基于现有日志推进。两线均未完成实测验收，Listen功能补丁继续冻结至可信加载断点 |
| D43 | 先验原包阳性再用同一诊断比较Listen | 区分Notify未到、条件早退和Restart后Pawn缺失。上报或插桩无法可靠区分时停止重复人工开房，回到离线设计。房主验收优先于双人大厅 |

## 当前待验证假设

| 假设 | 支持线索 | 推翻或确认方式 |
| --- | --- | --- |
| 标准 UE3 `server` 命令可启动原生 DS | DS 二进制构造 `server`/`listen` URL | 裸启动已早退，当前证据不支持直接可用；检查入口交接后对照 |
| 现有 client-entry 能保留 native 启动所需交接 | 实际运行确认 argv/4077B 共享映射/resume，但 server 与 normal 均早退 | 先建立普通运行基线，再核对地图完成、UDP 监听与日志；交接本身不是成功判据 |
| 原生复制可覆盖 PVE 共同战斗 | UE3 与原生房间/DS 代码存在 | 必须两个真实客户端验收 AI、伤害、死亡/复活和进度；当前未知 |
| URL 的 `MaxPlayers=8` 对应可用八人容量 | 原生 URL 模板 | 双端成功后增加玩家压力测试；当前仅配置线索 |
