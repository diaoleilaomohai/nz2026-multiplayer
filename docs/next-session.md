# 接力入口：COOP26

更新：2026-12-03（Asia/Shanghai）。Project ID `nz2026-multiplayer`，代号 `COOP26`，独立仓库 `D:\work\nz2026-multiplayer`。先读本页和根 [AGENTS.md](../AGENTS.md)，历史完整事实/失败与更正在 [证据矩阵](validation.md)、[看板](taskboard.md)、[决策](decisions.md)，无需回看聊天。

## 当前结论与下一动作

**最新65008 observer实测阴性且清理闭环。** [简报](../reports/owned-ds-observer-runtime-summary.json)/[raw](../reports/admin-ordinary-20261203-225237-535.json)/[stop](../reports/owned-stop-admin-ordinary-20261203-225237-535.json)：controller4832→entry28432→held game43892，observer41760；identity/bound/noerror于22:52:40.731起，比22:53:47 Map540 start早66.269秒。覆盖358.813秒，UDP归属0/unknown0、同PID remote127:65008 TCP采样[]。22:56:47 -232/-233均2（start后180秒）→50统计423d（183秒），7777临时后释放、无a213；22:57:46仅结算“获取结算数据失败/未通关”，无playHUD/未观察回房。22:58:39heldstop，observer自然exit0/socket与handle关闭，controller365.962秒/331样本，22:59:01独立所有进程/TCP/观察UDP全0、65008独占重绑立关、原save/包hash不变。只排除本次IPv4端点窗口内的UDP到达，不泛全网阴性；TCP每秒采样可漏短尝试，native根因未证。

observer source SHA`2d84dce0ffbe0615546d16af2c23f8e68a1dce9c84a5fea395876daa8248d277`、controller`21e95b8e7b465b20b4eb6011898e627a391ff9451af9a5ea7605ef19d2f1da92`。[fixture7](../reports/owned-ds-observer-fixture.json)/[独立review](../reports/owned-ds-observer-independent-review.json)/[preflight](../reports/owned-ds-observer-preflight.json)同hash通过，仅组件。真自有Python child/临时UDP验证归属、unknown只计数/ambiguous拒绝/noresponse/timeout释放；mapping synthetic、额外owner row为合成注入，未作native流量或生产65008验收。正式固定127:65008 UDP exclusive/noresponse/exact隔离TGame，query-only held身份，每包唯一sourceport归属held游戏才留time/port/lenhash，无payload/key；TCP仅同PID remote127:65008每秒状态；600秒/4096包、finally flush/持句柄精确清理。silentbind改变closed-port ICMP/retry、TCP阴性可漏短connect/RST，不当DS/ready或因果证明。

**前一hostUI轮已完整失败/清理。** [简报](../reports/host-ui-runtime-summary.json)/[raw](../reports/admin-ordinary-20261203-222232-697.json)/[stop](../reports/owned-stop-admin-ordinary-20261203-222232-697.json)：22:23:38 map540 start、43正控260/NM2/guardLocal0，22:26:38 -232/-233均2→41统计423d/52markhalo；无a213越过190s，却7777于27:16释放、47回Map540普通房，无HUD/任务计时。395.188s/357样本，22:29:03heldstop/08finally/23独立全空，strict1owner/1start持续、原save原包不变。只改变失败呈现，底层约180秒回退未解；sharedUI/重复StartMatch幂等及产品host身份未证。

[有效probe-v3实测](../reports/zone-probes-v3-runtime-summary.json)已证22:06:26 NM2/guard紧前此PC Local0，22:09:20普通timer、21 RealCharacter晚回调执行；23统计/30a213、7777释放仍65%loading，无HUD/未观察回房。383.327s/348样本完整清理，首次31856未进engine原因未得。不能再推人物未执行/所有PC不local/localfalse唯一根因。旧probe-v2入口false在Super前不能推guard值；旧context错误与Return-padding风险、修正及真实信号均保留于[矩阵E48–E54](validation.md)，不要抹旧失败或回退旧探针。

[原包同图普通房间对照](../reports/original-room-control-runtime-summary.json)真正进入Map540/Mode260/Sub4097普通PVE世界/HUD/下水道任务，计时28:42→26:55，非练习；319.788s精确清理/独立无残留/原save原包不变。listen v2/v3仍加载失败（矩阵E41/E46），目录WalkDir不follow junction造成的旧falsemissing已更正（E40）；不可再当素材缺失。尚无原生DS、双客户端同局、共享AI/伤害/死亡/进度成功。

