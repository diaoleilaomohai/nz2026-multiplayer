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
checks found no remaining game/entry/TCP/UDP processes/endpoints. The subsequent
listen-URL comparison completed with 149 samples and likewise observed no
target UDP/world. Whether the missing original helper used that value as argv
or in-process Exec is not known.

The attested ordinary game displayed the sandbox lobby. One targeted F8 press
and later refresh did not show a console; later lobby click checks also showed
no state change. Input delivery to the elevated game is unverified, so this
does not establish that F8/Console/Exec is disabled.

`sample_owned_image.py` and `test_image_sampler.py` passed seven component
checks on a disposable copied Python child. The first real, normally elevated
sampling run verified the exact child PID, parent, creation time and isolated
path, then ReadProcessMemory of the single eight-byte PEB image-base field
failed with Win32 error 5 and zero bytes read. No executable section was read
or dumped. This records failure of that read method; no protection workaround
or broader memory read was attempted.

The next investigation is read-only current-package travel bytecode and the
existing `TGOnlineMultiGameRoom.TGOnlineDelegateHandler_NotifyStartMatch`
notification path. Embedded source can predate serialized patches and the
package has two export tables; both must be checked before any isolated change.

## Current serialized room-travel candidate

The current original `UTGame.u` SHA256 is
`3cb93b6907601755cea433a6bc7406e7f5ad64d89353f355f38dfc93ffaf748b`.
Both export-table variants of NotifyStartMatch and TGGame.InitGame were located,
fully decoded, and checked against their exact x64 VM lengths and absolute jump
statement boundaries. The selected evidence is `local-travel-bytecode.json`.
The room notification builds the local map command from the real RoomInfo and
TGGame.GameMapSettings, then executes the existing LocalPlayer.Actor native
ConsoleCommand. This route does not require an interactive console.

`build_listen_candidate.py` produces a private same-size candidate and rollback
copy. It adds `?listen?MaxPlayers=8?Port=55108` to the constructed URL, preserves
all existing NZLocalRoom/mode/map/sub/rules/respawn/money/flags and the original
Uin/member continuation, consumes 31 existing NOP bytes per variant, and adjusts
two incoming jumps per variant. No table, serial size, VM size or other export
is changed. TGGame.InitGame's explicit NZLocalRoom initialization is extended
from NetMode==0 to NetMode<3, retaining the opt-in and excluding Client=3.

V1 was withdrawn after finding an operator-semantics error: native 150 (0x96)
is integer `<`, initially mislabeled `<=` by the evaluator. Its `<2` guard
excluded ListenServer=2. V1's prior component report is retained as erroneous
historical evidence. V2 uses `<3`; the meaning of native 150 was independently
checked against the current UI IsFinishTrain for-loop and embedded source.
Six v2 checks pass, including real decoded URL/branch execution for two map
settings and all four NetMode values. See `listen-guard-correction.json` and
`listen-candidate-v2-verification.json`. V2 SHA256 is
`2af8c4d175571ca4d91e41a7b76491f03c251d0db1975fa97b703582257f3d96`,
115973244 bytes, with 306 bytes differing across four serialized scripts.
The candidate and rollback binaries remain private under sandbox.

The first real candidate room request reached create/start but the server
reported a missing map that exists on disk. Static localmatch.New analysis
confirms filepath.WalkDir on `<game-root>/TGame/CookedPC/Maps`; the overlay Maps
root is a junction that this traversal does not follow. The host is separating
its smoke catalog's read-only source Client path from the still-isolated
patched game Client path. This catalog failure does not test listen behavior.
No candidate NetDriver, target map/world, or two-client PVE success is claimed.

The subsequent original-package control, with the same real room/map 540,
mode 260, submode 4097 and source catalog, reached a playable ordinary PVE HUD.
V2 listen and the local-host V3 candidate both instead displayed loading,
temporarily acquired process-owned UDP 7777, then sent ClientMatchStat followed
by ReqStartMatchFail and returned to the lobby. No target UDP 55108 appeared.
UDP 7777 is an observed temporary socket, not world readiness or confirmed
NetMode. The current InitGame reads URL Port but contains no SetPort call, so
the unbound option 55108 cannot alone establish failed listening support.

