# COOP26 core evidence

Updated: 2026-12-03 (Asia/Shanghai).

Goal: restore native NZ26 PVE multiplayer through the retained UE3/Go DS path.
PVP follows PVE. No game-original binary, package, configuration, or save was changed.

## Implemented

- `probe_engine_command.py`: compatible missing-native-helper CLI, standard UE3
  server launch, sandbox path guard, parent/stop-file lifecycle, and strict
  process-owned UDP plus completed-map/network log readiness.
- Optional `NZ_NATIVE_ENTRY=<isolated client-entry.exe>` bridge preserves the
  shipped TCLS handoff. `NZ_NATIVE_UIN` selects a dedicated test identity.
  The real game child is verified by parent PID and full executable path, then
  held through a Windows process handle to prevent recycled-PID cleanup.
  For protected games whose image path is hidden, fallback requires the current
  entry log's exact full expected path and PID/TCLS mapping, matching parent and
  process name, and a held-handle creation time inside the current launch.
  Termination waits for confirmed exit; missing ownership is unobserved, not 0.
- Read-only analysis tools: `inspect_go.py`, `recover_ds.py`, `tdr_metadata.py`.
- Project-local analysis dependencies: Capstone 5.0.9, pefile 2024.8.26 and
  pycryptodome 4.7.0 in `deps`.

## Verified static evidence

- Go `ds.Allocator.start` retains native map allocation and constructs
  `<map>?listen?MaxPlayers=8?Port=<port>?ModeId=...?MapId=...?SubModeId=...?Flags=...`.
- External helper path is `../nz-re/probe_engine_command.py`, relative to server
  cwd. Runtime path is `../nz-re/runtime`. The complete argument template is in
  `ds-recovered.json`; disassembly is in `ds-start-main.asm.txt`.
- Go `Match.waitReady` waits 55 seconds and requires JSON `map` equal to the
  requested map plus an occupied UDP port. See `ds-ready.asm.txt`. The new helper
  requires additional evidence: the exact launched game PID owns the UDP port,
  the current log confirms the requested map completed loading, and native
  network/listen initialization is present. A mere LoadMap start is insufficient.
- TDR `ERoomAllocMap_AD34_Capital_340_Main = 457`; its single-boss `_A = 546`.
  Existing map filename is `AD34-Capital_340_Main.udk`.
- The current encrypted `DefaultEngine.ini` was decoded read-only using the
  supplied rate tool's existing decoder. Selected map/mode lines confirm
  AD34 MapIndex 270 / MapId 457, mode 260 includes index 270, ordinary submode
  4097 and heroic 4099. `reports/ad34-mode-config.json` records only those
  three lines and source/decoder SHA256 hashes. The complete plaintext config
  was removed and is not a delivery asset.
- `client-entry.exe` forwards arguments after Go flag parsing to `TGame.exe`
  (`main.main` VA 0x1402a9730/0x1402a97e2). It starts the game suspended, creates
  `TCLS_SHAREDMEMEMORY<PID>` with its handoff blob, then resumes the game.
  See `client-entry.asm.txt`. This allows an unmodified entry bridge experiment:
  `client-entry [connection/identity flags] -- server <map-url> <UE3-flags>`.
- `client-entry.resolveGame` sets the engine cwd to the executable directory
  (`Client/Binaries/Win64`), regardless of the external launcher's cwd.
- The original GM launcher calls the same `Server/client-entry.exe` with
  `-game-root/-uin/-server/-port/-panel -- -windowed -ResX/-ResY`. No separate
  engine patch or additional default argument was found in its start path.
- `TGame.exe` uses a wrapped PE entry: renamed `.std` sections, entry RVA
  `0x4c9526f`, and a single imported ordinal from `TGameBase.dll`. The latter
  dynamically imports only a kernel32 ordinal. Normal import-table and static
  string-reference searches cannot reliably identify an internal admin check.
  Embedded `SERVER`, `UServerCommandlet`, `listen`, `EXEC=`, `NMT_Login` strings
  show retained code/resources; they do not prove usable multiplayer support.

