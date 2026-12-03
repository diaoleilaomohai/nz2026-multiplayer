# 证据与模式支持矩阵

更新：2026-12-03（Asia/Shanghai）。**没有经双客户端验证的联机模式。**

## 证据级别

| 级别 | 含义 | 不足以证明的内容 |
| --- | --- | --- |
| 静态 | 文件、参数、TDR 或反汇编中可证实的代码/配置 | 功能在当前环境可运行 |
| 组件 | 自编工具、端口/参数/生命周期等可复现验证 | 真实游戏同局、共同战斗 |
| 引擎 | 真实本次引擎地图加载及网络监听 | 第二玩家可以加入、玩法状态一致 |
| 双端实战 | 不同身份客户端同一实例，共同战斗逐项观察 | 未测模式、人数和长时间稳定性 |

## 已有证据

| 编号 | 结论与边界 | 证据 | 级别/结果 |
| --- | --- | --- | --- |
| E01 | GM 服务含 native helper 的 22 项调用模板与固定相对路径 | [ds-recovered.json](../core/ds-recovered.json)、[恢复脚本](../core/recover_ds.py)；完整启动反汇编仅存本机`core/ds-start-main.asm.txt`，不入库 | 静态，已恢复 |
| E02 | 原服务等待 ready 约 55 秒，核对 map 与 UDP 空闲状态 | [核心汇总](../core/reports/core-status.md)、[恢复脚本](../core/recover_ds.py)；完整ready反汇编仅存本机`core/ds-ready.asm.txt`，不入库 | 静态，已恢复 |
| E03 | 玩家启动器可以构建，参数/编码/身份/路径/临时 TCP 检查通过 | [交付报告](../reports/toolchain-launcher.md)、[CLI 结果](../reports/launcher-cli-verification.json) | 组件，20+10 项通过；未运行入口或游戏 |
| E04 | 隔离基础 ROLE/ZONE/GM 实际监听并按本实例身份清理 | game_recon 运行汇报；[host 工具](../host/host.ps1)与 `sandbox/host-pve-01/` 状态 | 组件，通过；使用 smoke=true，不含 native DS |
| E05 | 裸 native server 在启动阶段要求提升 | [原始报告](../reports/native-ad34-probe-requireadmin.json) | 引擎尝试，失败 WinError 740 |
| E06 | 子进程级 RunAsInvoker 后能创建 TGame，但约 3.77 秒退出 0，无 UDP/log/ready | [原始报告](../reports/native-ad34-probe.json) | 引擎尝试，失败；退出码 0 不能当作 DS 成功 |
| E07 | 原生 helper 初版具备参数兼容、PID 端口归属、父进程与停止文件判据 | [helper](../core/probe_engine_command.py)，sync_recon 组件验证汇报 | 组件；真实 native 启动尚未通过 |
| E08 | client-entry 会转交额外 argv，并挂起创建/建立共享映射/恢复 TGame | [核心汇总](../core/reports/core-status.md)；完整入口反汇编仅存本机`core/client-entry.asm.txt`，不入库 | 静态；后续运行对照见E10 |
| E09 | AD34 地图包存在，TDR 常量给出 MapId 457；`_A` 变体 546 | [TDR 解析结果](../core/reports/ad34-tdr.json) | 静态；历史 E05/E06 仍保留当时 MapId 未恢复的原始内容 |
| E10 | 真实入口完成 argv、TGame 子 PID、4077B 共享映射及 resume；仍约 4 秒退出 0，无地图/网络证据 | [入口运行报告](../reports/native-ad34-entry-probe.json) | 交接运行确认，原生实例失败 |
| E11 | 补齐 TCLS/components/tiny_cache/其余 Engine/Pandora/PufferEifs 后，server 与普通窗口启动都约 4 秒退出；均无引擎日志/UDP | [server 对照](../reports/native-ad34-entry-server-dependencies.json)、[normal 对照](../reports/native-ad34-entry-normal-dependencies.json) | 隔离运行基线未通过；不能单凭该结果认定 native server 不支持 |
| E12 | 用户指定原安装说明明确要求管理员启动 GM、选择“使用原有单机存档”再启动游戏 | [完整来源与历史条件](known-startup.md)；`E:\夸克\NZ2026\安装说明.txt` 单行全文已只读核实 | 文档事实；后续管理员隔离普通引擎/大厅协议证据见E20，未使用原个人存档 |
| E13 | PS7 7.7.0 下基础服务回环监听、PID 归属、精确停止全部通过，原 save 未变，结束无监听残留 | [PS7 基础主机报告](../reports/host-infrastructure-ps7.json)，2026-12-03 18:30 +08:00 | 组件，通过；native DS 明确禁用 |
| E14 | 管理员隔离脚本准备完成，DryRun 与非管理员拒绝通过，四项独立审阅已复核闭环 | [脚本](../host/admin-baseline.ps1)、[Ordinary DryRun](../reports/admin-ordinary-dryrun.json)、[Native DryRun](../reports/admin-native-dryrun.json)，复核结果由 sync_recon/root 汇报 | 计划/边界检查；后续实际运行与更正见E20/E21/E25，DryRun本身不验收引擎 |
| E15 | 专用隔离账号注册成功，UIN100003/4077B handoff；预存 host、错误 ExpectedPid、非管理员调用均拒绝，原 host 未受影响、结束无残留 | [admin preflight](../reports/admin-preflight-verification.json) | 组件，通过；本报告 `game_started=false`、`uac_triggered=false`，不代表随后管理员基准的状态 |
| E16 | helper 可选现有入口桥接，验证真实子 PID/路径并持有进程句柄；Windows 参数/UDP归属/父进程/清理/日志判据支持检查通过 | [核心状态报告](../core/reports/core-status.md)、[支持检查源码](../core/test_helper_support.py) | 组件，不是游戏网络成功；未知原始进程内 Exec/解码模块仍缺 |
| E17 | 首次正常 RunAs 立即失败：标准 `Program Files/PowerShell/7/pwsh.exe` 路径不存在，无 UAC、PID、游戏；实际本机使用 Store PS7 | [首次 RunAs 报告](../reports/admin-uac-launch.json)，18:37 +08:00；真实路径由 game_recon 只读确认 | 历史启动入口失败，不是管理员引擎测试；修正后的运行见E18/E20 |
| E18 | 真实 Store PS7 正常 RunAs `Started=true`；当时已见shader/引擎初始化及存活 | [修正启动报告](../reports/admin-uac-launch-corrected.json)，18:38 +08:00；初始化现象由 root 汇报 | 启动记录；认证/大厅及清理最终证据见E20/E21，不单以Started或存活标基准通过 |
| E19 | 恢复 create/join/ready/start、GameServerInfo 与成员结构 | [room-tdr.json](../core/reports/room-tdr.json)、[接口说明](../core/README.md)；完整帧反汇编仅存本机`core/frame-startmatch.asm.txt`，不入库 | 静态；`memory_bytes`是元数据存储量，不能直接当wire偏移；认证/加密封包和实战尚未验收 |
| E20 | 管理员普通引擎已运行；18:39:46–49出现专用账号UIN100001的真实ZONE查询/天赋8100；原save未变、资源联接修改0个。原报告清理为空已被独立复查推翻并另行更正 | [180秒原报告](../reports/admin-ordinary-20261203-183847-538.json)、[更正汇总](../reports/admin-ordinary-corrected-summary.json)；原始日志仅保留本机`sandbox/host-pve-01/Logs/admin-ordinary-20261203-183847-538`，不入库 | 普通引擎/大厅协议恢复，画面未直接验收；原TGame残留由E21清理，不改旧报告；不是native/多人结果 |
| E21 | 后续正常管理员短清理核验PID/父PID/创建时间/映射、持句柄后仅终止本次36588，success/exited=true | [专门清理报告](../reports/admin-ordinary-owned-game-cleanup.json)；host独立复查TGame0/client-entry0/三个TCP监听0 | 清理闭环；不改E20原报告误报事实。后续持句柄修复实际运行验收见E25 |
| E22 | 当前只读配置确认AD34普通为Mode260/Map457/Sub4097，英雄Sub4099 | [必要配置与原/解码器哈希](../core/reports/ad34-mode-config.json)、[可复现脚本](../core/recover_mode_config.py) | 静态配置；不是地图运行或多人验收 |
| E23 | 首轮管理员NativeWorld被控制器异常中断：空stdout读取null触发Regex.Match，samples为空，归属未解析；finally提前终止入口可能影响游戏退出 | [首轮报告](../reports/admin-nativeworld-20261203-185125-179.json)；root/host独立复查游戏/入口/TCP/UDP均0、原save未变 | **无效引擎实验，需重测**，不能判定server支持/不支持。修复/复审后再跑一次有效实验 |
| E24 | 读取/交接解析修复覆盖missing、empty/null、locked、partial以及完整/不匹配mapping/错误路径九项 | [live-read-verification.json](../reports/live-read-verification.json)、[entry-ownership.ps1](../host/entry-ownership.ps1) | PS7组件通过，`game_started=false`；不替代有效Native重跑 |
| E25 | 有效管理员Native server探测完成，151有效样本、目标UDP55108阳性0；引擎进入大厅协议，AD34地图完成/listen未观测。持句柄清理确认游戏退出，归属明确/无错误，独立游戏/入口/TCP/UDP0，原save未变 | [最终汇总](../reports/native-server-valid-summary.json)、[原始采样报告](../reports/admin-nativeworld-20261203-185643-803.json) | 有效引擎探测；目标原生世界未证实。生命周期修复本轮通过；不能泛化为引擎没运行或UE3不支持，双端仍未验证 |
| E26 | 受控直接listen启动URL替代探测完成，149样本、目标UDP阳性0；引擎/大厅协议初始化，无AD34地图完成/listen证据。句柄清理确认退出，归属明确/无错误，独立游戏/入口/TCP/UDP0、原save未变 | [listen汇总](../reports/native-listen-valid-summary.json)、[采样报告](../reports/admin-listenworld-20261203-190513-333.json)、[DryRun](../reports/admin-listen-dryrun.json) | 有效替代路线探测，目标世界未证实；原缺helper实现仍未知，不声称该路线复刻其内部机制 |
| E27 | 只读配置必要行确认ConsoleKey=F8、ConsoleClassName=UTGame.UTConsole、GameEngine=UTGame.TGEngine、LocalMap=UTFrontEnd.udk | [配置证据与哈希](../reports/console-config-evidence.json) | 静态；实际控制台/运行时open未验，不证明启动URL被覆盖或Exec可用 |
| E28 | 原配置decoder导入曾生成任务自身字节码缓存，前agent已清除；原decoder源码未改，后续读取禁用bytecode | [缓存更正](../reports/decoder-cache-correction.json)、[后续只读读取器](../host/read-console-config.py)；删除动作由前agent记录，本轮未重做 | 历史副作用更正；原save/源码未改不等于原目录历史绝对零写入 |
| E29 | 精确自有隔离窗口/账号已截图确认真实大厅；一次F8及延迟刷新未见Console，未执行open；144样本UDP55108阳性0、持句柄确认退出/归属明确/无清理错误，独立游戏/entry/TCP/UDP空、原save未变 | [F8运行简报](../reports/console-f8-runtime-summary.json)、[180秒原报告](../reports/admin-ordinary-20261203-192026-629.json)、[RunAs记录](../reports/admin-console-uac-launch.json)；截图仅sandbox，不入库 | 真实普通引擎/大厅画面验收；后续UI点击也无变化，输入投递未证实，不能判F8不可用/Exec不存在或native支持与否；原报告ordinary_baseline_verified=false保留 |
| E30 | 只读image工具7项fixture检查通过；runtime独立review无重大阻断；仅0x410读取PEB8B、有限PE头与EXEC节，验证归属/路径与私有输出边界 | [工具](../core/sample_owned_image.py)、[检查源码](../core/test_image_sampler.py)、[7项报告](../core/reports/image-sampler-verification.json)、[独立审阅](../reports/image-sampler-independent-review.json) | 组件；对象为一次性复制Python child，模拟handoff不是TCLS真实验收。后续真实拒绝见E31，不将fixture通过升为真实image成功；dump不入库 |
| E31 | host可选一次采样集成经core复审后运行；真实TGame身份核验成功，首PEB8B读取Win32=5/read0、sections空，无dump/绕保护。236样本UDP0、约307秒完成，持句柄确认退出/归属明确/无清理错误，独立game/entry/controller/sampler/TCP/UDP全空、原save未变 | [image/UI简报](../reports/image-ui-runtime-summary.json)、[300秒原报告](../reports/admin-ordinary-20261203-192707-499.json)、[RunAs记录](../reports/admin-image-ui-uac-launch.json)、[host集成](../host/admin-baseline.ps1) | 真实只读访问尝试被拒绝；并非引擎image已获取或Exec已定位。无目标世界/native/双端成功，保留Win32=5而不绕保护 |
| E32 | 精确自有窗口真实大厅可见，CUA两次“自建房间/单机训练”点击返回无错却无画面转换；静态复核无明显坐标/遮挡错误，但API缺foreground/DPI/送达诊断 | [运行UI记录](../reports/image-ui-runtime-summary.json)、[CUA静态复核](../reports/cua-input-review.json)；原始截图仅sandbox | 输入投递未证实，UIPI根因未证，不能判PVE按钮/F8不可用。遵守支持的Computer Use JS API，不混用直接PowerShell UIA；下一最小输入区分实验待会诊 |
| E33 | 当前Go服务完整4个panel/auth mount函数恢复25注册路由，无room/start；/api/push的uin经内置BuildPublishPlains到SendApp，非任意cmd/body接口 | [精简静态证据](../reports/gm-room-api-evidence.json)、[可复现脚本](../host/inspect-gm-room-api.py)；原始asm仅sandbox | 静态，未测HTTP端点/未恢复认证wire。不能用GM页面存在推定可直接创建/启动PVE房间 |
| E34 | 600秒人工基线见真实PVE过场/新手HUD/“穿过下水道区域”任务；用户自建房间被新账号强制练习。459样本目标UDP0、约607秒结束，持句柄清理/归属明确/独立游戏entry/TCP/所有owned UDP空、原save未变 | [人工练习简报](../reports/human-pve-practice-summary.json)、[原报告](../reports/admin-ordinary-20261203-194837-234.json)、[启动记录](../reports/admin-human-pve-uac-launch.json)；截图仅sandbox | 真实练习世界；用户称大都会，但精确Map/Mode/Sub/NetMode未核，正常房间start/Notify/travel未观测。运行中7个未分类owned UDP不当NetDriver，未发主动探测，不算正常房间/listen/双端 |
| E35 | v1双表候选同大小/306B四体、31B URL、结构与独立复现记录保留，但guard语义证据已被推翻：native150/0x96是真实整数<，旧evaluator误标<=，<2排除Listen2 | [双表必要证据](../core/reports/local-travel-bytecode.json)、[旧5项报告](../core/reports/listen-candidate-verification.json)、[旧独立review](../reports/listen-candidate-independent-review.json)、[当前解码器](../core/ue3_script.py)、[当前检查源码](../core/test_listen_candidate.py)；包/回滚仅sandbox | 历史静态/组件错误保留；旧guard通过结论撤销。v1刚启动后静态阻断提前停、无有效开局/功能结论；226.352s清理通过见E39。v2更正<3另记，不抹旧错 |
| E36 | 已停机的workspace专用测试账号player_level插入一行level100/exp9574910作成熟进度对照，affected_rows=1，备份与可逆删除受精确状态约束，原save哈希未变 | [精简对照记录](../reports/mature-level-comparison.json)、[工具](../host/set-test-account-level.py)；DB/备份/完整manifest只sandbox，不读凭据列/不改其他游戏状态 | 隔离DB对照已应用，经core review；runtime_gate_cleared_verified=false，不能称强制练习已解除。未发布原个人等级/存档内容 |
| E37 | overlay原经core review正常RunAs准备/激活195文件symlink、28目录junction；D盘UTGame实体与E盘原包fileID/卷不同，hash匹配/原包未改，旧源CookedPC.source-link保留 | [历史v1准备](../reports/listen-overlay-preparation.json)、[可逆脚本](../host/prepare-cooked-overlay.ps1)；v2停机替换见E39，包不入Git | 停机文件隔离/准备通过；v1后续刚起即中止的功能结论撤销。其他素材仍链接原资源只读，禁止写穿；Restore只移除精确junction不递归，未执行恢复不标成功 |
| E38 | 独立真实IsFinishTrain循环证实native150/0x96是整数<；撤销v1旧<=解释/guard通过。v2仅将双表guard常量2改3，NetMode0/1/2允许、Client3拒绝，NZLocalRoom opt-in保留；6项重测通过 | [正式更正](../core/reports/listen-guard-correction.json)、[v2验证](../core/reports/listen-candidate-v2-verification.json)；v1错误报告/包保留，v2包/回滚仅sandbox | 更正后静态/组件，不是引擎listen。v1精确清理/v2停机替换见E39，v2独立review/功能实验另验，不能写热修成功 |
| E39 | v1 controller43716/entry36984/TGame43324因静态阻断精确held stop，entry退出后原controller清理；226.352s结束/独立进程TCP/目标UDP0/原save未变。20:15停服将overlay物理UTGame替换v2 hash2af8…3d96，原包hash未变 | [精确stop](../reports/interrupted-candidate-owned-stop.json)、[原报告](../reports/admin-ordinary-20261203-201043-202.json)、[启动记录](../reports/admin-listen-candidate-uac-launch.json)、[停服替换更正](../reports/listen-overlay-v2-correction.json) | 生命周期/停机文件更正通过；v1没有有效房间/开局功能结论，v2监听/联网待新实验。只改物理overlay，无原包写入或热改 |
| E40 | v2独立复现已过；真实轮首次room1 mode260/map540/sub4097/Start0xa113，未进图被catalog WalkDir不follow Maps根Junction阻塞；原AD43/AD34存在。358.532s/320样本精确stop、cleanup错误0/归属明确/原save未变 | [运行精简汇总](../reports/listen-v2-catalog-confound.json)、[Go静态索引证据](../core/reports/catalog-junction-static.json)、[原报告](../reports/admin-ordinary-20261203-201642-654.json)、[精确stop](../reports/owned-stop-admin-ordinary-20261203-201642-654.json) | 真实房间/start链路到达，练习门槛越过但等级因果未独立隔离；catalog漏项不证明资产缺失或listen失败。只读源catalog/隔离候选根分离后仍须新实验，未证目标地图/NetMode/listen/双端 |
| E41 | SourceCatalog轮20:30:49 room1 mode260/map540/sub4097、20:30:52 realStart1 smoke、20:30:58客户端local参数；影溯加载约40%，本次TGame28240 owned7777于31:52/33:02出现、34:38释放、35:56回大厅。545样本target55108阳性0，地图完成/NetMode/AI伤害未观测 | [最终简报](../reports/listen-v2-room-runtime-summary.json)、[原报告](../reports/admin-ordinary-20261203-202647-884.json)；全截图/原日志仅sandbox，未发主动UDP探测；smoke广告65008非真实DS验收 | 真实room/start+临时归属UDP线索；未就绪/未双端。605.893s held退出/归属明确/cleanup0，独立game/entry/server/controller/TCP/7777/55108/65008空，原save/原包不变。cmd423d/a213/mark-halo未证返回原因，不猜确定超时 |
| E42 | TDR将423d映射ClientMatchStat、a213映射ReqStartMatchFail；runtime引用core独立42B解析：127.0.0.1:65008、ReqCmd0xa11a、FailReason0、TeamMemberNum0。客户端明确报开局失败 | [TDR/解析补证](../reports/room-load-return-tdr.json)；metadata memory_bytes不是wire offset，未发布DS密钥或完整原始payload | 协议语义补证；准确失败机制仍未证，不能由FailReason0或时间间隔推定超时。NetMode2初始化/DSPing/缺OnlineDS仍静态假设，待原包同图/最小Warn对照 |
| E43 | 原包同Map540/mode260/sub4097/账号/sourcecatalog对照20:51:02room1→05start；52:48真实普通场景/人物HUD/下水道任务/28:42→54:36计时26:55，HP10000/attack200/雷达标可见；没有7777/55108/65008，9989/动态仅记录 | [准备](../reports/original-room-control-preparation.json)、[启动](../reports/admin-original-room-control-uac-launch.json)、[简报](../reports/original-room-control-runtime-summary.json)、[raw](../reports/admin-ordinary-20261203-204953-200.json)、[精确stop](../reports/owned-stop-admin-ordinary-20261203-204953-200.json) | 原包正常房间单人PVE进图/HUD/计时通过，非练习；未测伤害/共享AI/双端/NetMode。319.788s授权提前停/288样本，held退出/独立全空/原save原包不变。对照收窄候选listen回归，精确根因与适配仍未证 |
| E44 | v3同长3物理body、2048全byte NM×local真值/原native语义/VM+jump/byteexact通过；仅mode2 localPC增加既有PBP/loader路径，DS1/remote3保留。实际TGGfxUISceneClient.StartMatch全解VM1965无travel/NetMode访问，原阻断解除；10logs AST保持 | [组件报告](../core/reports/local-host-candidate-verification.json)、[独立review](../reports/local-host-v3-independent-review.json)、[诊断review](../reports/loading-diagnostic-independent-review.json)、[生成器](../core/build_local_host_candidate.py)、[测试](../core/test_local_host_candidate.py) | 静态/组件通过，运行功能/日志可见性未验。仅host本地路径适配，无NetMode/Pawn/GRI/loading强写；相对diag659B为位移非全新行为。只读解包padding限制在review，deps/展开包/候选不入Git |
| E45 | 当前非smoke startMatch到allocator后仍调用ZNStartMatch单成员builder，Count1/一次LoadingMember、随机DSKey，与allocator token或既有owner endpoint绑定未证 | [有限静态控制流](../reports/multiplayer-room-allocation-static.json)；未做wire replay/hook/多人实测，memory_bytes非wireoffset | 静态阻塞，不能关闭smoke即宣告多人。后续需真实成员迭代/广播/共享endpoint-token/peer native connect；不盲port/key、不伪ready/不重写server |
| E46 | v3实际Map540普通room start21:14:49→约40%加载；21:17:52 423d/59 a213与v2 body相同（smoke65008/ReqCmda11a/FailReason0），7777仅15:52/17:22见→18:22释放→19:15回房，target55108全334样本0。10Warn前缀/native abslog未观测 | [最终简报](../reports/local-host-v3-runtime-summary.json)、[原报告](../reports/admin-ordinary-20261203-211333-335.json)、[精确stop](../reports/owned-stop-admin-ordinary-20261203-211333-335.json) | 真实v3失败，不是PVE ready/NetMode/双端；Warn不可见非函数未执行，初始化阶段仍不可见。367.601s held exit/归属明确/cleanup0，独立进程TCP/UDP空、原save原包不变。原包同图可进对照仍有效，不据此宣布具体根因 |
| E47 | 7个当前函数完整decode/VM+jump：UI EndMatch先ClientMatchStat，!IsPlayerInMatch时设1sConnectDSFailedTimer→ConnectDSFailed→a213/default0；room timer12秒/-1与观测不符；GetDSDirectPing只到native StartPingDS，无已证脚本failure callback。TCPNetDriver InitialConnectTimeout180有必要配置行/哈希 | [有限静态watchdog补证](../reports/start-failure-watchdog-static.json) | 解释结束后的423d/a213回报链，未定位上游native终止加载原因。实际NetDriver/180触发未证，不能断言超时根因/压制ping/关闭watchdog；继续数值阶段诊断 |
| E48 | 旧ac9f…7fe61同大小9script/799B/4096参数/VM+jump组件曾通过，但独立context assert发现skip55/31小于完整call56/32，复制前阻断，未部署运行 | [旧组件验证](../core/reports/zone-diagnostics-verification.json)、[独立失败](../reports/zone-probes-v1-review-failure.json)、[当前生成器](../core/build_zone_diagnostics.py)、[测试](../core/test_zone_diagnostics.py) | 失败保留：参数/VM+jump没覆盖context语义，FinalFunction应opcode1+ref8+argsVM，旧按8少1；已知正控71/71。旧版不算review通过，缺-232不等函数未执行，不宣称可用 |
| E49 | 探针修两uint16 context skip为56/32，新hash988781…741b39；AST full-expression与InitGame正控71/71交叉/4096cases/VM+jump/精确mask通过；独立review另重证全包caller0/三配置无binding/ByteToInt-BoolToInt/native context | [更正](../core/reports/zone-context-correction.json)、[v2组件](../core/reports/zone-diagnostics-v2-verification.json)、[独立review](../reports/zone-probes-independent-review.json)、[独立脚本](../host/review-zone-diagnostics.py) | 静态/组件PASS，真实server0xa017 key[-240,-200]日志后return无store/reportLocalMatch，排除-260/结算；未知native caller仍不能排除。运行可见性未验，不把组件当probe成功 |
| E50 | probe-v2 988781…741b39真实21:47:31起，21:48:44room/47 map540 start，52收到-229260/-2302/-2390；21:49:13因Return前rootNone合法性未证精确stop。106.623s/96样本held退出/独立进程TCP/观察UDP空、原save原包不变 | [最终简报](../reports/zone-probes-v2-runtime-summary.json)、[raw](../reports/admin-ordinary-20261203-214731-539.json)、[stop](../reports/owned-stop-admin-ordinary-20261203-214731-539.json)、[部署](../reports/zone-probes-v2-deployment.json)/[启动](../reports/admin-zone-probes-v2-uac-launch.json) | 真实Notify/Init/PBP/helper链到达，至少一次PBP为NM2/localPC0，不能推广全部PC/据此泛guard；-231/232/233缺失不判函数未执行。无加载成功/失败或PVE结果，旧VM/表达式/mask审阅执行结构不足，Return先行/不可达padding完整专家review新hash后才部署 |
| E51 | 旧-230为PBP VM0..15，-239入口VM15..25，Super167..177，UIClient guard273..288，真正IsLocalCall327..337；入口NM2/local0实测，但Super后guard时local未知 | [独立位置更正](../reports/zone-probe-pbp-order-correction.json)、[运行汇总追加WithdrawnInference](../reports/zone-probes-v2-runtime-summary.json)；E50真实值保留 | 明确撤“入口Local0→guard未走”推论，不能推广后续PC。下一只移-239至UIClient非None/guard前、保入口NM/正控，无新增功能；Return先行/不可达padding完整执行review后再部署 |
| E52 | probe-v3 f3fd…31a8c同大小9scripts/1093B，report后void Return、padding引用全不可达；Query失败保原Return/targets并复制Return；-239移Super/setup后VM278/guard288紧前，只UIClient非None路径。4096参数/VMjump/CFG无cycle/全移动root-child四坐标/精确mask及独立复现通过 | [组件](../core/reports/zone-diagnostics-v3-verification.json)、[完整padding更正](../core/reports/zone-padding-correction.json)、[独立review](../reports/zone-probes-v3-independent-review.json)、[22:01:26部署](../reports/zone-probes-v3-deployment.json) | 静态/组件/停机部署，无新功能guard/强写，无新运行。server no-store范围重证，原包未变。缺-239可UIClientNone不等false；旧ac9f/9887错误与E50真实报告均保留，下一root协调单轮实际可见性 |
| E53 | 用户明确可测试后，probe-v3于22:02:31 NormalRunAs controller31856/Ordinary600/SourceCatalog，hashf3fd…31a8c | [启动记录](../reports/admin-zone-probes-v3-uac-launch.json) | 实际已启动，真实正控/guard前local值/阶段/功能/清理待本轮；不把新部署/启动升为运行诊断或PVE成功，勿另起GUI |
| E54 | 原31856只空目录/未进engine无报告原因未得；wrapper同脚本一次重起8132/entry38240/game36868有效。Map540 start22:06:20，26 -229260/-2302/-2390 guard紧前，22:09:20 -2322/21 -2332晚到，23统计/30a213同default0/65008；22:10:35 7777释放仍65%loading，无HUD/未观察回房 | [重起](../reports/admin-zone-probes-v3-uac-relaunch.json)、[最终简报](../reports/zone-probes-v3-runtime-summary.json)、[raw](../reports/admin-ordinary-20261203-220518-913.json)、[精确stop](../reports/owned-stop-admin-ordinary-20261203-220518-913.json) | 实际NM2/guard邻近此PC Local0及人物普通timer/Real回调到达，不能再判人物未执行/所有PC不local/唯一根因。约180秒是相关时间非native因果证明。22:11:37held stop/42finally，383.327s/348样本独立进程TCP/观察UDP空、原save原包不变；PVE未ready，无双端 |
| E55 | 单owner hostUI候选0baba…64627c只两PBPguard36B/同大小，loader/char/diag全同f3fd，1024组合/全AST-CFG-context/其余节点targets/headers及独立byteexact通过；22:20:50停机部署原包未变，22:22:32 controller28380起600 | [组件](../core/reports/host-ui-candidate-verification.json)、[理由/限制](../core/reports/host-ui-experiment-rationale.json)、[独立review](../reports/host-ui-candidate-independent-review.json)、[部署](../reports/host-ui-candidate-deployment.json)、[启动](../reports/admin-host-ui-uac-launch.json) | 组件/部署/启动，不是PVE成功；UIRoot共享非remote隔离，重复调用幂等未证。wrapper/check只1账号100001/1owner/member/smoke/game持续核，严格私有单owner试验，真实HUD/任务/端口/清理待证，不靠无a213/InMatch验收 |
| E56 | hostUI实测22:23:38start/43正控260NM2guardLocal0，26:38 -232/-233均2→41 ClientMatchStat；无a213越过190s却7777于27:16释放/47回Map540普通房，无playHUD/计时。strict1owner/1start持续成立；395.188s/357样本受控stop/独立全空/原包save未变 | [最终简报](../reports/host-ui-runtime-summary.json)、[raw](../reports/admin-ordinary-20261203-222232-697.json)、[精确stop](../reports/owned-stop-admin-ordinary-20261203-222232-697.json) | UI只改变失败呈现，不是人物/联机修复；底层约180s加载回退未解。22:29:03heldstop/08finally/23独立进程TCP/观察UDP空，当前无GUI/observer；payload仅len/hash，无真实key发布 |
| E57 | 实际GetDSDirectPing完整script读取room或OnlineGameServerInfo.SAP再nativeStartPingDS；native EchoCheck/MaxPingTime字符串、bMultiThreadPing与BaseEngine7777/TCPNetDriver InitialConnectTimeout180配置有选行/哈希，直接xref未定位实现 | [有限静态研究](../core/reports/pingds-endpoint-static.json) | transport/包格式/65008与7777兼容/真实driver与上游因果均未证，不能改广告端口或关timeout/ping。下一有限loopback65008无回复observer仅计划，未运行、不抓系统流量/伪握手 |
| E58 | ownedDS observer独立静态/API只读review通过，AST无send/connect/listen/accept；exclusive127:65008 UDP/held query-only身份/逐包唯一源PID归属、unknown只计数，已归属只time/port/lenhash；TCP只同PID remote127:65008每秒状态；600s/4096包/持句柄finally flush | [独立review](../reports/owned-ds-observer-independent-review.json)、[observer源码](../host/observe-owned-ds.py)、[controller](../host/admin-baseline.ps1) | 静态/API，未bind/未game。正式运行先bound+identityready；silentbind改变ICMP/retry、TCP阴性可漏短RST，非DS/ready，不推测因果；不留payloadkey/未知来源metadata |
| E59 | copied runtime BaseEngine配置NetworkDevice=IpDrv.TcpNetDriver/InitialConnectTimeout180/ConnectionTimeout15，扫描DefaultEngine变体无该类override、bMultiThreadPing=true | [精简选行/哈希](../reports/runtime-netdriver-config-static.json) | 只静态配置，类名不证明TCP transport或active native driver，ownedUDP7777已实见；未见native timeout事件，180关联不等根因，不据此改driver/timeout |
| E60 | observer最终source2d84…8d277/controller21e95…1da92同hash，7项真实自有child/ephemeralUDP fixture通过：身份/错父创建拒绝/真实PID归属/unknown与注入ambiguous拒绝/noresponse/timeout close rebind/child退出；core独立增量review与PS7 Parse/ValidateOnly/preflight通过 | [fixture源码](../host/test-owned-ds-observer.py)、[报告](../reports/owned-ds-observer-fixture.json)、[最终review](../reports/owned-ds-observer-independent-review.json)、[preflight](../reports/owned-ds-observer-preflight.json) | 组件非nativegame：mapping为synthetic、额外owner row为合成注入，production65008未bind/无GUI。production CLI fixed65008/exactTGame无绕验；正式先bound+identityready，时间metadata receive_started_utc可对齐ZONE，不当DS/ready |
| E61 | 原helper/Go源码在Dwork、原NZ2026命名范围、4zip+7z20772目录项和文档指向4路径中未找回；仅已有本项目替代helper。另玩家launcher目录同原Client junction，其README亦未验game/room/multi，未执行其历史PS5命令 | [有界只读侦察](../core/reports/helper-source-reconnaissance.json) | 阴性限指定范围，不证明其他位置无backup；只文件名/归档目录无提取/无未知EXE/无个人会话凭据扫描，原游戏save未改。继续现binary/script/窄observer证据，不把新launcher当联机成功 |

