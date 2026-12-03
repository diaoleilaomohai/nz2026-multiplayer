# 接力入口：COOP26

更新：2026-12-03（Asia/Shanghai）。Project ID `nz2026-multiplayer`，代号 `COOP26`；工作目录 `D:\work\nz2026-multiplayer`，文档 `<projectId>/docs`。先读此页与根 [AGENTS.md](../AGENTS.md)，无需回看全部聊天。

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

该轮真实大厅可见，但“自建房间/单机训练”定点点击工具返回无错、画面未转换；输入投递未证实，不能判PVE按钮或F8不可用。[CUA静态复核](../reports/cua-input-review.json)未见明显坐标/遮挡错误，但缺foreground/DPI/送达确认，未证明UIPI根因。所读computer-use指导明确要求同回合不混用直接PowerShell UI Automation，仅用支持的Computer Use JS API；不写自造Win32/UIA替代来绕过限制。先由root/相关agent确定支持的输入投递最小区分实验，不重复被拒绝的采样、不盲按/猜argv。没有当前活动实例；再次启动前先向runtime取实时状态，避免重复GUI/UAC。

**不能自行重复启动或弹UAC**；先向host取得实时状态。下面命令是已完成的可复现实验，不是要求下一agent立即重跑。

当前实验脚本是 [host/admin-baseline.ps1](../host/admin-baseline.ps1)，在已经取得的管理员PS7上下文中的命令为：

```powershell
& 'D:\work\nz2026-multiplayer\host\admin-baseline.ps1' -Mode NativeWorld -Seconds 180
```

查看不运行的计划可加 `-DryRun`；现有[Native计划](../reports/admin-native-dryrun.json)已落盘。**这只是直接原生世界探测，不是两个玩家加入的真实房间。** 脚本没有自动请求提权；正常RunAs由root协调。不要将另起第二次进程作为进度检查。

## 下一验收顺序与常见误判

1. 300秒image/UI轮已清理闭环：先与runtime/core会诊支持的输入投递方式和正常PVE进图路径，明确一次最小实验与负责人。工具无错不等于输入送达；未见Console前不执行open，Win32=5不重复读或绕保护。继续核对目标世界/NetMode、UDP55108归属与地图完成，同轮结束核验精确清理/原save。此前server/listen/F8/采样均已完成，不因旧命令仍在文档而重跑。
2. 真实房间链路：两个不同身份create/join/ready/start，双方收到同一DS endpoint，再完成真实UE3连接。[核心接口与限制](../core/README.md)、[房间TDR静态表](../core/reports/room-tdr.json)可用；`memory_bytes`不是wire偏移，认证/加密封包不能假定已恢复。
3. 两端共同观察玩家、敌人、伤害/生命、死亡/复活、波次/目标、结算，随后跨LAN/Radmin再测。验收逐项在[矩阵](validation.md)记录，最后再扩PVE/PVP与人数。

原缺失helper的CLI已兼容，但原脚本未知的进程内Exec/初始化/解码配套仍缺。现实现是标准UE3命令/现有入口桥接，不能声称完整恢复。Go分配器约55秒超时，首次shader加载可能超时，不能靠降低判据通过。

**截至此页更新，没有native DS成功、双客户端同局或AI/伤害/进度同步成功证据。** TCP可达、进程存活、UDP占口、单机地图和伪ready都不能当多人就绪。历史Launch.log可能加密，未见明文表示可观测性不足，不单独证明引擎不存在；也不能因此只靠占口宣告就绪。

全部任务与负责人见 [taskboard.md](taskboard.md)。新证据先保留原始报告，再更新本页与AGENTS，避免未来会话沿用已撤销结论。

## Git与治理接力

用户已授权推送上述远端，当前project_docs_v2独占index/commit/push。作者`Codex <codex@openai.com>`使用仓库本地配置。首快照`ca22cc6`与[续快照31fc13d](https://github.com/diaoleilaomohai/nz2026-multiplayer/commit/31fc13d46f9918b905119aad89d601da5e0ec87a)均已push并SSH远端复核；续快照22文件/155829B，包含Listen/F8闭环及image组件。最新image/UI运行节点纳稳定host集成与必要精简报告，实际哈希/push结果以git log及SSH远端复核确认，不把暂存当已上传。

仅提交源码、项目文档和必要精简证据；不纳入sandbox/资产/存档/依赖/复制或构建EXE/个人全局指令。文档有稳定快照窗口，暂存前与project_docs协同。用户全局开发偏好已在本机用户.codex/AGENTS维护，不入仓库；工程规范见[development.md](development.md)。后续新事项先由模型评估Git价值，成熟工程实践/必要测试review/可靠回滚推进；默认用户不会编码，agents负责执行，遇阻先开相关agent技术讨论，不把困难甩给用户。