V3 adds only local ListenServer initialization to the existing PBP client path
and ServerLoadPlayerCharacter local path, with two exec helper bodies unmodified
at that stage. Exact truth tables across every byte NetMode/local state preserve
DedicatedServer and remote Client behavior. Its candidate hash is
`28b0bf4647048c7237eddf43d983efec5973626729cc69db4406b6300f5262c4`.
Ten selected LogInternal calls were converted to existing one-argument
WarnInternal shapes without changing their messages or flow, but none were
visible at runtime. This does not prove their functions were not executed.

The next bounded candidate observes the already-proven authenticated ZONE
`OnlinRequest_NtfRoleFigureActionReport` channel. The shipped server only logs
keys [-240,-200] then returns without persistent updates. Two previously
unbound exec diagnostics are reused only in the private test package; no
function header, serialized length, VM length or package table changes.
`build_zone_diagnostics.py` and `test_zone_diagnostics.py` verify exact script
mutation bounds, full jumps/VM lengths and 4096 report argument cases.
Probe v2 SHA256 was
`988781717e8267795e7bc6d930d9a56f42350abd2fe6c88c45739aab60741b39`.
The earlier unrun probe candidate `ac9f8d57...` was withdrawn after independent
review found its outer null-context skip one VM byte short in each helper.
The new check independently compares the declared skip with the decoded nested
native call's full VM span. Old bytes fail (55/56 and 31/32); corrected bytes
pass (56/56 and 32/32). See `zone-context-correction.json` and the retained
`zone-diagnostics-v2-verification.json`; the old report is retained.

The actual 21:47:31 run received map540 room start at 21:48:47 and authenticated
-229=260, -230=2, -239=0 at 21:48:52. It was stopped under precise process
ownership at 21:49:13 because root ObjectNone padding before Return had not been
reviewed for a null VM Result sink. This was not an observed crash. Both helper
reports worked, but entry LocalPC=0 occurred before Super.PostBeginPlay/setup;
it cannot establish the later guard's value or the identity of that controller.

Probe v3 SHA256 is
`f3fd30688770467f2d2cf9ea3279bb8e229e84700ba988b527594fac75c31a8c`.
Both helpers now report then immediately execute their copied original void
Return. Query failure duplicates its following Return before padding and leaves
the original Return/targets intact. Every added reference-width padding root is
CFG-unreachable. The existing LocalPC call moves to VM278 immediately before
unchanged PBP guard VM288, after Super/setup and only on UIClient!=None. Three
crossed jump operands per variant relocate; all original root/child AST and
storage/VM coordinates are checked. Full execution structure and 4096 argument
cases pass in `zone-diagnostics-v3-verification.json`; the runtime owner's
independent artifact review also passed in
`../../reports/zone-probes-v3-independent-review.json`. See `zone-padding-correction.json` for the retained
v2 defect, runtime evidence, exact correction and observation limits.

The probe v3 run at 22:05:18 confirmed a real room start at 22:06:20, then
NetMode2/guard-adjacent LocalPC0 at 22:06:26. The PBP UI block was excluded even
after Super/setup. Character callbacks arrived only at 22:09:20/21, followed by
ClientMatchStat and StartMatchFail at 22:09:23/30. This is not absent character
execution or successful world readiness. The next private one-owner host UI
candidate `0baba026a48c8af157dd02ad2978dc2012fe8f82597bba79bec2439b0a64627c`
changes only two PBP guard envelopes (36 bytes) to execute existing UI StartMatch
and SetInMatch in NM2/NM3. Loader's local-controller restriction and all probes
stay byte-identical. Core's 1024 cases/AST/CFG/context checks and runtime's
independent exact-package review passed. Runtime deployed the stopped physical
overlay at 22:20:50, with an ExperimentalSingleOwnerUi run guard for the sole
account, one owner/member and no second game; engine result is pending.
Shared UIRoot UI does not isolate remote
PCs, so this is strictly an existing smoke-one-owner experiment, not a product
identity gate. See `host-ui-experiment-rationale.json` and
`host-ui-candidate-verification.json`; absence of failure alone is insufficient.