组件汇报尚无独立结果文件的条目明确注明来源，不提升为双端实战结论。

原安装说明及历史普通启动/进图条件见 [known-startup.md](known-startup.md)。其中历史普通运行 `NetMode=0`，以及历史 UE3 `Launch.log` 分块加密的记载，均不能当作当前 native 联机通过证据；当前排查也不能仅凭缺少明文日志判定引擎未运行。

## 模式支持

| 模式/地图 | 当前角色 | 地图加载/原生监听 | 两玩家同局 | AI/伤害/生命/进度 | 结论 |
| --- | --- | --- | --- | --- | --- |
| PVE：AD34-Capital_340_Main，MapId 457 | 第一候选；配置确认Mode260、普通4097、英雄4099 | server/listen分别151/149样本目标UDP0，目标世界未观测 | 未验证 | 未验证 | 不可标记已支持 |
| PVE：AD34 `_A` 变体，MapId 546 | 后续候选 | 未验证 | 未验证 | 未验证 | 未支持声明 |
| 其他 PVE 模式 | 后续逐模式盘点 | 未验证 | 未验证 | 未验证 | 排在首条 PVE 之后 |
| PVP 模式 | 保留目标 | 未验证 | 未验证 | 未验证 | 延后，未取消 |

## PVE 双端验收清单

