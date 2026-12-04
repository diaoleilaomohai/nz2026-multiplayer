# COOP26 native core

This directory restores the missing native-world helper interface and records
static protocol evidence. It is an experimental component, not a validated
multiplayer Mod. PVE is the first target; PVP follows a working PVE instance.

## Runtime contract

The shipped `nzserver-gm.exe` has a native DS allocator disabled by
`-local-match-smoke`. Without that flag it resolves the map and launches:

```text
<python> -X utf8 ../nz-re/probe_engine_command.py
  --server-mode --seconds 86400
  --command "server <map>?Port=<udp>?ModeId=<mode>?MapId=<id>?SubModeId=<submode>?Flags=<flags> -unattended -nosound -abslog=<native-log>"
  --startup-url "<map>?listen?MaxPlayers=8?Port=<udp>?ModeId=<mode>?MapId=<id>?SubModeId=<submode>?Flags=<flags>"
  --role-port <tcp> --ds-port <udp>
  --native-log <path> --ready-file <token.ready.json>
  --stop-file <token.stop> --parent-pid <server-pid>
```

Paths are relative to the server's working directory. With cwd
`<isolated-instance>/Server`, copy this helper to
`<isolated-instance>/nz-re/probe_engine_command.py`. Runtime files belong in
`<isolated-instance>/nz-re/runtime`. The Go binary's native log uses `os.TempDir`,
so set the server's `TEMP` and `TMP` to `<isolated-instance>/Temp`.

Set these only on the isolated server/helper process:

| Variable | Meaning |
| --- | --- |
| `NZ_GAME_ROOT` | Physical isolated installation root or its `Client` directory |
| `NZ_NATIVE_SANDBOX_ROOT` | Physical isolated instance root; writes and executable must remain inside |
| `NZ_NATIVE_ENTRY` | Optional copied `client-entry.exe` to preserve the shipped TCLS handoff |
| `NZ_NATIVE_UIN` | Dedicated registered sandbox account UIN for the entry bridge |

The shipped Go `-game-root` flag expects the isolated **Client directory**.
The helper can locate a copied `TGame.exe` from either the instance or Client
root. Resource junctions are allowed only for read-only game assets; writable
configuration, executable, logs, cache and save locations must be physical.

The optional entry bridge forwards `-- server <URL> ...` through the existing
entry executable. It verifies the real game child using parent PID and complete
image path, holds its process handle, and checks that game's UDP ownership.
The game wrapper can hide its executable path even from an administrator. In
that case ownership additionally requires this run's entry stdout to attest the
full expected isolated path and exact PID/TCLS mapping, the child's expected
parent/name, and its held-handle creation time inside this launch. An unobserved
child is reported as unobserved; it is never counted as zero residual processes.
The existing entry does the suspended launch, `TCLS_SHAREDMEMEMORY<PID>` handoff
and resume. This helper does not inject new code into the game.

Both paths require the normal administrator context documented by the original
installation. The helper does not request elevation or work around it. All shell
scripts must run in a verified PowerShell 7 process; never use PowerShell 5.
The current actual executable is
`C:\Program Files\WindowsApps\Microsoft.PowerShell_7.7.0.0_x64__8wekyb3d8bbwe\pwsh.exe`.

## Readiness and lifecycle

The original allocator waits approximately 55 seconds. It reads JSON `map`,
requires the exact allocated map, and tests that the UDP port is not free.
This helper additionally requires all of:

1. The exact launched/verified game PID owns the allocated IPv4 UDP endpoint.
2. The current run's log confirms that the requested map finished loading.
3. The current log confirms native network/listen initialization, without a
   fatal bind/listen failure. Echoed command lines do not count.

Old logs are removed before launch. A map-loading start, UDP relay, another
process's socket, timer, or process survival cannot create a ready file.
`*.launch.json` records process IDs, commands, log/ready/stop paths, state,
failure evidence and the observation limit. A parent exit, stop-file or timeout
ends the owned game and removes ready state. Cleanup uses held handles for a
verified entry child, preventing termination of an unrelated recycled PID.

Historical game `Launch.log` can be encrypted chunks. `log_format` and
`observation_limit` distinguish missing/binary logs. No plaintext signal means
readiness is unobserved; it does not prove that the engine did not run.
An alternate readiness path is not implemented until a reliable log decoder,
verified native state reader, or actual UE3 welcome/world verification exists.
There is no override to fabricate readiness. First-load shader work may exceed
55 seconds; resolve load timing separately without weakening the criteria.