That UI experiment actually started map540 at 22:23:38, reported the expected
NetMode2/guardLocal0 at 22:23:43, then again reached Character/Real callbacks at
22:26:38 and ClientMatchStat at 22:26:41. Owned UDP7777 was released by 22:27:16.
The previous a213 no longer appeared past its prior window, but no playable
world/HUD resulted. The UI gate changes error presentation, not the underlying
world failure. Further guard broadening is unsupported. A read-only review of
the independent native ping endpoint path is in `pingds-endpoint-static.json`;
its protocol and 180-second timeout cause remain unproved. Runtime is preparing
a narrowly scoped no-response loopback65008 observer before any endpoint change.

The completed narrow observer run covered the real start and entire 180-second
failure with UDP65008 packets0/rejected0 and no sampled owned TCP65008 rows.
This does not support direct endpoint alignment; brief TCP or other endpoints
remain outside that negative evidence. The single-value BaseEngine timeout15
experiment also retained the original Character180s/ClientStat182s timing; the
original180 config was exactly restored after cleanup. Its effective in-process
value was not observed, so this is not proof against every driver timeout.

The next bounded object-state diagnostic candidate is
`b18d0d6b85cffc3d04aa8fd1a577094daee9ae5f272f3a710c718938bcb59e17`,
238 differing bytes in three scripts relative to the UI-only candidate.
SetLightEnvironment retains every NM stage key/value, but item becomes parsed
this-PC TGPRI.Uin (zero if absent/unparsable). ShowMoveStats now reports key-239,
item this-PC PRI.PlayerID and seven-bit mask: Player, LocalPlayer cast, Pawn,
PRI, GRI, first-player flag and initial-complete flag. Its two call positions
are PBP guard-adjacent and immediately after the existing late -233 report;
the latter precedes the original initial-complete true assignment. Positive
control -229 remains map540/mode260. Same-self call ordering and nonzero matching
identities are required before comparing phases; zero identity is unassociated,
and these IDs are not native object addresses. Core checks768 nullable/type/world
states and12288 byte-NetMode/identity cases plus full AST/CFG/context/reference
budgets. No state writes, objects, exec bindings or timers are added. The runtime
owner's fixed-artifact review also passed131 independent mask/null/type cases,
serialized property types and exact whole-package reconstruction in
`../../reports/object-state-independent-review.json`. The candidate is eligible
for the bounded diagnostic run; actual engine results remain pending.

The object-state run actually received early item0/mask24 (PRI/GRI only) and,
at180seconds, UIN100001/PlayerID257/mask27 (Player and LocalPlayer now present,
PRI/GRI present, Pawn absent, first-player absent or GRI castfailed, initial flag
sampled before its original true write). The early zero identity cannot prove
that both observations are the same controller. A second LocalPlayer is not
supported by these observations.

The specific character watchdog has now been found in current script/CDO:
MaxSetCharTime is a typed FloatProperty180.0; an unfinished local character with
missing FirstPersonArmMesh can schedule ForceReturnRoom. This is a stronger
timing candidate than the unproved driver timer, though the exact branch hit
has not been directly observed. The installed ProcessCharacterCreation fallback
already dynamically loads the requested ArmMeshName only for NM0/local PRI or
demo. The next candidate
`7c6cac68a70dc5d28cc14eaff59dbd47e49954e8dfd9cb51b8fd30ea06974d57`
extends only that fallback to NM0/NM2 while retaining the original local-PRI
check, real resource load/setter, two preload gates and watchdog. It changes
one5069-byte/6937-VM body, consumes four existing root NOPs and relocates original
jumps;1315 differing bytes reflect the internal four-byte shift. Core512 mode/local
and1024 demo/local resource-route cases pass, including original call arguments,
all other AST/coordinates, context spans and exact package scope. The runtime
owner's independent exact-package reconstruction and1024 route cases also pass
in `../../reports/arm-fallback-independent-review.json`. The stopped physical
overlay was deployed at23:52:53 with original180 config and unchanged source;
the real room started at2026-12-03 23:57:27. At2026-12-04 00:00:27, it still
reported Character/Real UIN100001/NM2 and PID257/mask27, followed by ClientStat
at00:00:30. The narrow fallback extension did not advance the180-second failure
or produce a Pawn/playable world. Actual fallback reachability is unobserved;
an upstream preload/data condition may prevent reaching it. Non-null arms alone
would not count as success. No further preload-gate expansion is justified
without a distinguishing observation.