每次运行记录版本、地图/模式、两端身份、主机/客户端日志、实际端口、开始与结束状态。以下各项单独记录通过、失败或未执行；不能以“玩家可见”替代后续项目。

| 项目 | 要观察的事实 | 当前结果 |
| --- | --- | --- |
| 同一实例 | 两个不同身份进入同一 DS/地图，双方可见对方 | 未执行 |
| 玩家复制 | 移动、转向、射击/动作在双方一致 | 未执行 |
| 敌人 | 生成数量、位置、状态与死亡在双方一致 | 未执行 |
| 伤害与生命 | 对敌与受击结果、生命变化一致，不重复结算 | 未执行 |
| 死亡/复活 | 玩家死亡、观战/复活在双方一致 | 未执行 |
| 进度 | 波次、机关/任务目标、Boss/关卡推进一致 | 未执行 |
| 结束/结算 | 通关/失败判定与结算身份正确 | 未执行 |
| 断线与退出 | 退出一个玩家不破坏剩余实例；停止只清理本次进程 | 未执行 |
| LAN/虚拟 LAN | 跨实际端点连接，地址与 UDP 回程正确 | 未执行 |

## VMware 盘点边界

game_recon 只读确认 `D:\VM` 为 VMware 26 工具目录，并发现用户目录下已有运行中的 Windows Server 2019 VM（4 CPU、8 GiB、NAT、无快照）。未操作 guest、未改变 VM 状态，也尚未把它用于第二客户端验证。
