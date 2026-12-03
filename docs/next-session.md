# 接力入口：COOP26

更新：2026-12-03（Asia/Shanghai）。Project ID `nz2026-multiplayer`，代号 `COOP26`，独立仓库 `D:\work\nz2026-multiplayer`。先读本页和根 [AGENTS.md](../AGENTS.md)，历史完整事实/失败与更正在 [证据矩阵](validation.md)、[看板](taskboard.md)、[决策](decisions.md)，无需回看聊天。

## 当前结论与下一动作

**单owner hostUI轮已完整失败/清理，无游戏或observer实例。** [简报](../reports/host-ui-runtime-summary.json)/[raw](../reports/admin-ordinary-20261203-222232-697.json)/[stop](../reports/owned-stop-admin-ordinary-20261203-222232-697.json)：22:23:38map540 start、43正控260/NM2/guardLocal0，22:26:38 -232/-233均2→41统计423d/52markhalo；越过190s无a213，但7777于22:27:16已释放、47回原普通房，**无playHUD/任务计时**。22:29:03held stop/08finally/23独立全空，395.188s/357样本，strict1owner/1start持续成立、原save原包未变。UI只改失败呈现，底层约180s回退未解，不是人物/联网修复。

下一仅[静态nativePing研究](../core/reports/pingds-endpoint-static.json)+**localhost65008无回复observer方案**会诊，先证原广告端点真实活动，不新跑GUI、不伪握手/响应、不抓系统流量、不改port/timeout；只能精确本机单端点有限观察、来源归属held游戏、len/hash/安全分类不留密钥payload。runtime实现/core独立review后才提出明确运行方案，当前无observer运行/新功能候选，用户不必操作。

观察器[core独立静态/API review](../reports/owned-ds-observer-independent-review.json)现已PASS，[源码](../host/observe-owned-ds.py)/controller集成稳定性向runtime取。只固定IPv4 127.0.0.1:65008 exclusive UDP bind/recvfrom，无send/connect/listen/accept；query-only held game身份/父/创建/mapping核验，每包唯一sourceport归属held游戏才time/lenhash，unknown只计数，不留payload/key。TCP仅同PID到127:65008每秒状态（无TCP listener），600秒/4096归属包上限，finally关socket/句柄、controller给5秒flush再精确清子进程。**实际尚未bind/运行，正式实验先JSON bound+identityready才人工start**。silent bind会改变closed-port ICMP/retry，TCP负样本可漏短connect/RST，不能由超时变化定因果；[copied runtime配置](../reports/runtime-netdriver-config-static.json)虽TcpNetDriver/180，无active driver/实际transport因果证据。

**observer最终exact-hash fixture/增量review已完成，可进入限定诊断，生产运行仍未做。** observer SHA`2d84dce0ffbe0615546d16af2c23f8e68a1dce9c84a5fea395876daa8248d277`、controller`21e95b8e7b465b20b4eb6011898e627a391ff9451af9a5ea7605ef19d2f1da92`，[fixture7](../reports/owned-ds-observer-fixture.json)/[最终review](../reports/owned-ds-observer-independent-review.json)/[preflight](../reports/owned-ds-observer-preflight.json)一致。真实自有Python child/临时端口测归属、unknown只计数、ambiguous拒绝、错父/创建拒绝、noresponse、超时close/rebind/child退出；mapping synthetic与额外owner row合成注入明确限制，非native游戏流量。PS7 Parse/ValidateOnly/当前runtime0/65008空，receive_window抽取后生产仍fixed65008/exactTGame、无绕验CLI，receive_started_utc对齐ZONE。正式实验先JSON bound+identityready/noerror，当前未65008bind/未GUI，下一root明确调度后再运行。

