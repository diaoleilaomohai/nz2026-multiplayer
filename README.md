# COOP26

Project ID：`nz2026-multiplayer`。代号：`COOP26`。独立目录：`D:\work\nz2026-multiplayer`；文档位于 `<projectId>/docs`。用户授权远端：`git@github.com:diaoleilaomohai/nz2026-multiplayer.git`。

为《逆战》NZ26 v105 单机整合版恢复局域网多人玩法的实验项目。优先打通 PVE 合作，随后扩展其他 PVE 与 PVP 模式；支持目标包括同一局域网和 Radmin 等虚拟局域网。

**当前尚未实现经双客户端实测的 PVE 联机。** 玩家启动器已编译，管理员普通引擎和大厅协议已恢复。有效server与listen两种启动探测分别采样151/149次，目标UDP监听均为0、AD34世界完成未观测。后续已在隔离窗口看到真实大厅，一次F8未见控制台、未执行open，清理通过。只读image采样工具7项组件检查及独立审阅通过，真实游戏采样仍待验。TCP入口、进程存活不能单独证明共同战斗可用。

更新日期：2026-12-03，Asia/Shanghai。

## 项目入口

| 内容 | 位置 |
| --- | --- |
| 项目持久记忆、用户约束、继续工作入口 | [AGENTS.md](AGENTS.md) |
| 另一会话立即继续所需的最短入口 | [docs/next-session.md](docs/next-session.md) |
| 目标、优先级和验收要求 | [docs/goals.md](docs/goals.md) |
| 任务负责人、进度、依赖和下一步 | [docs/taskboard.md](docs/taskboard.md) |
| 已确认决策及原因 | [docs/decisions.md](docs/decisions.md) |
| 实测证据与模式支持矩阵 | [docs/validation.md](docs/validation.md) |
| 原安装说明与历史成功启动条件 | [docs/known-startup.md](docs/known-startup.md) |
| 玩家端使用说明 | [launcher/使用说明.md](launcher/使用说明.md) |
| 工具链与启动器交付记录 | [reports/toolchain-launcher.md](reports/toolchain-launcher.md) |
| 原生核心接口与验证步骤 | [core/README.md](core/README.md) |
| 项目隔离、Git、工具使用与交付规范 | [docs/development.md](docs/development.md) |

## 当前产物

- `launcher/`：独立 Windows 玩家启动器、命令行检查程序和源码。20 项内置自检与 10 项独立 CLI 检查通过；这些检查未运行游戏。
- `host/host.ps1`：隔离服务端准备、启动、状态与停止工具。基础 ROLE/ZONE/GM 服务的回环地址启停已实测；native 集成继续进行。
- `core/`：缺失原生启动 helper 的兼容实现、Go/TDR/入口静态分析脚本及证据。原生 DS 与游戏同步尚未验收。
- `sandbox/`：专用隔离运行目录，使用独立存档。部分大型资源为原安装目录联接，仅按只读方式使用，不等于完整游戏副本。
- `reports/`：原始验证结果。失败记录保留，后续新证据不会改写旧实验结果。

后续所有命令与脚本统一使用 **PowerShell 7 (`pwsh`)**。禁止调用 PowerShell 5。不要将本项目的阶段产物当作已完成的联机 Mod 分发。