1. **timeout单变量诊断23:08已启动，实际时序/清理/恢复待证。** [启动](../reports/admin-timeout-probe-uac-launch.json)23:08:12/controller31580、Ordinary600/SourceCatalog/strict1owner/observer off，`RuntimeVerified=false`。[配置层9文件](../core/reports/timeout-config-layer-static.json)/[独立review](../reports/timeout-probe-independent-review.json)/[preflight](../reports/timeout-probe-preflight.json)已完成：23:05:23仅物理workspace BaseEngine `[IpDrv.TcpNetDriver]` line403 InitialConnectTimeout180→15，SHA`bfe5bed5f94bf52c1b3dbb4dcd4f3ea8ca14fcdaded2f8793b326c6ce6228c86`；[restore](../reports/timeout-probe-restore.json)精确回原`39a3596b…e4750a7`后[reapply](../reports/timeout-probe-apply.json)，DemoRec30/其他行/UTF16BOM、包0baba/endpoint/账号均不变，原源config/包不变。wrapper `TimeoutCausalityProbe`要求strict1owner、observer off、exact config/package。主要比较同observer off的22:22 hostUI180秒基线，22:52 observer-on只旁证；人物/统计/7777释放约提前165秒支持timer依赖，仍非功能修复。若仍180秒，effective config未直读使阴性有歧义，不能排除网络等待；勿热改/另起GUI，结束精确恢复180。
2. core继续[有界nativePing静态证据](../core/reports/pingds-endpoint-static.json)；[copied配置](../reports/runtime-netdriver-config-static.json)中的TcpNetDriver/180并不证明实际transport/active driver或native因果。65008阴性不支持继续盲猜旧endpoint实发或直接改广告端口；不压ping、伪握手/ready或系统抓流量。
3. 每个稳定实测节点由docs形成最小allowlist并正常commit/push/SSH复核，不等下一候选；root只指挥。只有主机真正进图/持续监听/NetMode有证据后，才恢复真实成员/endpoint/token并做双端，不能关smoke即称多人。

[LocalPlayer接口静态补证](../core/reports/local-player-interface-static.json)仅备后续观测：CreatePlayer非exec且会创建额外LocalPlayer，现nativeLocal0不足以盲调或强写Pawn/GRI。当前不改包/decoder/console，继续单变量timeout。

## 当前物理状态与回滚

- 运行壳：`sandbox/host-pve-01`。实体overlay当前 **single-owner-host-ui-v1**，hash`0baba026a48c8af157dd02ad2978dc2012fe8f82597bba79bec2439b0a64627c`；observer轮已清理，23:08 timeout诊断已有启动记录，当前勿替换。回滚为sandbox/zone-probes-v3的f3fd…31a8c，替换仍先向runtime核实停机。禁止回退部署旧ac9f/9887探针。
- workspace `Client/Engine/Config/BaseEngine.ini` 当前为timeout15候选bfe5…6228c86，**不是默认180**；sandbox/timeout-probe-v1保存候选/原backup/manifest，仅[工具](../host/prepare-timeout-probe.py)可exact-state恢复，私候选/backup不入Git。[apply/restore验证](../reports/timeout-probe-preflight.json)不等游戏读取生效；下一运行需`TimeoutCausalityProbe`单owner/observeroff/exact包配置预检，结束恢复180/核原source哈希。
- 原包hash `3cb93b6907601755cea433a6bc7406e7f5ad64d89353f355f38dfc93ffaf748b`，位于原安装 `E:\夸克\NZ2026\本体\NZ26`；从未用实验覆盖原包/个人save。工作区`CookedPC`指向物理overlay，原源junction保留`CookedPC.source-link`，其他素材仍只读联接。
- [overlay脚本](../host/prepare-cooked-overlay.ps1)仅在停机下操作精确工作区junction；Restore只移除junction本身/还原source-link，**禁止递归删除或写穿资源目标**。脚本Prepare默认v2，是历史准备入口，当前hostUI以[专门部署记录](../reports/host-ui-candidate-deployment.json)及本轮启动hash为准，勿为查状态重跑Prepare。
- 测试账号`COOP26_baseline`当前隔离UIN100001；preflight历史100003不可硬编码复用。workspace `player_level`曾插入一行level100/exp9574910作成熟进度对照，备份仅sandbox，[工具](../host/set-test-account-level.py)/[记录](../reports/mature-level-comparison.json)可精确恢复。本轮越过练习门槛，不证明等级是唯一原因；原个人档案未改，不让用户刷练习。
- 服务端SourceCatalog只读原Client资产，entry/hostUI overlay/DB/config/log仍工作区；**仅Ordinary/smoke=true，native allocator禁用**。ROLE/ZONE/GM为55105/55106/55180，目标实验UDP55108；smoke广告65008不是真实DS就绪。监听过7777必须按真实PID/时间记，不能只盯55108，也不能凭占口通过。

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

用户已授权`git@github.com:diaoleilaomohai/nz2026-multiplayer.git`正常commit/push。作者`Codex <codex@openai.com>`仅仓库本地配置；SSH严格hostkey，不读私钥/关闭验证/force push。最新已push并SSH精确复核为`5853c34f0e1a0b21db36ba1c165ddf1501fbe4b4`（observer真实阴性/完整清理，10files/151956B），`120bcaf`为最终源码/fixture/review，`9572687`为hostUI完整失败；旧错误/更正与实测均保留。后续以实际git log及远端复核为准，暂存不等上传。

仅纳明确allowlist源码/文档/精简证据；不纳sandbox、原包/115MB候选/回滚、DB/save、deps/wheel、54MB解包、截图/完整日志/个人全局AGENTS。ignore已核查不替代实际暂存/敏感/大小审查。不要为每个文字改动单独commit，按实质节点提交。[工程规则](development.md)。

在已核实PS7中，以下只读命令可核当前接力，不启动游戏：

```powershell
& 'C:\Program Files\Git\bin\git.exe' status --short
& 'C:\Program Files\Git\bin\git.exe' log -3 --oneline
Get-Content -LiteralPath 'D:\work\nz2026-multiplayer\reports\local-host-v3-runtime-summary.json' -Raw
```

`host/admin-baseline.ps1`、overlay Prepare/Restore、DB apply/restore都会产生实际作用；本页不调度重跑。先与实时负责人确认稳定版本/唯一实例及root计划。失败原报告不能改成功，新增更正再更新本页/AGENTS/矩阵。