## Recovered room and DS protocol

`reports/room-tdr.json` was read directly from the installation's x64 TDR table;
`tdr_metadata.py` reproduces it. Its `memory_bytes` values describe metadata
storage and must not be blindly treated as encoded wire offsets or lengths.

| Message | Recovered fields |
| --- | --- |
| `C2ZN_ReqCreateMatchRoom` | Name, MatchSettings, FighterCapacity, ObserverCapacity, Password, GameServerInfo |
| `C2ZN_ReqEnterMatchRoomById` | RoomId, Password, IsTracing, MatchSettings, SeatType |
| `C2ZN_ReqSetReadyToMatch` | Padding |
| `C2ZN_ReqStartMatch` | Padding |
| `ZN2C_NtfStartMatch` | Result, DSInfo, Count, Members (capacity 32) |
| `GameServerInfo` | Ip, Port, DSKeyCnt, DSKey (capacity 16), Domain, IsUseDomain |
| `MatchSettings` | ModeId, MapId, MapString, SubModeId, Flags, Type, Value, RespawnTime, RecodeType, LiveDelaySec, InitialMoney, ClientVersion |

Static `frame.Parse` reads a 12-byte outer header: byte 2 and byte 3 fields,
big-endian uint32 at offset 4 used as the app-section boundary, and big-endian
uint32 at offset 8 used as the following section length. Parsing alone does not
establish a live authenticated session; encrypted envelope framing, the command
ID/sequence, and session key exchange must be recovered/observed before sending
synthetic requests. `frame-startmatch.asm.txt` is the exact static evidence.
`frame-reader-auth.asm.txt` additionally confirms the first-byte `0x55` guard,
header length >=12, and total <=4 MiB. `sendEnc` builds prefix `55 0e 00 04`,
header length 12 and encrypted-body length in network byte order. `tpdu.py`
implements only these confirmed outer bytes, streaming fragmentation and
coalescing. Four `test_tpdu.py` checks pass against explicit byte vectors and
malformed lengths; authentication/application data remain opaque.

Documented historical create/start command IDs are `0xa10a` / `0xa113`.
The current binary's `wire.ZNStartMatch` builds native `DSInfo` with advertised
IPv4, allocated UDP port and DS key. This identifies where each room member must
receive the same native endpoint; opening two local maps is not that behavior.

| PVE candidate | Confirmed map ID | Mode/submode |
| --- | --- | --- |
| `AD34-Capital_340_Main` | 457 | Current configuration confirms ModeId 260, ordinary 4097, heroic 4099 |
| `AD34-Capital_340_Main_A` single boss | 546 | Mode/submode not yet separately validated for this variant |

The map IDs are TDR constants in `reports/ad34-tdr.json`. Historical map 113 was
`AD-Capital_20_Main`, so it must not be reused as AD34.
`reports/ad34-mode-config.json` contains the three selected current configuration
lines with source/decoder hashes: map 457 has MapIndex 270, mode 260 contains map
index 270, and its submode indexes 1/3 resolve to 4097/4099. The full decrypted
configuration is deliberately not retained. `recover_mode_config.py` reproduces
this evidence using only the original container decoder's read function.

## Next validation sequence

1. Establish the isolated ordinary administrator baseline with real ROLE
   authentication and lobby initialization. This protocol baseline has now
   succeeded; the sandbox lobby has also been visually confirmed. Host owns runs.
2. Run one bounded native server/entry comparison for map 457. Collect exact
   PID, UDP owner, map completion and network mode evidence. Preserve failures.
   The valid 151-sample comparison reached lobby initialization but observed
   no UDP 55108 or AD34 world/listen. The 149-sample listen-URL comparison also
   observed no target UDP/world. A visible console was not observed after F8,
   but input delivery to the elevated game remains unverified. A read-only image
   sampler passed seven disposable-child tests; its first actual game read of
   the 8-byte PEB image-base field failed with Win32 error 5, with no image dump.
   Current investigation follows the existing room start notification and actual
   local travel bytecode, checking both export tables before any isolated patch.