[22:20:50部署](../reports/host-ui-candidate-deployment.json)/[22:22:32启动](../reports/admin-host-ui-uac-launch.json)hash0baba…64627c，[组件](../core/reports/host-ui-candidate-verification.json)/[review](../reports/host-ui-candidate-independent-review.json)仅证明两guard36B/1024+ASTCFG/context/其余同f3fd。sharedUI/重复StartMatch幂等未证，非产品remote安全guard；wrapper持续single-owner scope最终状态/清理/原包save待简报，不能无a213或InMatch就通过。

**有效probe-v3 run220518-913已受控清理，无活动实例。** [重起记录](../reports/admin-zone-probes-v3-uac-relaunch.json)22:05:18 controller8132→entry38240→game36868/窗口1050898 held/mapping核验；原[31856启动](../reports/admin-zone-probes-v3-uac-launch.json)未进engine/无报告、原因未得，不是功能失败。22:06:20 map540 start、26 -229260/-2302/-2390（guard紧前）各一次；**22:09:20 -232=2普通/nonchallenge人物timer分支、21 -233=2 RealCharacter回调晚到**。不能把早期缺失延续为人物未执行，也不能把localfalse单项定根因。

22:09:23统计423d、30失败a213同default0/127.0.0.1:65008；22:10:35 owned7777已释放，仍约65%加载，**无可玩HUD/未观察实际回房，本轮不能抄旧回房**。[简报](../reports/zone-probes-v3-runtime-summary.json)/[raw](../reports/admin-ordinary-20261203-220518-913.json)/[stop](../reports/owned-stop-admin-ordinary-20261203-220518-913.json)确认22:11:37held stop/42finally，383.327s/348样本、独立全空、原save/原包未变。协议简报仅len/hash+必要非敏感字段，不发布完整payload/会话key；晚到180秒/配置180不证明native根因。

下一root已批准**单owner私有hostUI实验**：保现诊断+loader完全不变，仅两个PBP UIguard将NM2/3带入原StartMatch+OnlineRequest_SetInMatch；候选已完整review/部署并22:22:32活动测试，实际功能未验。UIClient为static UIRoot共享对象，不隔离remote，所以仅当前1owner/smoke私有实验，不能称产品remote安全guard，后续多人必须严格host identity/成员endpoint。最小源码/组件/独立review稳定再root调度，不强制loading/不泛全PC/不UIbypass。

f3fd…31a8c的[组件](../core/reports/zone-diagnostics-v3-verification.json)/[独立review](../reports/zone-probes-v3-independent-review.json)/[部署](../reports/zone-probes-v3-deployment.json)已全闭环，Return/padding不可达、-239VM278紧邻guard288/UIClient非None、9scripts1093B/VMjump/四坐标/4096cases，无新功能guard，原包未改；当前guard邻近local0只该次事件，不泛全部PC或扩大guard。PVE功能/加载结果/结束清理未验，勿另起GUI/UAC或热改，不凭标记/7777抢成功。

相较旧probe-v2入口值，本轮-239在Super/setup后的真正guard紧前，**可证此PC该次guard不满足IsLocalPC条件**；仍不能推无LocalPlayer/所有PC或后续值。旧入口false不能推guard的撤回推论只适用于旧包，位置不同要分开记。

probe-v2受控中止历史/真实信号保留：[最终简报](../reports/zone-probes-v2-runtime-summary.json)、[原报告](../reports/admin-ordinary-20261203-214731-539.json)、[精确stop](../reports/owned-stop-admin-ordinary-20261203-214731-539.json)。988781…741b39于21:47:31起，21:48:44room/47 map540 start、52 -229260/-2302/-2390入口PBP；49:13 stop，106.623s/96样本独立全空/原save原包未变。不是无开局/从未运行，**无加载成败/可玩世界/PVE结论**；Return前rootNone潜在VM Result风险未证引擎后果，旧尺寸/真值审阅缺漏保留，由[padding更正](../core/reports/zone-padding-correction.json)关闭。

