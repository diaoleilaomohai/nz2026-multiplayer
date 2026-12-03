# 任务看板

更新：2026-12-03（Asia/Shanghai）。状态来自原始文件及负责 agent 的汇报。`完成`仅表示本行验收完成，不代表整个联机 Mod 完成。当前接力：host=`pve_runtime_v2`，core=`pve_core_v2`，docs/Git=`project_docs_v2`；历史条目保留原负责人名。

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
| T17 | Git范围审查、阶段提交与推送 / project_docs_v2 | 首快照/续快照已push并远端复核 | [首commit](https://github.com/diaoleilaomohai/nz2026-multiplayer/commit/ca22cc6dc921b146aea1839dbaf3781475f3a59d)，72files/282020B；[续commit31fc13d](https://github.com/diaoleilaomohai/nz2026-multiplayer/commit/31fc13d46f9918b905119aad89d601da5e0ec87a)，22files/155829B，main，Listen/F8/image组件；SSH首次复核超时保留，重试远端HEAD完全相同 | 最新完整image/UI运行节点按稳定allowlist阶段提交；全局个人文件/沙箱/dump/截图绝不入库，独占index | 2026-12-03 |
| T18 | 全局开发偏好与项目治理 / project_docs | 规则合并/核查完成，持续维护 | 项目AGENTS与[development.md](development.md)已入首push；本地全局规则12项覆盖核查全true，9份项目文档链接无失效 | 全局文件与安全本地备份不入库；后续按实质变化节点提交，避免无必要commit | 2026-12-03 |
| T19 | 自有引擎只读image采样 / pve_core_v2工具、pve_runtime_v2运行/review | 真实尝试首读Win32=5拒绝，无dump | [组件7项](../core/reports/image-sampler-verification.json)/[独立review](../reports/image-sampler-independent-review.json)后，host集成经core复审；[真实300秒简报](../reports/image-ui-runtime-summary.json)：身份核验成功，PEB8B读0/sections空，未改保护；236样本UDP0、持句柄清理通过、独立全空/原save未变 | 不重复拒绝采样或绕保护；定位Exec/LoadMap的运行image路线当前未取得字节，改先区分支持的输入与正常PVE进图；不读heap/凭据/存档、不注入写入 | 2026-12-03 |
| T20 | F8控制台/运行时open最小实验 / pve_runtime_v2 | 阴性闭环，未执行open | [运行简报](../reports/console-f8-runtime-summary.json)：真实自有大厅截图已确认，一次F8后及延迟刷新无Console；144样本目标UDP0、持句柄清理通过、独立无残留、原save未变 | 不据阴性判断无Exec，不盲按更多键；转T19一次采样/合法PVE UI观察。静态F8/LocalMap线索仍不证明启动URL被覆盖 | 2026-12-03 |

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