The first preload diagnostic candidate
`c45e7c230d13c76b88585960809f07484ff78a1390a84031320948068962ded4`
was rejected during independent review and never deployed: its checked GRI
callee did not protect the two native inputs against absent/wrong-class PC.PRI.
The original72 tests covered valid TGPRI only, so their pass did not establish
that safety property. This is an unrecovered native-input contract risk, not an
observed engine crash. The old report is retained as
`preload-gate-v1-verification.json`; the correction is
`preload-gate-guard-correction.json`.

The actual v2 artifact is
`a46178b484ed972605f10ef587a8b2e9bd1d257a610fe85c917a8f11123e0fb0`,
727 differing bytes from7c6 in the same four physical scripts. Its helper first
checks TGPRI(PC.PRI)!=None; the false edge goes directly to void Return with no
query or report reachable. The guard replaces two repeated parameter casts,
retaining25 executable reference operands plus one unreachable ObjectNone after
Return, exact397 storage/501 VM. Both native query arguments read the checked
caller's PC.PRI, while the native callee is the safe TGGRI context. The final216
paths comprise72 valid TGPRI query/GRI/world/PlayerID cases and144 absent/wrong
PRI paths with zero native-spy calls and no reachable report. Valid PlayerID0
still reports real bits but cannot support phase association. All context
spans, helper reachable CFG, whole-package mask, original AST/coordinates,
jumps and iterator ends pass. Runtime's independent actual-artifact review
also passes (`../../reports/preload-gates-independent-review.json`), including
72 separate spy cases and an independently reconstructed whole-byte expectation.
At2026-12-04 08:30:51+08:00, the physical overlay was deployed/read back as a461
with runtime count0, original Base180/source-package hashes preserved, observer
disabled and7c6 rollback (`../../reports/preload-gates-deployment.json`). The
subsequent real run started Map540 at08:40:57: after Cache/Async,08:41:10 PID257
reported1 (replication-ready true/cache false); at08:43:57=start180 seconds,
-232/-233 UIN100001/NM2 were followed by the same PID257 value3 (both true).
ClientStat followed at08:44:00=183 seconds and owned7777 released by08:44:24,
with no playable HUD. First cache-ready time and watchdog/resource-call ordering
remain unknown; neither early false nor late true proves the cause. At08:46:03
runtime/TCP/UDP were independently clear and source/Base180 hashes unchanged.
See `../../reports/preload-gates-runtime-summary.json`. ZONE55206 was a separate
instance-only correction for an external application's occupied source55106;
the external application was left untouched.

ShowMoveStats reports IsReplicationInfoLoadCompleteByPRI and IsCacheTextureLoaded
as bits0/1 with PlayerID item; both PBP early calls become ten NOPs. StartProcessing
moves a combined two-log/five-reference budget to call the helper after original
Cache/Async and before BeginProcess; the original late -233/Show sequence remains.
All resource calls/arguments/order and functional gates stay intact. Early false
after Async can be normal. Missing/non-PC PRI.Owner gives no snapshot, not false
readiness. The checked owner's helper reads PC.PRI, so reciprocal PRI.Owner/PC.PRI
consistency remains an engine assumption; zero or mismatched identity cannot
support a same-object phase comparison. Native C++ query internals are unrecovered;
there is no script PRI mutation between the type guard and queries. An initial
v1 evaluator incorrectly used callee context for arguments; correcting that test
did not change v1 bytes and is separate from the later missing-PRI-guard rejection.

