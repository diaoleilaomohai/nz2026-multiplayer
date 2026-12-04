# 接力入口：COOP26

**用户明确“先暂停一下”；暂停记忆记录于2026-12-04 10:21:42 +08:00。** 所有研究、开发、测试和GUI停止，后续须等待用户明确“继续”；本项目尚未完成。最后实测[100629-199简报](../reports/character-route-runtime-summary.json)/[postrun](../reports/character-route-postrun.json)：早晚同PID257 selector/local均3，仍180-181秒人物/184秒统计/失败结算noHUD，388.046秒/349样本；10:14:06独立全清，runtime10:21:00再确认本任务game/entry/server/controller/observer活动0。当前实体overlay仍22dbe…ede2、Base180/ZONE55206，原包/存档未变。

**暂停未验证清单及恢复第一步：** 工作区仅`core/build_character_scheduler_diagnostics.py`未跟踪，保留未纳暂停提交；私有sandbox/character-scheduler-probes-v1的UTGame.character-scheduler.u及manifest.json（4c16770369c0712a731f8cbae86089ab72a735326abb498022e3f69129ea3dfe/115973244B，单Show59差字节）未部署，**core tests未写/未跑、独立review未完成，不能称PASS/ready，不可直接启动**。拟-239/PID bit0=原IsProcessingAvatarData(queue非空)、bit1=PCCtimeractive；当前22dbe仍selector/local schema。用户继续后先补core tests、核该单名称继承override并独立review，双方PASS才允许停机部署；不在暂停期间继续补实现/测试或新GUI。私包/依赖/原始payload不入Git。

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

2. **T40下一只Show helper单body、同postBegin/late位置改queue/timer二位，未candidate定稿/双审/部署/GUI。** 固定bit0=原IsProcessingAvatarData()(AvatarCharStatus非空)，bit1=GRI.IsTimerActive('ProcessCharacterCreation')，0/1/2/3在validtypedcontexts下为none/queueonly/timeronly/both。原Start/late位置/全部功能/typeguards/报告通道保，26refs不加第三位，不清timer/强Restart或改门槛。Begin前置StarttimerActive对NM2会早退仅有依据候选，未实际命中确证；新bits也不证明PCCbody执行，不混T39selector/local或更旧readycache。

本轮runtime已核实际run`admin-ordinary-20261204-100629-199`，35932→entry3484→held game51832（10:06:30创建/mapping/held）；10:07:30同Map540/Mode260/Sub4097单成员房，33真实start，44 postBegin新-239 PID257=3，actualByPRI/local两条件同时true，非ready/cache。只证明原Begin调用返回后的采样，不证append/timer尾、PCC/ByPRI分支或native实际执行；晚phase/终态/HUD/持续端口/清理仍待本轮，不热改。
3. runtime已完成[269顶层copied配置有界搜索](../reports/loading-watchdog-config-static.json)，只有TGNet5000/无关武器load2，未找到native180因果证据；后续仅具体TG watchdog/MaxLoadingTime/native函数名线索，不为180扫全世界。保留[配置层](../core/reports/timeout-config-layer-static.json)及[独立review](../reports/timeout-probe-independent-review.json)中的effective配置未知限制；65008阴性也不支持盲改endpoint。不上调/关闭timeout、不压ping或伪握手/ready。
4. 每个稳定实测节点由docs形成最小allowlist并正常commit/push/SSH复核，不等下一候选；root只指挥。只有主机真正进图/持续监听/NetMode有证据后，才恢复真实成员/endpoint/token并做双端，不能关smoke即称多人。

[LocalPlayer接口静态补证](../core/reports/local-player-interface-static.json)：CreatePlayer非exec且会创建额外LocalPlayer，nativeLocal0不足以盲调或强写Pawn/GRI。实际InitInputSystem完整1696B/2312VM可在GRI ready时VM845调用Character，晚人物标记不等ServerLoad query失败；下一只读关联现有对象，当前不改包/decoder/console。

当前包[组件](../core/reports/object-state-diagnostics-verification.json)/[独立review](../reports/object-state-independent-review.json)为b18d基0baba三scripts238B，768/12288+131独立cases。schema：`-239` item=PRI.PlayerID、value七bitmask，bit0..6=Player/LocalPlayer/Pawn/PRI/GRI/first-player/InitialComplete；NMstage item=PC.TGPRI.Uin（缺/不可解析0），正控仍map540。late在Initial=true前，bit6false预期，bit5cast失败默认false；早晚UIN/ID零或冲突不合并，关联非native地址唯一性证明，勿和旧localbool/mapitem混用。

[GRI watchdog证据](../core/reports/character-processing-watchdog-static.json)完整11tag流6819B证MaxSetCharTime typedFloat180；实际缺臂/unprocessed elapsed>Max→1sForceReturnRoom并跳过Cache/PreLoad/BeginProcess。与180/183相符但实际GRI subclass/本轮分支命中未正控。[独立arm静态](../reports/first-person-arm-fallback-static.json)setter先赋资源不先依赖Pawn；前置cache/readiness仍可使fallback不可达，保持不动。RestartPlayer等loading完成通知才续spawn，viewport仍需first-player/Pawn，不改watchdog/菜单shortcut/强资源LoadingRestart或造PC。

[身份接口静态](../core/reports/local-pri-identity-static.json)恢复IsLocalPlayerPRI74disk118VM为Owner→PC.Player→LocalPlayer的原Engine脚本，旧native术语撤回但artifact/调用typeguard不变。原FindLocalPlayer224/332按PRI.Uin==LoginUIN取GRI.PRIArray首匹配，无LocalPlayer条件；非空identity/exact当前PRI/typed reciprocalOwner的未来权限表达式仅准备，未预算/实施/测试，不是独立认证/唯一用户/多人证明。当前22dbe本轮已完成/全清，无功能变化，下一schema候选未部署。
## 当前物理状态与回滚

- 运行壳sandbox/host-pve-01，当前实体overlay **character-route-probes-v1** 22dbe…ede2、Base180；10:14:06独立全清，未新GUI。回滚sandbox/local-material-candidate-v1/UTGame.local-material.u为722e，只停机操作。当前-239两位selector/local/itemPlayerID，下一计划queue0/timer1未部署，勿混schema；ROLE/ZONE/GM=55105/55206/55180、register55181。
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
