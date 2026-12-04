# 接力入口：COOP26

**用户已于2026-12-04恢复。** 暂停历史在Git3490195。docs_sol管理Git及接力，core_sol负责组件，runtime_sol负责独立复核与运行，root负责指挥和用户沟通。上次实际开房早晚同PID257 selector/local均3，180秒附近仍失败，388.046秒/349样本，10:14:06全清。 [T39简报](../reports/character-route-runtime-summary.json)、[清理](../reports/character-route-postrun.json)。

**先证原版阳性。** 在原包和Listen使用同一诊断，逐级验证同一控制器收到Notify、定时器与旁观者条件、实际Restart派发以及Pawn。原包阳性须结合可操作HUD及报告送达。若诊断无法可靠区分这三类停点，停止重复请用户开房，离线修正上报或插桩设计。第一关仍是房主可操作、任务推进、跨180秒。双人大厅待独立Windows环境，当前已有用户VM不参与。

**3353原版诊断对照已结束。** 开局后覆盖210.132秒，随后自然到期并清理。用户实见人物进入世界、受伤、商店可购HP，手与武器不可见、无法射击。历史原包仅证HUD及任务计时，射击基线待核。十条-238行与原版序列相同，无可归属Notify探针。带签名新候选解决字段碰撞，实际送达仍待证。未修改原包3cb93b随后完成同房主同图对照，亦复现无手和武器，开局后覆盖210.137秒。隔离存档未查到角色道具覆盖或已删除初始道具，加载日志显示角色100600与武器100497。GM只读核对首个背包含未过期主武器100497及副武器100009。GM检查未发放道具或修改账号，检查已清理。武器告警与该资源的关系未证。Listen实机暂停。 [未修改原包对照](../reports/stock-combat-runtime-summary.json)。 [3353运行摘要](../reports/notify-entry-original-runtime-summary.json)。

三件已核武器相关资源在源目录与隔离 overlay 一致，缺文件假设仍待证。旧 CUA 输入送达未验证。下次已有必要实测时，先用 Esc 菜单响应确认输入，再尝试切 USP 与开火。本轮保持停机。

**T40运行已结束。** 用户确认大厅→自建房间→local channel→local subchannel→房间列表创建。服务记录12:47:50建房、12:48:27开局，Map540/Mode260/Sub4097。13秒同局早样本PlayerID257、-239=3，采样时GRI队列非空且PCC定时器active。600秒控制器窗口从启动计时，自然到期前最后采样距实际开局74.693秒。晚期状态、是否跨180秒及可玩PVE均未验证。12:50:22独立复核自有进程与监听已清。游戏最后一次采样仍活，应用日志无对应崩溃或挂起事件，关闭时点符合控制器到期清理，报告未记单独终止时刻。 [运行摘要](../reports/character-scheduler-runtime-summary.json)。

更新：2026-12-04（Asia/Shanghai）。Project ID `nz2026-multiplayer`，代号 `COOP26`，独立仓库 `D:\work\nz2026-multiplayer`。先读本页和根 [AGENTS.md](../AGENTS.md)，历史完整事实/失败与更正在 [证据矩阵](validation.md)、[看板](taskboard.md)、[决策](decisions.md)，无需回看聊天。

## 当前结论与下一动作

**最新material722e有效run仍180秒失败、回Map540普通房，完整清理无实例。** [简报](../reports/local-material-runtime-summary.json)/[raw](../reports/admin-ordinary-20261204-090806-040.json)/[stop](../reports/owned-stop-admin-ordinary-20261204-090806-040.json)/[postrun](../reports/local-material-postrun.json)：49424→entry51792→held game39436、ZONE55206，09:09:13start，24=11s PID257gate1；09:12:13=180s人物UIN100001/NM2、同PID257gate3→16Stats183s，09:14:45已回同Map540普通房，无HUD/任务计时，owned7777已释放。09:15:54.997 exactheldstop，474.116s/428样本，09:16:20独立进程TCP55206等/观察UDP全0，sourcepkg/save/Base180原hash不变，overlay722e。实际PCC实现/ByPRI选中/IsLocalPRI/AvatarCharStatus/native命中未观测，不称material流程已执行/判native失败；0xab92是FORBID_TALK非人物或游戏进展。

前一[ARM跨日结果](../reports/arm-fallback-runtime-summary.json)仅fallback许可未解180/183秒，无HUD，reach未证不判DynamicLoad执行失败；428.325秒/388样本完整清理，原hash不变。