The next functional experiment
`722e4fcf49927bdda137a74b6420373ea70c8b0347422505877c3cbf80b7588f`
changes only the configured ByPRI standalone permission in the same PCC body:
`(NM0 || (NM2 && AvatarCharStatus[i].PRI.IsLocalPlayerPRI())) && !samePRI.bIsMMCityPlayer`.
All original demo/readiness alternatives and the legacy UID condition remain.
It invokes the original real ProccessResDatalMaterialByPRI/current-PRI path and
preserves RemoveReplicationInfoItem, mesh/arms and watchdog. No ready/loading
state is forced. Added76 storage/108 VM/eight refs are paid by replacing one
154-storage/186-VM pure PVE-UIMesh log with78 NOPs; no reference padding is added.
1579 package byte differences are confined to one5069-storage/6937-VM body.
Core8192 full-byte-NetMode/local/city/demo/ready/cache cases plus256 null-PRI
permission cases pass, including original nested call arguments/order, legacy
AST, all original coordinates/jumps and Context/EXSkip spans. Runtime independently
reconstructs the actual whole artifact and passes another8192 cases. Configuration
DefaultGame.ini line1904 is true, and actual InitGameReplicationInfo copies the
TGGame config field to GRI; the effective in-process value was not directly read.
Native C++ material internals remain unrecovered, so original NM0 permission is
behavioral precedent for a bounded local-NM2 experiment rather than proof of
safe cache completion. Runtime deployed/read back722e at09:06:20+08:00 with
runtime count0, original Base180/source-package hashes and effective ZONE55206;
rollback is the a461 preload-v2 artifact (`../../reports/local-material-deployment.json`).
The next normal RunAs600 controller49424 started at09:08:05+08:00 with the same
722e/Base180/ZONE55206/SourceCatalog/strict-owner plan
(`../../reports/admin-local-material-uac-launch.json`); launch is not an engine
outcome. Strict one owner and exact package rollback remain mandatory.

The actual722 experiment again failed: Map540 start09:09:13, PID257 ready/cache1
at09:09:24, same PID257 value3 and UIN100001/NM2 character callbacks at09:12:13
(180 seconds), statistics09:12:16(183 seconds), then room/no HUD. Runtime was
independently clear at09:16:20 with original hashes unchanged
(`../../reports/local-material-runtime-summary.json`). This does not establish
that the modified ByPRI/local condition or real material call was reached.
Bounded UTGame/ADBase/ADGame/AD43/PVE export searches found no relevant script
override in the configured AD43 GRI chain (`character-dispatch-static.json`);
class/CDO selection is strong static evidence, not an in-process class read.

The new two-body diagnostic artifact
`22dbe984871165948d66f011d02f21ea70b10aa76e8e43e41b85365d5b52ede2`
differs251 bytes from722. Key-239/itemPlayerID now encodes bit0 actual GRI
bUsePRIComparingDuringPlayerPreload and bit1 same PC.PRI.IsLocalPlayerPRI.
It does not sample timer state or AvatarCharStatus length; the initial four-value
proposal exceeded the fixed helper reference budget and was reduced before an
artifact was built. Both TGPRI and TGGRI entry guards must pass, otherwise direct
Return precedes query/report. All26 helper references are executable operands;
no ObjectNone reference padding is added. Start's existing278-storage/298-VM
diagnostic block moves after the original16-storage/20-VM Begin call. The original
demo jump now targets the same moved Begin atVM542; all other roots/children,
jumps, iterators and resource arguments/order map exactly. The Begin and722
functional PCC bytes are untouched. A report proves Begin returned, not that
its append/timer tail executed; absence is not a false route input.
Core216 paths(12 valid selector/local/PID cases,204 context rejections) and an
independent actual-artifact216 paths pass; same online report template and
whole-package two-body mask are preserved. At09:39:36+08:00 runtime deployed and
read back22dbe on the stopped physical overlay, runtime/controller count0,
source package/save and Base180 hashes unchanged, ZONE55206, rollback722
(`../../reports/character-route-deployment.json`). GUI has not started at this
handoff; actual engine outcome remains pending. See `character-route-diagnostics-verification.json`,
`character-route-rationale.json` and `../../reports/character-route-independent-review.json`.

Current keys identify InitGame positive control (-229, item map540), PBP
NetMode (-230), ServerLoad query failure (-231), ordinary CharacterProcessing
timer branch (-232), and RealCharacterProcessing (-233); all four PC stage
items are parsed TGPRI.Uin. Key-239 in the newest preload diagnostic now carries
two bits (replication-ready/cache-texture-ready) with PRI.PlayerID as item.
Earlier seven-bit object-state and local-controller boolean schemas are
historical and must not be used to decode the newest candidate.
The challenge GRI path uses a separate existing five-second timer and does not
emit -232. Absent stage signals require interpreting the positive control and
helper validity; they must not be equated with absent game code.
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