3. Put two distinct sandbox UINs in the same real ZONE room; create, join, ready
   and start through the shipped client protocol. Confirm both start notices
   describe the same DS endpoint and both real clients complete UE3 connection.
4. If logs are encrypted, obtain a decoded current-run log or real native UE3
   welcome identifying map/game plus independent in-world observation. A
   fabricated packet or a successful lobby connection does not count.
5. Verify in two real clients: player movement, the same enemy state, damage,
   health, death/respawn, wave/objective progress and result behavior. Use the
   same controlled enemy/actions and record discrepancies and disconnect cases.
6. Repeat over LAN/virtual LAN. Only after PVE works expand modes and PVP.

The original `probe_engine_command.py` and any companion modules for its unknown
in-process engine Exec, startup state or encrypted-log decoder remain absent.
The filename is not evidence of a particular injection mechanism. The standard
command/entry routes above are the implemented and reviewable alternatives.

Support verification: run `test_helper_support.py` with the bundled Python.
It tests Windows API ownership/lifecycle and evidence predicates, not game
multiplayer. See `reports/core-status.md` for current outcomes and limits.

The current room-travel experiment is built with `build_listen_candidate.py`.
It accepts only the reviewed original package hash, patches both export-table
variants in a private same-size output, and retains a rollback copy. Use only
the v2 candidate hash from `reports/listen-candidate-v2-verification.json`;
v1's mistaken native-operator interpretation is retained and corrected in
`reports/listen-guard-correction.json`. Six offline checks validate selected
bytecode semantics and layout; they do not establish runtime networking.
Run the candidate only through a stopped physical package overlay. The shipped
smoke catalog must read a real Maps directory: Go WalkDir does not follow the
overlay Maps junction. Keep its read-only resource catalog separate from the
isolated executable, save, config, log and patched-package paths.

The local host initialization candidate is `build_local_host_candidate.py`;
its guard and actual UI override checks are recorded in
`reports/local-host-candidate-verification.json`. It includes ten existing log
calls converted to warnings by `build_loading_diagnostics.py`, and adds only
local ListenServer initialization to two existing guards. No loading, Pawn,
GRI or replication state is forced. `test_local_host_candidate.py` checks every
byte NetMode value and both local-controller states. The compressed UI evidence
needed by that test can be reproduced with `read_compressed_ui.py` into
`sandbox/TGameGfxUI-allchunks.private`; its concatenated chunks are private
analysis data with unrecovered virtual padding, never a deployable package.

The subsequent `build_zone_diagnostics.py` candidate uses the game's existing
authenticated action-report channel for a small set of one-shot stage markers.
The server's diagnostic keys [-240,-200] are handled without persistence.
Its existing InitGame marker is the positive control; PBP reports actual
NetMode and local-controller state. Probe v2 actually reported NetMode=2 and
entry LocalPC=0, then was stopped under ownership control. The entry observation
preceded Super/setup and cannot decide the later guard. Probe v3 moves the
existing LocalPC report immediately before that unchanged guard and returns
before all reference-width padding. See `reports/zone-diagnostics-v3-verification.json`,
`reports/zone-padding-correction.json`, and `reports/zone-context-correction.json`
for exact limits and retained earlier defects. Both earlier listen candidates failed to reach a playable
world, while the same-map original control succeeded; no two-client result
has been validated.

`build_host_ui_candidate.py` tests one further narrow hypothesis after probe v3
confirmed NetMode2/guard-adjacent LocalPC0: execute the original UI StartMatch
and SetInMatch block on this strictly single-owner graphical listen host. Only
two guard envelopes change (36 differing bytes); loader/local-character gates
and all probes remain unchanged. `test_host_ui_candidate.py` checks 1024 guard
cases and exact AST/CFG/context/mutation scope. This is a private one-owner
experiment: UIRoot's shared UI object cannot isolate future remote controllers,
so its gate is not a product multiplayer identity rule. See
`reports/host-ui-experiment-rationale.json`; UI InMatch alone is not world success.

`build_object_state_diagnostics.py` reuses the same two no-store helper templates
to inspect Player/LocalPlayer/Pawn/PRI/GRI/first-player/initial-complete state at
the existing PBP guard and late RealComplete sites. Key -239 now carries a
seven-bit mask with PRI.PlayerID as item; NM stage items carry parsed PC UIN,
while InitGame's map540 positive control is unchanged. Zero/mismatched identity
must not be combined across observations. Only three scripts change, with safe
null contexts and Return before reference padding; no object or gameplay state
is created or forced. See `reports/object-state-diagnostics-verification.json`.

