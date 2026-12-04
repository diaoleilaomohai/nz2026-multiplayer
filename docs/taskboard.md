# 任务看板

**T40已收口，Listen功能补丁冻结。** 房间创建与13秒样本已确认，控制器窗口只覆盖开局后约75秒。第一关房主可操作、任务推进、跨180秒，第二关不同玩家同局共同看到战斗，当前均待验收。

更新：2026-12-04（Asia/Shanghai）。状态来自原始文件及负责 agent 的汇报。`完成`仅表示本行验收完成，不代表整个联机 Mod 完成。当前接力：host=`pve_runtime_v2`，core=`pve_core_v2`，docs/Git=`project_docs_v2`；历史条目保留原负责人名。

| ID | 任务/负责人 | 状态 | 验收与现有证据 | 依赖/下一步 | 更新时间（北京时间） |
| --- | --- | --- | --- | --- | --- |
| T01 | 游戏与引擎侦察 / game_recon | 完成 | NZ26 v105、UE3 Win64、本地 Go 服务；已定位本体与原包约束 | 继续服务原生链路，避免普通包重打包 | 2026-12-03 |
| T02 | 工具链与玩家端 / toolchain_recon | 完成组件验收 | [交付记录](../reports/toolchain-launcher.md)；20 项内置自检、[10 项 CLI 验证](../reports/launcher-cli-verification.json)，PS7 下重构建 | 需随实际 host/core 联调；不含游戏实测 | 2026-12-03 |
| T03 | 隔离主机基础启停 / game_recon | 完成组件验收 | [PS7 重验报告](../reports/host-infrastructure-ps7.json)：独立 Data，ROLE/ZONE/GM 回环监听归属正确，停止无进程/端口残留，原 save 未变 | native 环境与停止链路仍归 T04；此处 native DS 禁用 | 2026-12-03 |
| T04 | host/core 生命周期集成 / game_recon | 进行中 | host 管理工具已存在；独立审阅指出需对齐 helper 环境、stop-file 与外部 Python 清理 | 接入 `NZ_GAME_ROOT`、`NZ_NATIVE_SANDBOX_ROOT`；确认本次 DS/子进程清理 | 2026-12-03 |
| T05 | 缺失 DS helper 兼容实现 / sync_recon | 初版完成，原生验收受阻 | [helper](../core/probe_engine_command.py)、[恢复参数](../core/ds-recovered.json)、[核心汇总](../core/reports/core-status.md)；参数、UDP PID、父进程/句柄清理、就绪判据组件测试通过 | 原 helper 未知进程内 Exec/初始化/日志解码仍缺；依赖 T07 真实引擎；加密日志只记观察限制，不伪造 ready | 2026-12-03 |
| T06 | client-entry 交接恢复 / sync_recon | 交接运行确认，桥接组件完成 | [真实交接](../reports/native-ad34-entry-probe.json)、[核心汇总](../core/reports/core-status.md)；完整反汇编仅存本机`core/client-entry.asm.txt`，不入库；argv/4077B共享映射/resume已证实，`NZ_NATIVE_ENTRY`桥接与真实子PID/句柄清理已实现 | 依赖 T07 恢复普通引擎基线；组件通过不等于对局运行 | 2026-12-03 |
| T07 | AD34 原生 PVE 实例 / pve_runtime_v2 | 目标世界未证实，输入/访问边界待区分 | [server](../reports/native-server-valid-summary.json)151样本、[listen](../reports/native-listen-valid-summary.json)149样本UDP0；最新[image/UI轮](../reports/image-ui-runtime-summary.json)236样本UDP0，首读Win32=5/无dump，PVE点击送达未证实，清理通过 | root/core/runtime会诊支持的输入投递及正常进图最小实验；不盲猜argv、不重复拒绝采样，未调度前不另起GUI | 2026-12-03 |
| T08 | 真实角色/房间链路 / sync_recon | 静态结构已恢复，运行链路待验 | [room-tdr.json](../core/reports/room-tdr.json)、[核心接口](../core/README.md)：create/join/ready/start、GameServerInfo、成员字段；`memory_bytes`不是线缆偏移 | 恢复最短真实注册、角色、创建/加入与同一 DS 路由；不能靠结构表假定认证/加密封包已实现 | 2026-12-03 |
| T09 | 两个客户端同一 PVE / game_recon + sync_recon | 未开始 | 无双客户端证据 | 依赖 T07/T08；准备两个不同身份的隔离客户端 | 2026-12-03 |
| T10 | AI/伤害/死亡/进度一致性 / game_recon + sync_recon | 未开始 | 尚未验证 | 依赖 T09；按 [验收表](validation.md)逐项记录 | 2026-12-03 |
| T11 | 多模式与更多玩家 / game_recon | 排队 | AD34 是首个候选，PVP/其他 PVE 未验证 | 首条 PVE 完成后扩展；容量不能由 URL 推断 | 2026-12-03 |
| T12 | VMware 资源盘点 / game_recon | 完成只读盘点 | `D:\VM` 为 VMware 26 工具目录；存在运行中 Windows Server 2019 VM | 未启动/重置/改 guest；新双端方案需具体化 | 2026-12-03 |
| T13 | 项目记忆、计划与证据 / project_docs | 持续维护 | 根 README/AGENTS 与 docs 已建立 | 接收关键结果后更新状态、证据和继续工作入口 | 2026-12-03 |
| T14 | 用户正常启动基线信息 / root 协调、project_docs 核查 | 信息核对完成 | 用户指向的 `E:\夸克\NZ2026\安装说明.txt` 已全文读取：管理员启动 GM → 使用原有单机存档 → 启动游戏；[来源梳理](known-startup.md) | T07 普通权限实验未复现原说明；管理员隔离对照由 root 协调 | 2026-12-03 |
| T15 | 管理员隔离普通基准 / game_recon 执行、root 协调 | 引擎/大厅协议已恢复；画面未直接验收 | [更正汇总](../reports/admin-ordinary-corrected-summary.json)：真实ZONE查询/原save未变/资源写入0；原清理误报已由T16后续清理闭环 | 原报告保留不改；本次UIN100001与preflight100003分开记录 | 2026-12-03 |
| T16 | 提权游戏残留清理与核验修复 / game_recon、root 协调 | 本轮真实生命周期验收通过 | [有效Native汇总](../reports/native-server-valid-summary.json)：game_exit_verified=true、ownership_unresolved=false、无清理错误；独立游戏/入口/TCP/UDP0、原save未变；Ordinary旧误报仍保留 | 后续运行继续持句柄/身份核验，未知状态不能报0 | 2026-12-03 |
| T17 | Git范围审查、阶段提交与推送 / project_docs_v2 | 稳定节点均push/远端精确复核，最新73a1010 | [73a1010](https://github.com/diaoleilaomohai/nz2026-multiplayer/commit/73a1010644dbd61b33cb59ba86547c81d7959255)为selector/local实测/全清，11files/194252B，SSH push+HTTPS精确refs复核；23b560b为ARM准备/启动，3b55536为watchdog/arm静态；旧错/更正/原包对照均保留，每次实际allowlist/敏感/大小/链接检查 | 收下一角色处理窄候选稳定节点；全局个人文件/包/回滚/DB/沙箱/dump/截图不入库，独占index，不等下一候选才提交稳定证据 | 2026-12-03 |
| T18 | 全局开发偏好与项目治理 / project_docs | 规则合并/核查完成，持续维护 | 项目AGENTS与[development.md](development.md)已入首push；本地全局规则12项覆盖核查全true，9份项目文档链接无失效 | 全局文件与安全本地备份不入库；后续按实质变化节点提交，避免无必要commit | 2026-12-03 |
| T19 | 自有引擎只读image采样 / pve_core_v2工具、pve_runtime_v2运行/review | 真实尝试首读Win32=5拒绝，无dump | [组件7项](../core/reports/image-sampler-verification.json)/[独立review](../reports/image-sampler-independent-review.json)后，host集成经core复审；[真实300秒简报](../reports/image-ui-runtime-summary.json)：身份核验成功，PEB8B读0/sections空，未改保护；236样本UDP0、持句柄清理通过、独立全空/原save未变 | 不重复拒绝采样或绕保护；定位Exec/LoadMap的运行image路线当前未取得字节，改先区分支持的输入与正常PVE进图；不读heap/凭据/存档、不注入写入 | 2026-12-03 |
| T20 | F8控制台/运行时open最小实验 / pve_runtime_v2 | 阴性闭环，未执行open | [运行简报](../reports/console-f8-runtime-summary.json)：真实自有大厅截图已确认，一次F8后及延迟刷新无Console；144样本目标UDP0、持句柄清理通过、独立无残留、原save未变 | 不据阴性判断无Exec，不盲按更多键；转T19一次采样/合法PVE UI观察。静态F8/LocalMap线索仍不证明启动URL被覆盖 | 2026-12-03 |
| T21 | GM HTTP房间入口只读核查 / pve_runtime_v2 | 静态核查完成，无受支持room/start入口 | [25路由及控制流](../reports/gm-room-api-evidence.json)、[脚本](../host/inspect-gm-room-api.py)：完整4个panel/auth mount未注册room/start；/api/push只走内置BuildPublishPlains/SendApp | 未做运行HTTP测试；不把/api/push当任意包注入。真实开局仍取现有客户端/认证会话，core继续NotifyStartMatch静态研究 | 2026-12-03 |
| T22 | 人工辅助PVE正常进图基线 / pve_runtime_v2运行、root协调 | 练习进图/清理闭环，正常房间未验 | [简报](../reports/human-pve-practice-summary.json)、[原报告](../reports/admin-ordinary-20261203-194837-234.json)：459样本目标UDP0、持句柄退出/归属明确/独立无残留/原save未变；过场/新手HUD/任务可见，精确Map/Mode/Sub/NetMode未核 | 用户自建房间被强制练习，不是正常Notify路径；只做T24隔离成熟进度对照后再验正常房间。7个未分类游戏UDP不当NetDriver，未主动探测 | 2026-12-03 |
| T23 | 双表Notify等长listen候选及InitGame guard / pve_core_v2 | v1中止/更正闭环，v2六项/独立review/停服替换通过 | [core更正](../core/reports/listen-guard-correction.json)保留v1误<2；[host更正](../reports/listen-overlay-v2-correction.json)226.352s清理通过。v2[6项](../core/reports/listen-candidate-v2-verification.json)含真实循环交叉和byte0..255 guard覆盖，[独立review](../reports/listen-v2-independent-review.json)另立，hash2af8…3d96 | 结构/语义组件不替代功能；后续真实房间遇catalog漏项见T25，不热改；旧错报告/包保留审计，包/回滚/DB不入Git | 2026-12-03 |
| T24 | 解除隔离账号强制练习门槛 / pve_runtime_v2 | 本轮已越过练习、正常建房，等级因果未独立证实 | [一行对照](../reports/mature-level-comparison.json)已应用；v2本轮room1 mode260/map540/sub4097并收到Start0xa113。不能据此把level100当唯一原因 | 原save未改/不要求用户刷练习；保留本机备份及精确恢复，后续正常房间进图/listen仍须另验 | 2026-12-03 |
| T25 | v2正常房间/listen功能实验 / pve_runtime_v2、root协调 | 真开局/临时owned7777后回大厅，未就绪；最终清理通过 | [简报](../reports/listen-v2-room-runtime-summary.json)/[raw](../reports/admin-ordinary-20261203-202647-884.json)：room1 mode260/map540/sub4097→realStart1 smoke/local参数→约40%加载；7777于31:52/33:02见、34:38释放、35:56回大厅；545样本55108=0 | 605.893s精确held退出/归属明确/独立game/entry/server/controller/TCP/7777/55108/65008空、原save/原包未变。不判地图完成/NetMode/双端；下一只读加载/PostLogin并准备原包同图单变量对照，尚未调度 | 2026-12-03 |
| T26 | 同Map540原包房间对照 / pve_runtime_v2、root协调 | 正常普通PVE进图/HUD/计时与清理通过 | [简报](../reports/original-room-control-runtime-summary.json)/[raw](../reports/admin-ordinary-20261203-204953-200.json)/[stop](../reports/owned-stop-admin-ordinary-20261203-204953-200.json)：20:51:02room→05start，52:48场景/人物HUD/下水道任务/28:42→54:36计时26:55；无7777，9989/动态仅记录 | 319.788s受控提前清理/288样本/独立全空/原save原包不变；同图原包可进、v2 listen失败，将回归收窄候选路径，精确原因未证。非练习、非双端/伤害共享AI通过 | 2026-12-03 |
| T27 | 最小host-only初始化适配+诊断 / pve_core_v2实现、pve_runtime_v2review/运行 | v3仍加载失败，完整清理通过；10Warn不可见 | [最终简报](../reports/local-host-v3-runtime-summary.json)/[raw](../reports/admin-ordinary-20261203-211333-335.json)/[stop](../reports/owned-stop-admin-ordinary-20261203-211333-335.json)：Map540真实start→40%→423d/a213同v2→临时7777释放→回房；334样本target55108=0 | 367.601s held exit/独立进程TCPUDP空/原save原包不变；窄guard未解加载，Warn不可见非函数未执行。先补真实初始化可观测性，不泛guard/不标修复，未双端 | 2026-12-03 |
| T28 | 多人真实成员/endpoint/token路径 / pve_core_v2 + pve_runtime_v2 | 静态阻塞已明确，运行未验 | [分配/封包证据](../reports/multiplayer-room-allocation-static.json)：非smoke仍ZNStartMatch Count1/单成员、builder随机DSKey与allocator token关系未证；关闭smoke不等多人 | 后续窄恢复完整ABI/成员迭代/广播、共享owner listen endpoint/token及peer connect，保留ready/生命周期；当前无重写server或盲改port/key计划，依赖host可运行 | 2026-12-03 |
| T29 | authenticated ZONE numeric初始化诊断 / pve_core_v2方案、pve_runtime_v2独立review | 有效v3阶段观测通过/功能仍start失败，清理闭环 | [简报](../reports/zone-probes-v3-runtime-summary.json)/[raw](../reports/admin-ordinary-20261203-220518-913.json)/[stop](../reports/owned-stop-admin-ordinary-20261203-220518-913.json)：22:06:26正控260/NM2/guardLocal0，22:09:20 -2322/21 -2332晚到→23统计/30失败；7777释放仍65%loading无HUD/未回房 | 383.327s/348样本独立全空/原save原包不变；人物执行已证/不推localfalse唯一根因。首次31856未进engine非功能失败，probe无功能修复，下一T30窄适配候选，勿另起GUI | 2026-12-03 |
| T30 | 单owner私有host UI开局实验 / pve_core_v2 + pve_runtime_v2 | 无a213仍回退/无HUD，395.188s精确清理通过 | [简报](../reports/host-ui-runtime-summary.json)/[raw](../reports/admin-ordinary-20261203-222232-697.json)/[stop](../reports/owned-stop-admin-ordinary-20261203-222232-697.json)：22:26:38char232/2332晚到→统计，无a213却7777释放/27:47回Map540普通房，无HUD/计时；357样本strict1owner1start | 22:29:03heldstop/08finally/23独立全空/原save原包不变，UI只改失败呈现非人物/联机修复。下一T31窄observer方案，无新GUI/功能候选，sharedUI产品身份仍未解 | 2026-12-03 |
| T31 | localhost65008只收observer / pve_runtime_v2实现、pve_core_v2review | 实测端点阴性/无PVE，365.962s精确清理闭环 | [简报](../reports/owned-ds-observer-runtime-summary.json)/[raw](../reports/admin-ordinary-20261203-225237-535.json)/[stop](../reports/owned-stop-admin-ordinary-20261203-225237-535.json)：identity/bound提前start66.269s，覆盖358.813s UDP归属0/unknown0/TCP[]，180s人物/183s统计、仅失败结算/无HUD，331samples | 22:58:39heldstop/observer自然exit0、22:59:01独立进程TCPUDP空/65008可重绑/原hash不变。阴性限端点窗口，bind改ICMP/TCP漏短尝试限制保留；非DS/ready，下一T32诊断 | 2026-12-03 |
| T32 | 隔离InitialConnectTimeout单变量时间诊断 / pve_core_v2配置层review、pve_runtime_v2执行 | 实际仍180s/偏移0，无PVE，完整清理及恢复180 | [简报](../reports/timeout-probe-runtime-summary.json)/[raw](../reports/admin-ordinary-20261203-230813-031.json)/[恢复](../reports/timeout-probe-postrun-restore.json)：23:09:32start→180s人物/182s统计→7777释放/失败结算，无HUD；356.556s/324samples，23:14:29独立全空/原hash不变 | 15未保留默认；effective值未直读，阴性不证明driver或排除其他timer，不继续猜改timeout。下一T33只读对象状态方案 | 2026-12-03 |
| T33 | 两时点同PC只读对象状态观测 / pve_core_v2实现、pve_runtime_v2独立review | 实际early身份0/late LocalPlayer有而Pawn位0，功能仍失败，清理完整 | [简报](../reports/object-state-runtime-summary.json)/[raw](../reports/admin-ordinary-20261203-232924-977.json)/[stop](../reports/owned-stop-admin-ordinary-20261203-232924-977.json)：earlyUIN0/ID0=24不可关联，lateUIN100001/ID257=27，180s人物/183s统计/回大厅无HUD；352.36s/319样本，23:35:53独立全空/原hash未变 | bit5零含cast失败不认实际字段false、bit6在true写前预期，早晚不可强同PC；下一T34静态Pawn生命周期，无新GUI | 2026-12-03 |
| T34 | GRI角色处理watchdog/FirstPersonArmMesh生命周期 / pve_core_v2 + pve_runtime_v2 | 静态链/typed默认180确认，未证本轮分支命中 | [core证据](../core/reports/character-processing-watchdog-static.json)完整11tags/6819B证Max180、缺臂等待→1sForceReturnRoom；[独立arm证据](../reports/first-person-arm-fallback-static.json)NM0&&sameLocalPRI动态加载缺口、setter不先要求Pawn | 静态解释非已证根因，下一T35窄fallback许可；不动watchdog/两cache-ready/菜单shortcut，不强资源/Loading/Restart/造PC | 2026-12-03 |
| T35 | 同LocalPRI缺臂资源fallback NM2许可 / pve_core_v2实现、pve_runtime_v2独立review | 实测仍180秒/27无Pawn位、无HUD，跨日全清 | [简报](../reports/arm-fallback-runtime-summary.json)/[raw](../reports/admin-ordinary-20261203-235609-490.json)/[postrun](../reports/arm-fallback-postrun.json)：12-03 23:57:27start→12-04 00:00:27人物UIN100001/NM2/ID257mask27→30统计，7777释放；428.325s/388samples、00:03:48独立全空/原hash不变 | 实际fallback reach未观测，不判DynamicLoad本身失败；下一T36前置门槛/PRI数据只读会诊，不逐guard盲加/空轮，不新GUI | 2026-12-04 |
| T36 | 前置native readiness/PRI-owner reach诊断 / pve_core_v2实现、pve_runtime_v2独立review | 实际同PID257早1→晚3、仍180秒失败，完整清理 | [简报](../reports/preload-gates-runtime-summary.json)/[postrun](../reports/preload-gates-postrun.json)：08:40:57start→13s PID257ready1/cache0→180s同257两真/183s统计，7777释放/失败结算无HUD；473.865s/428样本，08:46:03独立全空/原hash不变、ZONE55206 | cache最终真，首次转真/与watchdog先后/PCC-ARMhit未知，不说一直false/绕gate；下一T37最小有信息且真实修复可能方案，未新GUI | 2026-12-04 |
| T37 | 原Standalone material-processing同PRI listen适配 / pve_core_v2实现、pve_runtime_v2独立review | 实际仍gate1→3/180秒失败回房，无HUD，完整清理 | [简报](../reports/local-material-runtime-summary.json)/[postrun](../reports/local-material-postrun.json)：09:09:13start→11s PID257gate1→180s同257gate3/183s统计→09:14:45回Map540房间，无HUD；474.116s/428samples，09:16:20独立全空/原hash不变 | actualselector/PCC/nativehit未证，不声称资源调用已执行/判native失败；下一T38类选择/继承/双表，同名override只读，不叠guard/GUI | 2026-12-04 |
| T38 | Map540 GameInfo/GRI选择与PCC override/双表activebody / pve_core_v2 + pve_runtime_v2 | AD43配置/CDO链+有界script override阴性完成 | [AD43独立证据](../reports/ad43-game-gri-class-static.json)给8super/6CDOtags；[core完整表](../core/reports/character-dispatch-static.json)PVE首表与相关GRI函数/全同名无PCC/Start/Begin/Tick/SendCharacter override | 阴性仅script层，config/CDO不代inprocclass。下一T39实际selector/queue/localPRI/timer状态，不叠功能guard或新GUI | 2026-12-04 |
| T39 | 既有helper实际ByPRI选择/sameLocalPRI有限诊断 / pve_core_v2 + pve_runtime_v2 | 早晚同PID257 selector/local3仍失败，完整清理 | [简报](../reports/character-route-runtime-summary.json)/[postrun](../reports/character-route-postrun.json)：10:07:33start/44postBegin3→180-181s人物/同2573→184s统计/7777释放/失败结算noHUD；388.046s/349samples，10:14:06独立全空/原hash | 仅排采样许可false不证PCCbody/material/native/Begin尾，authUID替代不实施。下一T40单Show queue0/timer1二位，未部署/GUI，勿混旧schema | 2026-12-04 |
| T40 | 同位置队列与PCC定时器诊断 / core_sol、runtime_sol | 已运行并清理，观察窗口不足 | Map540已建房开局，13秒PlayerID257的-239为3，队列非空且定时器已注册。最后采样为开局后74.693秒。 [运行摘要](../reports/character-scheduler-runtime-summary.json) | 晚期采样与PVE验收未完成，冻结Listen功能补丁 | 2026-12-04 |
| T41 | 双人大厅 / runtime_sol | 离线准备，待真双端 | launcher离线20项通过 | 两台Windows、匹配隔离副本、两个账号及同一隔离smoke主机。核同房名单、两UIN及离开重进传播，截止开局前 | 2026-12-04 |
| T42 | 房主加载差分 / core_sol | 日志对比完成一轮，断点待证 | 原包+103.788秒已有HUD并见AD43 AI资源告警，T39/T40未见同类日志 | 查可归属Pawn/Notify/Restart或更早事件，T40晚期无样本 | 2026-12-04 |
| T43 | 原包与Listen共用房主加载诊断 / core_sol实现、runtime_sol独审及独占部署、docs_sol管理Git | 数字方案双PASS，原版3353已隔离部署，待原版阳性 | 先验原版可玩及诊断送达，再比较Notify、条件、Restart和Pawn，可靠性不足时结束本轮人工开房 | 独审通过后才部署，主会话调度验收 | 2026-12-04 |

## 当前关键路径

`隔离客户端普通启动基线 → T06 入口/生命周期集成 → T07 原生地图/监听 → T08 同一房间路由 → T09 双客户端 → T10 共同战斗 → T11 扩展`。

## 状态日志

| 顺序 | 日期 | 事件 |
| --- | --- | --- |
| S01 | 2026-12-03 | 用户要求主代理只指挥，由 subagent 制作多人 Mod |
| S02 | 2026-12-03 | 范围明确为 LAN/虚拟 LAN；由 PVP 补充为 PVP/PVE，再将 PVE 设为第一优先 |
| S03 | 2026-12-03 | 确认本体和原生服务能力；定位缺失 DS helper |
| S04 | 2026-12-03 | 玩家端组件检查完成；隔离基础服务起停成功 |
| S05 | 2026-12-03 | AD34 裸原生启动两轮失败；转向 client-entry 共享映射交接 |
| S06 | 2026-12-03 | 用户要求专职文档、项目记忆与任务看板，并禁止调度 PS5；COOP26 文档建立 |
| S07 | 2026-12-03 | 真实 client-entry 交接确认，但补齐依赖后 server/normal 均早退；阻塞归类为隔离普通启动基线，暂不判断原生 server 不受支持 |
| S08 | 2026-12-03 | 用户指向安装说明；完整只读确认要求管理员运行 GM 并使用原有单机存档。已同步两位开发 agent，未执行原说明程序 |
| S09 | 2026-12-03 | PS7 基础 host 重验通过（18:30 +08:00）；管理员隔离脚本完成 DryRun/非管理员拒绝，独立审阅修复中，未触发 UAC |
| S10 | 2026-12-03 | 专用隔离账号 COOP26_baseline 注册成功（UIN100003）；管理员脚本首轮审阅项已修、preflight通过，待复审与实际Windows确认；没有启动游戏 |
| S11 | 2026-12-03 | 四项独立审阅闭环；主代理说明UAC并调度一次180秒Ordinary隔离基准，实际运行结果待返回，不预先标成功 |
| S12 | 2026-12-03 | 首次RunAs因不存在的标准PS7路径立即失败，未弹UAC/未启动；查明真实Store PS7路径，root调度修正一次，保留首次失败报告 |
| S13 | 2026-12-03 | 修正真实Store PS7后RunAs确实启动；TGame出现shader/引擎初始化，仍待ROLE/大厅与清理验收；房间TDR仅静态恢复 |
| S14 | 2026-12-03 | 普通引擎/大厅协议已恢复；独立复查发现TGame36588残留，原清理报告误报。暂停native，优先有归属核验的管理员短清理和更正报告 |
| S15 | 2026-12-03 | 正常管理员短清理核验后仅终止本次36588，独立复查游戏/入口/监听均0；生命周期持句柄修复待复审，随后再调native |
| S16 | 2026-12-03 | root调度快速复审后一次180秒管理员NativeWorld AD34回环实验，独立日志并同权限持句柄清理，实际结果待返回 |
| S17 | 2026-12-03 | Native首轮因控制器空日志竞态抛错中断，无有效样本；独立复查无残留，修竞态/复审后获授权重跑一次，不据此判断server能力 |
| S18 | 2026-12-03 | 修复/复审后有效Native重跑185643-803正在执行，game11912已核验并持句柄、shader初始化，尚无UDP，最终结论待报告 |
| S19 | 2026-12-03 | 有效Native完成：151样本目标UDP0、目标世界未观测，实际游戏/入口/端口清理通过。用户授权Git推送并细化全局开发规范，文档合并/快照准备中 |
| S20 | 2026-12-03 | 首Git快照ca22cc6已推送并远端复核；用户将后续Git/文档交project_docs，sync回核心。listen受控替代149样本目标UDP0、清理通过，转专家会诊runtime Exec/普通进图 |
| S21 | 2026-12-03 | 会诊选择自有隔离引擎只读可执行image采样作为下一最小实验，工具与运行分工明确，原始映像不入Git，不把工具完成当联机完成 |
| S22 | 2026-12-03 | 新配置线索F8/UTConsole/TGEngine/UTFrontEnd确认；root安排更小的真实控制台验证，只有可用才一次open测试，image采样可同轮但不拖延 |
| S23 | 2026-12-03 | 新host/core/docs三位v2接力；F8轮真实大厅确认，一次F8无Console/未执行open，144样本UDP0、清理通过。只读image组件7项通过及独立review无重大阻断，真实采样未验；准备host集成复审后300秒Ordinary/PVE UI观察 |
| S24 | 2026-12-03 | 续快照31fc13d已push并SSH复核。300秒image/UI轮完成：身份核验成功但首PEB8B读取Win32=5/无dump，236样本UDP0、精确清理/独立无残留/原save未变。定点PVE点击无转换，CUA投递未证实，静态复核未证UIPI；停止重复拒绝采样/盲点击，下一输入/正常进图实验待会诊 |
| S25 | 2026-12-03 | 人工600秒进入真实新手练习而非正常房间，459样本目标UDP0/清理通过；成熟测试等级一行对照已应用但门槛待验。双表listen候选5项组件/逐字节独立复现通过，20:09实体overlay准备激活/原包hash不变、旧link保留；候选未运行，不称联网 |
| S26 | 2026-12-03 | v1比较符误标被真实循环交叉推翻，刚起即静态阻断/精确停止，旧错保留；v2<3六项/独立复现通过。真实room1/map540/Start后发现Maps根Junction漏索引，停机分离只读catalog根。80bfb5a已push/远端复核，包/DB不入Git |
| S27 | 2026-12-03 | SourceCatalog轮realStart/客户端local参数→影溯加载约40%→临时ownedUDP7777（31:52/33:02）→34:38释放→35:56回大厅，未地图完成/NetMode。545样本target55108=0、605.893s精确清理/独立全空、原save/原包不变；下一只读加载/PostLogin及原包同图对照待计划，不猜返回确定原因 |
