# COOP26 隔离主机与原生实验

使用 PowerShell 7 及以上。此机器安装的是 Store 版 PowerShell 7；以 `$PSHOME\pwsh.exe` 或 `Get-Command pwsh.exe` 找到可用程序并核对版本，不能回退到 PowerShell 5。`C:\Program Files\PowerShell\7\pwsh.exe` 在当前机器并不存在。

`host.ps1` 的 Prepare 复制服务端及配置到独立实例，不复制个人存档。默认 Start 是 `-local-match-smoke`，只证明 ROLE/ZONE/GM 基础服务，原生 DS 明确禁用。Status 永远不会把 TCP 连通标为多人同步完成。默认端口是 55105、55106、55180；55108 为后续原生 UDP 实验。

`admin-baseline.ps1 -Mode Ordinary -DryRun` 输出普通启动计划；`-Mode NativeWorld -DryRun` 输出 AD34 原生命令计划。实际执行要求管理员 PowerShell 7；脚本本身不会打开 UAC。默认使用隔离账号 `COOP26_baseline`，通过现有入口注册或复用该测试账号。普通启动与原生实验分开，均默认 180 秒，游戏窗口可能出现。

## 普通房间完整采样

1. 玩家就位后，以已预检的单房主 Ordinary 参数启动，并加上 `-Seconds 600 -ObserveAfterMap540Start`。进入 `local channel → local subchannel`，从房间列表创建「影溯·大都会」普通房间并开始一次。此模式要求 `-ExperimentalSingleOwnerUi -SourceCatalog -SingleOwnerPython <已验证路径>`，本轮使用 ZONE 55206。
2. 控制器从启动入口起最多等待 600 秒。服务端日志确认本轮 UIN 100001 在 Map 540、Mode 260、SubMode 4097 的单人房开局时，控制器从首次观察起继续采样 210 秒，只调整一次截止时间。采样总上限 810 秒，到期进入既有精确清理。
3. 最终报告的 `post_start_observation` 记录开局标记、最后存活时间和覆盖秒数。无目标开局或提前退出时记为「未完整覆盖」，保留已观察的值和时刻。

## 安全边界与验收

- 运行前拒绝已有游戏、入口或本实例主机，避免干扰用户会话。
- 从本轮清空的入口日志核对完整隔离 EXE 路径、PID、TCLS 映射，再核对父进程、名称和创建时间。候选先持句柄并完成身份核验，成功后才取得清理所有权；核验不符即拒绝。
- 游戏、入口、后代和主机清理各自处理异常。游戏通过已持有的句柄停止并确认退出；主机停止还要求本轮 ExpectedPid。
- 包装游戏的 image path 可能不可见。不可见不等于进程不存在，未领属记为 unresolved/null，不能报告零残留。
- 日志、缓存、配置和程序位于工作区实体目录；CookedPC、Movies、Splash 仅读取原始素材，不向联接写补丁。原个人存档及系统配置不修改。
- 进程存活、UDP 占口与日志是独立证据。必须实际确认地图加载和原生监听，再验证两个玩家、敌人、伤害、死亡和关卡进度，才能验收多人 PVE。

历史普通权限实验脚本现在也要求管理员上下文，不再应用兼容权限变量。失败历史报告保留当时事实。普通管理员首轮清理遗漏的更正见 `reports/admin-ordinary-corrected-summary.json`；独立精确清理报告证明该轮最终无残留。