## Runtime evidence

- Five helper support checks passed with the bundled Python 3.14.6: Windows argv
  parsing, actual UDP binding and owning-PID lookup/release, parent liveness,
  verified child-handle cleanup, and readiness log predicates. Tests are in
  `test_helper_support.py`. These checks do not establish game networking.
- Host agent's direct standard-server experiments failed: first WinError 740,
  then a process-local RunAsInvoker launch exited after approximately 4 seconds,
  code 0, without a native log, UDP endpoint, or ready file. Its only new crash
  record was `CrashInMatch 53 0 0 0 0 0`.
- The entry bridge successfully created a 4077-byte TCLS mapping and resumed
  the real game, but both server and ordinary launch still exited in about
  4 seconds. Filling additional isolated runtime dependencies did not resolve
  the ordinary baseline. These failures cannot be attributed to server mode.
- The original top-level installation instructions explicitly require running
  the GM launcher as administrator. Non-admin RunAsInvoker experiments are not
  a valid substitute for that baseline. No UAC bypass or security-setting change
  is part of this project. A reviewed normal elevated baseline is prepared by
  the host agent; core has not executed it.
- The host's normal administrator run subsequently reached native shader
  initialization and ROLE/ZONE lobby traffic. Its path-based cleanup initially
  missed a protected game whose image path was null. The exact recorded game
  PID 36588 was independently identified and cleaned through normal elevation;
  the old zero-residual report must not be relied upon. Core and host now use
  verified process handles and explicit unknown-ownership reporting.
- Native run `admin-nativeworld-20261203-185125-179` was invalid as an engine
  experiment: the controller read an empty entry stdout as null and called
  `Regex.Match(null)`, aborting before samples. Entry cleanup can explain the
  game exit `0xffffffff`. This is a controller defect, not evidence that the
  server commandlet is unsupported. Empty/missing/shared live logs must be
  retried as pending observations. A valid native comparison is still needed.

## Current blocker and next experiment

The valid normal-administrator server comparison completed with 151 samples
over approximately 186 seconds (`reports/native-server-valid-summary.json`).
The real engine initialized and exchanged ROLE/ZONE lobby traffic, but no
sample showed UDP 55108 and the AD34 target world/listen state was not observed.
The held game handle confirmed exit, cleanup had no errors, and independent
checks found no remaining game/entry/TCP/UDP processes/endpoints. The next
controlled experiment uses the separately recovered `--startup-url` listen
URL as the normal first game argument. Whether the missing original helper
used that value as argv or in-process Exec is not known.
No native DS success, two-client match, shared AI state, damage, death/respawn,
or wave/progress synchronization has yet been verified. A relay, successful
lobby login, or fabricated ready JSON cannot satisfy this goal.

First map load may exceed the shipped allocator's 55-second readiness timeout.
Any later timeout change must preserve real readiness evidence; lowering the
criteria is not an acceptable workaround. All shell execution uses PowerShell 7;
PowerShell 5 and WindowsPowerShell are prohibited.

## Missing original helper and observation limits

The shipped Go allocator expects `../nz-re/probe_engine_command.py`. Its 22
arguments have been recovered, but the original script and any modules that
implement its in-process engine Exec/UE3 initialization/log decoding were not
present in the supplied installation. The current compatible helper uses the
standard command-line route and optional existing entry bridge; it does not
recreate unknown in-process machinery from the filename alone.

Historical documentation records encrypted chunked `Launch.log`. The helper
now reports `log_format` and an `observation_limit` for binary/encrypted data.
Missing plaintext map/network lines means readiness is unobserved, not that the
engine or network world is absent. No ready file is fabricated. A valid
alternative requires a decoded current-run log or a real UE3 client welcome
that identifies the requested map/game world, alongside native process/UDP
ownership and actual two-client PVE state verification. Reliable GWorld/NetMode
addresses or a fully implemented UE3 packet decoder have not been recovered;
UDP binding alone cannot replace them.