`build_arm_fallback_candidate.py` extends one installed local-PRI arm resource
fallback from standalone to standalone/listen. When the requested ArmMeshName
is absent from loaded objects, the original DynamicLoadObject and mesh setter
can run for the listen host's local PRI. Demo/local identity, replication/cache
gates and the original180-second character watchdog stay intact. Full byte-mode
and local/demo route checks are in `reports/arm-fallback-candidate-verification.json`;
the actual watchdog evidence is `reports/character-processing-watchdog-static.json`.
Only a playable target PVE world satisfies this experiment.

`build_preload_gate_diagnostics.py` retains the current functional candidate
and samples the original native replication-ready and texture-ready queries.
Key-239 now contains only two bits (ready/cache), with PlayerID as item. The
early PBP snapshot is removed; an existing two-log budget places the same
helper after StartProcessing's Cache/Async calls and before BeginProcess, via
checked `TGPC(PRI.Owner)`, followed by the already-existing late Real snapshot.
The v2 helper first requires `TGPRI(PC.PRI) != None`; rejection jumps directly
to void Return, with neither query nor report reachable. Both query parameters
read the caller PC's PRI while the callee is the checked TGGRI context. Valid
TGPRI with PlayerID0 may report actual bits, but zero or mismatched identities
cannot be associated across phases. No resource gate, object, timer or flag is
changed. The v2 package hash is
`a46178b484ed972605f10ef587a8b2e9bd1d257a610fe85c917a8f11123e0fb0`.
See `reports/preload-gate-diagnostics-verification.json` for the72 valid and144
absent/wrong-PRI paths, and `reports/preload-gate-guard-correction.json` for the
rejected, never-deployed v1 safety gap. Caller context, reciprocal Owner/PRI
association and early-async-false limits remain; old key-239 masks are historical.

The a461 run observed PlayerID257 changing from ready/cache bits1 at13 seconds
to3 at180 seconds, then the same failure at183 seconds without playable HUD.
It does not establish when the cache became ready or whether the original
material-processing branch ran. `build_local_material_candidate.py` changes
only the configured ByPRI branch's standalone permission to
`(NM0 || (NM2 && sameAvatarPRI.IsLocalPlayerPRI())) && !sameAvatarPRI.bIsMMCityPlayer`.
The original demo and ready/cache alternatives, legacy UID branch, real native
material action, item removal, mesh/arm actions, watchdog and diagnostics remain.
One pure log funds the76-storage/108-VM/8-reference expansion with78 NOPs and no
new reference padding. Actual hash
`722e4fcf49927bdda137a74b6420373ea70c8b0347422505877c3cbf80b7588f`
passes8192 core and8192 independent truth cases plus full relocation/byte scope.
This is a single-owner functional experiment; native internals and playable
outcome remain unverified. See `reports/local-material-candidate-verification.json`
and `reports/local-material-route-rationale.json`.

The722 real run retained the same180-second callbacks/183-second failure and
returned to the room without HUD. Related AD43/PVE script tables contain no
override of the relevant character-processing functions, so the next bounded
diagnostic reads the actual route inputs. `build_character_route_diagnostics.py`
uses the exact722 base artifact once, rather than rebuilding the full chain.
It changes only ShowMoveStats and StartProcessing; hash
`22dbe984871165948d66f011d02f21ea70b10aa76e8e43e41b85365d5b52ede2`
has251 differing bytes. Key-239/itemPlayerID now means bit0 actual ByPRI selector,
bit1 the same PC.PRI.IsLocalPlayerPRI; timer and queue length are not sampled.
Both TGPRI and TGGRI must pass typed entry guards, so missing/wrong contexts do
not query/report. Start's existing diagnostic block moves after the original
BeginProcess call; original Cache/Async/Begin order, late call and all functional
722 bytes stay intact. A post-Begin report proves the call returned, not that
Begin reached its append/timer tail. Core216 and independent216 paths pass;
engine outcome is pending. See `reports/character-route-diagnostics-verification.json`
and `reports/character-route-rationale.json`.