**旧probe位置限制已在v3关闭**：旧-230/-239在入口VM0/15，Super167..177，实际guard288/IsLocal327，入口Local0不能推guard0/未走。当前只把-239移到Super/setup后VM278、UIClient非None分支紧邻guard；保入口NM/Init正控，不新增功能/泛guard。旧Return前rootNone的执行结构缺漏已用Return先行/不可达padding/完整review关闭，原错误/实测/撤回推论同节点保留，不等待新功能结果才Git。

最新 [v3运行简报](../reports/local-host-v3-runtime-summary.json)、[原报告](../reports/admin-ordinary-20261203-211333-335.json)、[精确stop](../reports/owned-stop-admin-ordinary-20261203-211333-335.json)：Map540/mode260/sub4097，21:14:49真实start；21:17:52统计423d、21:17:59失败a213与v2 body相同。owned7777仅21:15:52/21:17:22见、21:18:22释放，21:19:15回房，target55108全334样本0。10Warn前缀/native abslog未观测，**不等函数未执行**，实际人物初始化阶段仍不可见。367.601s后held game退出/归属明确/cleanup0，独立进程/TCP/UDP全空，原save/原包未变。

1. 当前完整hostUI失败节点先Git；下一只准备localhost65008 noresponse observer并core独立review，明确绑定/时限/归属/不发包不响应/不系统抓流量/不留payload-key，先区分旧endpoint活动及时间与PBP/晚Char对应。GetDSDirectPing消费原SAP/nativeEcho字符串不等已知transport或7777兼容，180配置非因果证明；无新GUI或功能候选调度，不改timeout/压ping/伪握手ready。
2. 结合原包/v2/v3同图对照，使OnlineDS/PlayerController/GRI/加载阶段可观测。NetMode2不走原本地初始化而走DSPing、loader缺OnlineDS是静态强线索，**未证根因、未修复**；告警不可见不能排除函数执行。
3. 新GUI必须先向root/runtime取得实时调度与唯一实例状态。主机正常进图/持续监听与NetMode有证据后，才进入真实双客户端；非smoke成员/token问题仍独立待解，不能关smoke就宣称多人。

[失败回报链静态补证](../reports/start-failure-watchdog-static.json)：当前UI EndMatch发423d，再在!IsPlayerInMatch时设1秒ConnectDSFailedTimer→ConnectDSFailed→a213/default0，吻合两轮回报顺序；这只是结束/失败报告链，**没定位谁先终止加载**。room timer实际12秒/reason-1与观测不符；GetDSDirectPing仅到native StartPingDS，未找到脚本failure callback。TCPNetDriver配置InitialConnectTimeout180只是候选，实际driver/上游native触发未证，不因此压制ping/关watchdog或断言180秒根因。

旧`ac9f8d57…687d7fe61`[4096场景](../core/reports/zone-diagnostics-verification.json)曾通过，但[独立失败](../reports/zone-probes-v1-review-failure.json)发现EX_Context skip55/31小于完整call56/32，**复制前阻断/从未部署运行**；FinalFunction为opcode1+ref8=9+argsVM，旧按8少1，正控71/71。不能把VM/jump/参数通过当context正确，旧失败保留。

[context更正](../core/reports/zone-context-correction.json)仅修两uint16到56/32，新candidate`988781717e8267795e7bc6d930d9a56f42350abd2fe6c88c45739aab60741b39`，[v2重验](../core/reports/zone-diagnostics-v2-verification.json)加完整AST context跨度与4096cases/VM/jump/精确mask；[独立review](../reports/zone-probes-independent-review.json)已PASS并有[独立脚本](../host/review-zone-diagnostics.py)。真实server0xa017范围`Unsigned(key+240)<=40`仅读item/key/value→log.Printf→return handled，无store/reportLocalMatch；key-260/结算另路不发。全包Virtual/Final helper caller为0、3输入配置无binding，未知native caller仍不能静态排除。新探针已停机部署/活动运行，不宣称标记可见或功能修复。

