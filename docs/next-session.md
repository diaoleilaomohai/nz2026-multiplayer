# 接力入口：COOP26

更新：2026-12-03（Asia/Shanghai）。Project ID `nz2026-multiplayer`，代号 `COOP26`；工作目录 `D:\work\nz2026-multiplayer`，文档 `<projectId>/docs`。先读此页与根 [AGENTS.md](../AGENTS.md)，无需回看全部聊天。

## 目标与分工

- 用户要求主代理**只指挥**，技术工作全部由 subagent 执行。
- 为 `E:\夸克\NZ2026\本体\NZ26`（NZ26 v105/UE3 Win64）实现 LAN/Radmin 多人；**PVE 优先**，PVP与更多模式随后，公网后续。
- game_recon：`host/`、`sandbox/`、真实运行与集成；sync_recon：`core/`、原生启动/入口/协议；toolchain_recon：玩家端已交付；project_docs：本页、根记忆与 `docs/`。不要覆盖其他人的实现。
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
4. 修正真实PS7并正常RunAs后，Ordinary隔离客户端确实初始化并产生真实ZONE大厅查询。**普通引擎/大厅协议基线已恢复，画面未直接验收。** [更正汇总](../reports/admin-ordinary-corrected-summary.json)是最新结论；[180秒原报告](../reports/admin-ordinary-20261203-183847-538.json)保留其false标志，不改历史。
5. Ordinary曾漏清受保护TGame36588：`ExecutablePath=null` 导致路径过滤漏清并误报残留0。后来[专门管理员核验清理](../reports/admin-ordinary-owned-game-cleanup.json)确认退出。新脚本持句柄/不可见路径不当0已在有效Native运行检验：退出确认、归属明确/无错误，独立游戏/入口/TCP/UDP0，原save未变；见[最终汇总](../reports/native-server-valid-summary.json)。
6. 专用账号为 `COOP26_baseline`，按当前隔离库解析；preflight历史UIN100003，Ordinary实际UIN100001，不硬编码。隔离Data与原个人存档分开。

## 当前原生实验与命令

首测 `AD34-Capital_340_Main`（配置名“庆典狂澜”）：ModeId **260**、MapId **457**、普通SubModeId **4097**；英雄4099。已由[原配置必要行及哈希](../core/reports/ad34-mode-config.json)确认，不再是猜测；实战支持仍未验证。

首轮管理员NativeWorld运行（`185125-179`）被控制器错误中断：[报告](../reports/admin-nativeworld-20261203-185125-179.json)中samples为空/ownership_unresolved=true，原因是Get-Content空stdout返回null，Regex.Match抛错，finally提前停入口。该退出可能由控制器诱发，**不能判断server能力**。独立复查游戏/入口/TCP/UDP均0、原save未变。

host已抽出 [entry-ownership.ps1](../host/entry-ownership.ps1)，九项[组件检查](../reports/live-read-verification.json)通过并经sync复审。**有效重跑已经完成**：[最终汇总](../reports/native-server-valid-summary.json)、[151样本原始报告](../reports/admin-nativeworld-20261203-185643-803.json)。真实引擎做ZONE大厅查询/Pandora UI，目标UDP55108阳性0，AD34地图完成/listen未观测；控制器含清理约186秒。结论是“目标原生世界未证实”，不是引擎没运行，不泛化server能力。句柄清理通过，独立进程/端口均0，原save未变。

当前无本轮活动实例。下一运行方案由root召集相关agent共享证据、列假设并确定最小区分实验（例如后续若调listen须单变量）；**不能自行重复启动或弹UAC**。先向host取得实时状态。下面命令是已完成的可复现实验，不是要求下一agent立即重跑。

当前实验脚本是 [host/admin-baseline.ps1](../host/admin-baseline.ps1)，在已经取得的管理员PS7上下文中的命令为：

```powershell
& 'D:\work\nz2026-multiplayer\host\admin-baseline.ps1' -Mode NativeWorld -Seconds 180
```

查看不运行的计划可加 `-DryRun`；现有[Native计划](../reports/admin-native-dryrun.json)已落盘。**这只是直接原生世界探测，不是两个玩家加入的真实房间。** 脚本没有自动请求提权；正常RunAs由root协调。不要将另起第二次进程作为进度检查。

## 下一验收顺序与常见误判

1. 收Native本轮结果，核对真实TGame PID/所有权、UDP55108归属、目标世界/NetMode和地图完成证据；同一轮结束后核验句柄清理、未知进程不能报0、原save与资源联接未写。
2. 真实房间链路：两个不同身份create/join/ready/start，双方收到同一DS endpoint，再完成真实UE3连接。[核心接口与限制](../core/README.md)、[房间TDR静态表](../core/reports/room-tdr.json)可用；`memory_bytes`不是wire偏移，认证/加密封包不能假定已恢复。
3. 两端共同观察玩家、敌人、伤害/生命、死亡/复活、波次/目标、结算，随后跨LAN/Radmin再测。验收逐项在[矩阵](validation.md)记录，最后再扩PVE/PVP与人数。

原缺失helper的CLI已兼容，但原脚本未知的进程内Exec/初始化/解码配套仍缺。现实现是标准UE3命令/现有入口桥接，不能声称完整恢复。Go分配器约55秒超时，首次shader加载可能超时，不能靠降低判据通过。

**截至此页更新，没有native DS成功、双客户端同局或AI/伤害/进度同步成功证据。** TCP可达、进程存活、UDP占口、单机地图和伪ready都不能当多人就绪。历史Launch.log可能加密，未见明文表示可观测性不足，不单独证明引擎不存在；也不能因此只靠占口宣告就绪。

全部任务与负责人见 [taskboard.md](taskboard.md)。新证据先保留原始报告，再更新本页与AGENTS，避免未来会话沿用已撤销结论。

## Git与治理接力

用户已授权将相关进度和研究提交并推送 `git@github.com:diaoleilaomohai/nz2026-multiplayer.git`；当前由sync负责检查现有仓库/身份/allowlist并阶段提交。提交身份按用户选择为 `Codex <codex@openai.com>`，仓库本地配置，不改全局Git身份。实际commit/分支/push尚待负责人确认，不先写上传成功。

仅提交源码、项目文档和必要精简证据；不纳入sandbox/资产/存档/依赖/复制或构建EXE/个人全局指令。文档有稳定快照窗口，暂存前与project_docs协同。用户全局开发偏好已在本机用户.codex/AGENTS维护，不入仓库；工程规范见[development.md](development.md)。后续新事项先由模型评估Git价值，成熟工程实践/必要测试review/可靠回滚推进；默认用户不会编码，agents负责执行，遇阻先开相关agent技术讨论，不把困难甩给用户。