前一[object-state结果](../reports/object-state-runtime-summary.json)同样early0/24不可关联、lateUIN100001/ID257=27、180/183秒后回大厅无HUD，352.36秒/319样本完整清理。

**上轮timeout15实验仍180秒/无PVE，已恢复180且独立全清。** [简报](../reports/timeout-probe-runtime-summary.json)/[raw](../reports/admin-ordinary-20261203-230813-031.json)/[stop](../reports/owned-stop-admin-ordinary-20261203-230813-031.json)/[postrun恢复](../reports/timeout-probe-postrun-restore.json)：31580→entry32436→held game46644，23:09:32 Map540 start→23:12:32人物232/233均2（180秒）→34统计423d（182秒）；7777于23:13:09已释放，23:14:02仅失败结算/未通关，无HUD/任务计时。同observeroff的22:22 hostUI基线人物也是180秒，实际偏移0而非预期-165；所选配置未提供时序控制证据，in-process值未直读使阴性仍可能是配置未生效或其他timer，不能排除全部native等待。23:14:04heldstop，356.556秒/324样本，23:14:29独立进程/TCP/观察UDP全0、workspace exact回原180 SHA39a359…e4750a7，overlay0baba/原config/包/savehash不变。15不保留默认，不继续轮猜其他timeout。

observer source SHA`2d84dce0ffbe0615546d16af2c23f8e68a1dce9c84a5fea395876daa8248d277`、controller`21e95b8e7b465b20b4eb6011898e627a391ff9451af9a5ea7605ef19d2f1da92`。[fixture7](../reports/owned-ds-observer-fixture.json)/[独立review](../reports/owned-ds-observer-independent-review.json)/[preflight](../reports/owned-ds-observer-preflight.json)同hash通过，仅组件。真自有Python child/临时UDP验证归属、unknown只计数/ambiguous拒绝/noresponse/timeout释放；mapping synthetic、额外owner row为合成注入，未作native流量或生产65008验收。正式固定127:65008 UDP exclusive/noresponse/exact隔离TGame，query-only held身份，每包唯一sourceport归属held游戏才留time/port/lenhash，无payload/key；TCP仅同PID remote127:65008每秒状态；600秒/4096包、finally flush/持句柄精确清理。silentbind改变closed-port ICMP/retry、TCP阴性可漏短connect/RST，不当DS/ready或因果证明。

**前一hostUI轮已完整失败/清理。** [简报](../reports/host-ui-runtime-summary.json)/[raw](../reports/admin-ordinary-20261203-222232-697.json)/[stop](../reports/owned-stop-admin-ordinary-20261203-222232-697.json)：22:23:38 map540 start、43正控260/NM2/guardLocal0，22:26:38 -232/-233均2→41统计423d/52markhalo；无a213越过190s，却7777于27:16释放、47回Map540普通房，无HUD/任务计时。395.188s/357样本，22:29:03heldstop/08finally/23独立全空，strict1owner/1start持续、原save原包不变。只改变失败呈现，底层约180秒回退未解；sharedUI/重复StartMatch幂等及产品host身份未证。

[有效probe-v3实测](../reports/zone-probes-v3-runtime-summary.json)已证22:06:26 NM2/guard紧前此PC Local0，22:09:20普通timer、21 RealCharacter晚回调执行；23统计/30a213、7777释放仍65%loading，无HUD/未观察回房。383.327s/348样本完整清理，首次31856未进engine原因未得。不能再推人物未执行/所有PC不local/localfalse唯一根因。旧probe-v2入口false在Super前不能推guard值；旧context错误与Return-padding风险、修正及真实信号均保留于[矩阵E48–E54](validation.md)，不要抹旧失败或回退旧探针。

[原包同图普通房间对照](../reports/original-room-control-runtime-summary.json)真正进入Map540/Mode260/Sub4097普通PVE世界/HUD/下水道任务，计时28:42→26:55，非练习；319.788s精确清理/独立无残留/原save原包不变。listen v2/v3仍加载失败（矩阵E41/E46），目录WalkDir不follow junction造成的旧falsemissing已更正（E40）；不可再当素材缺失。尚无原生DS、双客户端同局、共享AI/伤害/死亡/进度成功。

