# 工具链与 LAN 玩家端交付记录

日期：2026-12-03（Asia/Shanghai）。任务由 subagent `toolchain_recon` 完成。

## 已交付

- `launcher/NZ26联机玩家端.exe`：Windows x64 WinForms 界面。支持主机或 Radmin IPv4、独立账号、昵称、三个端口与游戏目录；可保存设置、检查连接、启动匹配游戏入口。
- `launcher/bin/nz26-player-cli.exe`：`--dry-run`、`--check`、`--self-test`、`--config`；检查失败返回非零，不启动游戏。
- `launcher/bin/client-entry.exe`：从现有 `Server/client-entry.exe` 复制，SHA256 `CD75C6D3BE75DDED09822B2557C62653803CB49044BE23847DF5E6A1A6CAAB7B`。与现有 `E:/NZ26-用户端-v105/client-entry.exe` 相同。每次使用前校验。
- `launcher/player.settings.json`：空游戏路径与示例账号；由玩家在界面填写。
- `launcher/src/PlayerLauncher.cs`、`launcher/build.ps1`、`launcher/src/verify_cli.py`、`launcher/使用说明.md`：可复建源码、验证脚本及操作说明。
- `reports/launcher-cli-verification.json`：逐项 CLI 集成验证结果。

## 实测结果

- Windows 自带 `.NET Framework 4.8` C# 5 编译器能够离线构建 GUI 和 CLI，无需系统安装。
- 20 项内置自检通过：IPv4/Radmin/端口/身份边界、中文 JSON 往返和原子替换、参数引用、本机临时 TCP 监听通断。
- 10 项独立 CLI 集成通过：真实游戏文件 dry-run、中文设置路径/身份、无效 IPv4、参数注入文本、零端口、重复端口、身份注入、缺失游戏、UTF-8 昵称超长、未知 CLI 参数、损坏 JSON（具体组合见 JSON 报告）。
- GUI 隐藏启动后进程正常存活，随后仅按该 GUI 的 PID 关闭。
- 以上验证没有启动现有 `client-entry.exe` 或 `TGame.exe`。CLI dry-run 无网络；自检仅在回环地址创建临时 TCP 监听。
- 最终默认端口已与隔离主机统一为 `55105/55106/55180`。在 PowerShell 7.7.0 下重编译并重跑上述 20+10 项全部通过；玩家端脚本与文档不调用旧版 PowerShell。

## 兼容契约

入口参数从现有 `E:/NZ26-用户端-v105/start-client.ps1` 核实：`-server`、`-port`、`-panel`、`-account`、`-game-root`，可选 `-nickname`。独立账号表示不同存档身份；工具不收集密码，也不添加服务端能力。

三个 TCP 入口检查不能证明对局 UDP 或多人同步正常。玩家端始终标记为 PVE 联调版，不展示“多人已验证”。实际对局能力取决于 host/core 的 native DS 链路，以及双客户端进图、同局、敌人、伤害、死亡/复活与结算的实测。

工具本身不修改原游戏文件、系统网络设置或防火墙，不要求管理员权限。选择原游戏路径运行时，游戏本身仍会正常写入它的日志/设置；隔离运行需选择物理隔离的客户端。现有 `E:/NZ26-用户端-v105/Client` 为原游戏目录联接，不是隔离副本。

## 可用工具

- Python 3.14.6：`C:/Users/Admin（无密码）/AppData/Local/Quark/User Data/quark-agent/resources/runtimes/python/3.14.6/python.exe`。
- C#：`C:/Windows/Microsoft.NET/Framework64/v4.0.30319/csc.exe`。
- 后续构建统一使用 `C:/Program Files/PowerShell/7/pwsh.exe`；运行时为 .NET Framework 4.8。
- PATH 无 Go、MSBuild、dotnet SDK、原生 C++ 编译器；引用源码路径 `E:/NZ2026-源码恢复` 不存在。

未运行现有单机启动器、游戏或服务端，未进行系统级安装。