标记：-229为InitGame既有ModeId/MapId正控，-230为PBP实际NetMode，-239为PBP实际IsLocalPC，-231为ServerLoad QueryInfo失败，-232只CharacterProcessingComplete普通/nonchallenge 0.1秒timer分支，-233为RealCharacterProcessingComplete。**缺-232不等该函数未执行**；若正控可见而新stage缺失，site/helper仍需调查，不直接判代码没跑。key范围[-240,-200]的真实no-store服务端路径/日志链路待runtime最终证据，标记运行可见性未验。候选/回滚仅sandbox/zone-probes-v1，不空起窗口，明确review/计划后才人工一轮。

## 当前物理状态与回滚

- 运行壳：`sandbox/host-pve-01`。实体overlay当前 **single-owner-host-ui-v1**，hash`0baba026a48c8af157dd02ad2978dc2012fe8f82597bba79bec2439b0a64627c`，22:22:32活动运行不可替换；回滚为sandbox/zone-probes-v3的f3fd…31a8c，替换只停机。禁止回退部署旧ac9f/9887探针。
- 原包hash `3cb93b6907601755cea433a6bc7406e7f5ad64d89353f355f38dfc93ffaf748b`，位于原安装 `E:\夸克\NZ2026\本体\NZ26`；从未用实验覆盖原包/个人save。工作区`CookedPC`指向物理overlay，原源junction保留`CookedPC.source-link`，其他素材仍只读联接。
- [overlay脚本](../host/prepare-cooked-overlay.ps1)仅在停机下操作精确工作区junction；Restore只移除junction本身/还原source-link，**禁止递归删除或写穿资源目标**。脚本Prepare默认v2，是历史准备入口，当前v3部署以[专门部署记录](../reports/local-host-v3-deployment.json)为准，勿为查状态重跑Prepare。
- 测试账号`COOP26_baseline`当前隔离UIN100001；preflight历史100003不可硬编码复用。workspace `player_level`曾插入一行level100/exp9574910作成熟进度对照，备份仅sandbox，[工具](../host/set-test-account-level.py)/[记录](../reports/mature-level-comparison.json)可精确恢复。本轮越过练习门槛，不证明等级是唯一原因；原个人档案未改，不让用户刷练习。
- 服务端SourceCatalog只读原Client资产，entry仍工作区v3，DB/config/log仍工作区；**仅Ordinary/smoke=true，native allocator禁用**。ROLE/ZONE/GM为55105/55106/55180，目标实验UDP55108；smoke广告65008不是真实DS就绪。监听过7777必须按真实PID/时间记，不能只盯55108，也不能凭占口通过。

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

用户已授权`git@github.com:diaoleilaomohai/nz2026-multiplayer.git`正常commit/push。作者`Codex <codex@openai.com>`仅仓库本地配置；SSH严格hostkey，不读私钥/关闭验证/force push。最新已push并SSH复核为`39c633af61402a3de1a22149e602fa50a816c81e`（v3完整失败，9files/144932B），前一`63d199d`是v3源码/验证，`1b0bec8`为原包成功对照，旧错误均保留。后续以实际git log及远端复核为准，暂存不等上传。

仅纳明确allowlist源码/文档/精简证据；不纳sandbox、原包/115MB候选/回滚、DB/save、deps/wheel、54MB解包、截图/完整日志/个人全局AGENTS。ignore已核查不替代实际暂存/敏感/大小审查。不要为每个文字改动单独commit，按实质节点提交。[工程规则](development.md)。

在已核实PS7中，以下只读命令可核当前接力，不启动游戏：

```powershell
& 'C:\Program Files\Git\bin\git.exe' status --short
& 'C:\Program Files\Git\bin\git.exe' log -3 --oneline
Get-Content -LiteralPath 'D:\work\nz2026-multiplayer\reports\local-host-v3-runtime-summary.json' -Raw
```

`host/admin-baseline.ps1`、overlay Prepare/Restore、DB apply/restore都会产生实际作用；本页不调度重跑。先与实时负责人确认稳定版本/唯一实例及root计划。失败原报告不能改成功，新增更正再更新本页/AGENTS/矩阵。