1. **T39早晚同有效PID257 selector/local均3，仍失败，全清无实例。** [简报](../reports/character-route-runtime-summary.json)/[raw](../reports/admin-ordinary-20261204-100629-199.json)/[stop](../reports/owned-stop-admin-ordinary-20261204-100629-199.json)/[postrun](../reports/character-route-postrun.json)，35932→entry3484→heldgame51832，10:07:33start/44postBeginPID257=3；10:10:33=180s232/34=181s233 UIN100001/NM2、同257=3，37Stats184s，临时7777释放。10:12:15仅失败结算/noHUD/无任务计时/未见回房。仅排两采样点ByPRIfalse/localfalse，不能证实际PCC/material/native完成或Begin成功append/timer尾，authUID替代不实施。10:12:52.187heldstop/57finally，388.046s/349样本，10:14:06独立进程TCP/观察UDP全空，sourcepkg/save/Base180原hash/overlay22dbe，当前不新GUI/热改。

2. **冻结Listen功能补丁，转正常专服路线。** 只有定位可信加载断点且可预言用户可见改进时再评估Listen，同轮不再请用户重跑。用户点名的 E:\夸克\NZ2026\安装说明.txt 只说明管理员GM登录与原单机存档。v105版本状态与GM/库存修复说明无专服入口。现装Server为Go ROLE/ZONE/GM及client-entry，Client Win64直列TGame.exe和CEFProcess.exe。包根说明引用的v105作者安装说明及累计补丁两条路径缺失，旁边更新ZIP的135个目录项按专服入口、原helper及匹配说明的名称检索无匹配。Go allocator引用缺失的 ../nz-re/probe_engine_command.py，现兼容helper的5项测试通过，历史186秒实际专服启动未见目标世界或由该进程持有的UDP。下一步获取匹配v105专服入口与说明（作者原helper配套组件或单发程序与资源），先隔离无界面启动目标地图并核实当次地图完成日志及进程自有UDP。 [核心状态](../core/reports/core-status.md)、[真实启动对照](../reports/native-server-valid-summary.json)。

补查用户指定的 NZ26-服务端-v105 与 NZ26-用户端-v105，两者是配套分发包装。用户端的 Client 是指向原游戏 Client 的 junction，start-client.ps1 选择本地 Client 或 GAME_ROOT，再将远端连接参数传给 client-entry。服务端根无 Client，start-server.ps1 只检查同级 Client/Binaries/Win64/TGame.exe，有该入口才传 game-root 与 Python，当前默认大厅，两个根没有自动共享。与原安装逐文件同 SHA-256，前缀分别为 nzserver.exe CE75F8D1、nzserver-gm.exe 4AB06DF2、client-entry.exe CD75C6D3、TGame.exe 20E5BF31、UTGame.u 3CB93B69。两包未查到额外专服组件，原生 DS 仍待实测。分发的启动服务端.cmd 和开始游戏.cmd 显式调用 Windows PowerShell 5，本机按 PS7 要求未执行。

如后续有明确的普通房间实验，使用600秒控制器窗口并在前390秒确认服务端开局，为开局后采样预留210秒。 [采样流程](../host/README.md#普通房间完整采样)。

3. **双人大厅待验。** 启动同一隔离smoke主机（host/host.ps1），使用两台Windows、两个测试账号及匹配NZ26副本，各保独立可写日志/配置。通过同一个主机的LAN/Radmin IPv4配置ROLE55105、ZONE55206、panel55180，先核对panel/register管理面绑定范围。launcher离线20项通过，ZONE选项用于连通检查。现有admin-baseline以单房主为边界。双方进入local channel/local subchannel的同一Map540房，核服务端两UIN、双端名单和离开/重进传播，实验截止于开局前。第二台客户端及真实跨机连通待验，现有用户VM只作已完成的盘点。

4. **房主加载差分继续。** 原包同图成功对照开局+103.788秒已有HUD，entry-stdout出现AD43鳄鱼AI武器挂件告警。T39/T40日志无同类命中。T39人物信号在+180/+181秒，T40仅+13秒队列与计时器皆有，+74.693秒为最后采样。原包-233/-239的item语义与探针不同。现有日志缺Pawn/Notify/Restart可核事件，成功与失败之间的因果断点待证。 [原包对照](../reports/original-room-control-runtime-summary.json)、[T39](../reports/character-route-runtime-summary.json)、[T40](../reports/character-scheduler-runtime-summary.json)。

本轮runtime已核实际run`admin-ordinary-20261204-100629-199`，35932→entry3484→held game51832（10:06:30创建/mapping/held）；10:07:30同Map540/Mode260/Sub4097单成员房，33真实start，44 postBegin新-239 PID257=3，actualByPRI/local两条件同时true，非ready/cache。只证明原Begin调用返回后的采样，不证append/timer尾、PCC/ByPRI分支或native实际执行；晚phase/终态/HUD/持续端口/清理仍待本轮，不热改。
3. runtime已完成[269顶层copied配置有界搜索](../reports/loading-watchdog-config-static.json)，只有TGNet5000/无关武器load2，未找到native180因果证据；后续仅具体TG watchdog/MaxLoadingTime/native函数名线索，不为180扫全世界。保留[配置层](../core/reports/timeout-config-layer-static.json)及[独立review](../reports/timeout-probe-independent-review.json)中的effective配置未知限制；65008阴性也不支持盲改endpoint。不上调/关闭timeout、不压ping或伪握手/ready。
4. 每个稳定实测节点由docs形成最小allowlist并正常commit/push/SSH复核，不等下一候选；root只指挥。只有主机真正进图/持续监听/NetMode有证据后，才恢复真实成员/endpoint/token并做双端，不能关smoke即称多人。

[LocalPlayer接口静态补证](../core/reports/local-player-interface-static.json)：CreatePlayer非exec且会创建额外LocalPlayer，nativeLocal0不足以盲调或强写Pawn/GRI。实际InitInputSystem完整1696B/2312VM可在GRI ready时VM845调用Character，晚人物标记不等ServerLoad query失败；下一只读关联现有对象，当前不改包/decoder/console。

当前包[组件](../core/reports/object-state-diagnostics-verification.json)/[独立review](../reports/object-state-independent-review.json)为b18d基0baba三scripts238B，768/12288+131独立cases。schema：`-239` item=PRI.PlayerID、value七bitmask，bit0..6=Player/LocalPlayer/Pawn/PRI/GRI/first-player/InitialComplete；NMstage item=PC.TGPRI.Uin（缺/不可解析0），正控仍map540。late在Initial=true前，bit6false预期，bit5cast失败默认false；早晚UIN/ID零或冲突不合并，关联非native地址唯一性证明，勿和旧localbool/mapitem混用。

[GRI watchdog证据](../core/reports/character-processing-watchdog-static.json)完整11tag流6819B证MaxSetCharTime typedFloat180；实际缺臂/unprocessed elapsed>Max→1sForceReturnRoom并跳过Cache/PreLoad/BeginProcess。与180/183相符但实际GRI subclass/本轮分支命中未正控。[独立arm静态](../reports/first-person-arm-fallback-static.json)setter先赋资源不先依赖Pawn；前置cache/readiness仍可使fallback不可达，保持不动。原包与T40的Notify和两种RestartPlayer脚本一致。Notify清等待标志后检查0.2秒加载完成定时器，定时器活跃且非旁观者才调用RestartPlayer。实际重启路径仍有等待条件，viewport另读Pawn和first-player。ServerSetProcessingComplete只置位。保留的运行日志无法核对实际派发、子类选择或Pawn生成。 [静态校核](../core/reports/character-notify-restart-static.json)。

[身份接口静态](../core/reports/local-pri-identity-static.json)恢复IsLocalPlayerPRI74disk118VM为Owner→PC.Player→LocalPlayer的原Engine脚本，旧native术语撤回但artifact/调用typeguard不变。原FindLocalPlayer224/332按PRI.Uin==LoginUIN取GRI.PRIArray首匹配，无LocalPlayer条件；非空identity/exact当前PRI/typed reciprocalOwner的未来权限表达式仅准备，未预算/实施/测试，不是独立认证/唯一用户/多人证明。当前22dbe本轮已完成/全清，无功能变化，下一schema候选未部署。
## 当前物理状态与回滚

- 运行壳sandbox/host-pve-01，当前实体overlay为未修改原包3cb93b，Base180、ZONE55206。13:35独立核对自有进程、控制器及监听均已清理。停机回滚路径为3353诊断候选。 [部署](../reports/stock-combat-deployment.json)。
- workspace `Client/Engine/Config/BaseEngine.ini` 已由[postrun恢复](../reports/timeout-probe-postrun-restore.json)exact回原180，SHA`39a3596b894b1de4247950ac6581e48694a4f61bf1f973ab442a8a3ede4750a7`；15候选/原backup/manifest仅sandbox/timeout-probe-v1私存，不入Git，不要为查状态重新apply。23:05[预检restore](../reports/timeout-probe-restore.json)保留原记录，23:14最终恢复另文件，不能混用。
- 原包hash `3cb93b6907601755cea433a6bc7406e7f5ad64d89353f355f38dfc93ffaf748b`，位于原安装 `E:\夸克\NZ2026\本体\NZ26`；从未用实验覆盖原包/个人save。工作区`CookedPC`指向物理overlay，原源junction保留`CookedPC.source-link`，其他素材仍只读联接。
- [overlay脚本](../host/prepare-cooked-overlay.ps1)仅停机操作精确workspace junction，Restore只移junction本身，禁止递归删除/写穿资源。Prepare默认v2是历史入口；当前character-route以[专门部署](../reports/character-route-deployment.json)为准，勿为查状态重跑Prepare。
- 测试账号`COOP26_baseline`当前隔离UIN100001；preflight历史100003不可硬编码复用。workspace `player_level`曾插入一行level100/exp9574910作成熟进度对照，备份仅sandbox，[工具](../host/set-test-account-level.py)/[记录](../reports/mature-level-comparison.json)可精确恢复。本轮越过练习门槛，不证明等级是唯一原因；原个人档案未改，不让用户刷练习。
- SourceCatalog只server只读原Client资产，entry/overlay/DB/config/log仍workspace，Ordinary/smoke=true禁native allocator。本instance ROLE/ZONE/GM=55105/55206/55180、register55181，entry仍ROLE55105；ZONE55206仅本次可选参数，默认/launcher仍55106待后续统一，不硬读旧端口。smoke65008非DS，临时owned7777非ready。

## 近期关键证据

| 节点 | 已证明与限制 | 接力证据 |
| --- | --- | --- |
| 原包同图普通房间 | Map540/Mode260/Sub4097；20:51:02room→05start；真实普通PVE场景/人物HUD/下水道任务/28:42→26:55计时，非练习。319.788s提前清理/独立无残留/原包save未变；未验伤害/共享AI/双端 | [简报](../reports/original-room-control-runtime-summary.json)、矩阵E43 |
| v2 SourceCatalog | 同图room/start/local参数→约40%加载；owned7777于20:31:52/33:02见、34:38释放、35:56回大厅；545样本55108=0，605.893s全清 | [简报](../reports/listen-v2-room-runtime-summary.json)、矩阵E41/E42 |
| 失败协议 | 423d=ClientMatchStat；a213=ReqStartMatchFail。core独立42B解析127.0.0.1:65008/ReqCmda11a/FailReason0/TeamMemberNum0，客户端明确报开局失败；精确机制未证，不猜确定超时 | [TDR补证](../reports/room-load-return-tdr.json)；memory_bytes不是wire offset |
| v3候选 | 2048全byteNM×local组合/native语义/VM+jump/独立byteexact通过。仅localNM2加既有PBP/loader初始化，保DS1/remote3，无NetMode/Pawn/GRI/loading强写；10既存Log→Warn。动态UIStartMatch完整VM1965，无travel/NetMode访问；运行仍失败，组件通过不等修复 | [组件](../core/reports/local-host-candidate-verification.json)、[review](../reports/local-host-v3-independent-review.json)、矩阵E44/E46 |
| v1历史错误 | native150/0x96被误标<=，实际<；旧guard<2排除Listen2，旧evaluator镜像通过已撤销。v1刚起后静态阻断/精确提前停226.352s。v2改<3且真实循环交叉验证，旧包/报告不覆盖 | [core更正](../core/reports/listen-guard-correction.json)、[host更正](../reports/listen-overlay-v2-correction.json)，矩阵E35/E38/E39 |
| 目录索引 | Go WalkDir不follow overlay Maps根Junction导致假missing；AD43/AD34原文件实有。分离只读source catalog后真实room/start到达，不当资产缺失/监听失败 | [静态](../core/reports/catalog-junction-static.json)、[运行](../reports/listen-v2-catalog-confound.json)，矩阵E40 |
| 人工练习 | 新账号自建房间被强制练习，用户称大都会/精确map未核，非正常Notify路径；459样本55108=0且清理通过。后续原包普通房间对照才是正常路径成功 | [简报](../reports/human-pve-practice-summary.json)，矩阵E34 |
| F8/只读image | F8/click投递未证实，不判Console不可用；真实image首PEB8B读取Win32=5/read0/无dump，不绕保护。旧server/listen argv仅大厅/UDP0，不能泛化UE3不支持 | [image/UI](../reports/image-ui-runtime-summary.json)、矩阵E25–E32 |
| 后续多人分配 | 非smoke现有ZNStartMatch仍Count1/单成员，builder随机DSKey与allocator token/既有owner endpoint共享绑定未证；需要真实成员迭代/广播/peer connect，不能每端各开listen地图 | [有限静态证据](../reports/multiplayer-room-allocation-static.json)，矩阵E45 |

当前实际对照地图是`AD43-Europe_AD43_PBR_Main`（影溯·大都会，Map540）。原首候选`AD34-Capital_340_Main`（庆典狂澜，Map457/Mode260/Sub4097，英雄4099）仍保留后续，不能混用地图ID。原helper的未知进程内Exec/初始化/解码仍缺，现实现非完整复刻；55秒ready不能靠放宽判据通过。历史Launch.log可能加密，明文缺失不证明引擎/函数未运行。

## 分工与不可变边界

- root只指挥/分派/验收/沟通；所有技术操作由subagents执行。runtime=`pve_runtime_v2`负责host/sandbox/真实运行；core=`pve_core_v2`负责core/候选/协议；docs/Git=`project_docs_v2`独占index/commit/push。历史报告保留原agent名。
- 目标是LAN/Radmin多玩家同一PVE，PVE先于PVP/其他模式，公网后续；普通单人进图/UDP/ready/relay均不是多人完成。
- 用户默认不会编码，agents承担构建/运行/诊断/清理，只把必要系统确认/确实缺失信息/当前工具不能投递的必要UI交给用户；不让用户修代码或刷练习。
- 只停止本任务精确领属的PID/创建时间/父子/mapping/held handle进程；未知路径/归属不能报0。结束核独立残留/端口/原save/原包hash。已有用户VM（`D:\VM`）只盘点不操作。
- UI只用支持的Computer Use JS APIs，遵守其技能；不混用PowerShell UIA或自造Win32绕过投递限制。CUA无错误不等输入送达，未证UIPI根因。
- 全部shell显式用已核实PS7；当前可执行文件如下，禁止PS5/powershell.exe/WindowsPowerShell及间接回退，版本更新后可靠重新发现：

```text
C:\Program Files\WindowsApps\Microsoft.PowerShell_7.7.0.0_x64__8wekyb3d8bbwe\pwsh.exe
```

## Git与可执行接力

用户已授权`git@github.com:diaoleilaomohai/nz2026-multiplayer.git`正常commit/push。作者`Codex <codex@openai.com>`仅仓库本地配置；SSH严格hostkey，不读私钥/关闭验证/force push。最新已SSH push并经只读HTTPS远端引用精确复核为`73a1010644dbd61b33cb59ba86547c81d7959255`（selector/local实测及完整清理，11files/194252B），`23b560b`为ARM准备/启动（该次SSH读回超时后HTTPS精确复核），`3b55536`为watchdog/arm静态；旧错误/更正与实测均保留。后续以实际git log及远端复核为准，暂存不等上传。

仅纳明确allowlist源码/文档/精简证据；不纳sandbox、原包/115MB候选/回滚、DB/save、deps/wheel、54MB解包、截图/完整日志/个人全局AGENTS。ignore已核查不替代实际暂存/敏感/大小审查。不要为每个文字改动单独commit，按实质节点提交。[工程规则](development.md)。

在已核实PS7中，以下只读命令可核当前接力，不启动游戏：

```powershell
& 'C:\Program Files\Git\bin\git.exe' status --short
& 'C:\Program Files\Git\bin\git.exe' log -3 --oneline
Get-Content -LiteralPath 'D:\work\nz2026-multiplayer\reports\local-host-v3-runtime-summary.json' -Raw
```

`host/admin-baseline.ps1`、overlay Prepare/Restore、DB apply/restore都会产生实际作用；本页不调度重跑。先与实时负责人确认稳定版本/唯一实例及root计划。失败原报告不能改成功，新增更正再更新本页/AGENTS/矩阵。
