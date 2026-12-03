"""Run one bounded native PVE probe entirely in the prepared isolated runtime."""
from pathlib import Path
import json
import os
import ctypes
import shutil
import subprocess
import sys

root = Path(__file__).resolve().parents[1]
if not ctypes.windll.shell32.IsUserAnAdmin():
    raise SystemExit('Administrator context required. Use reviewed admin-baseline.ps1; no permissions workaround is applied.')
instance = root / 'sandbox' / 'host-pve-01'
helper = instance / 'nz-re' / 'probe_engine_command.py'
shutil.copy2(root / 'core' / 'probe_engine_command.py', helper)
env = os.environ.copy()
env.update(NZ_GAME_ROOT=str(instance), NZ_NATIVE_SANDBOX_ROOT=str(instance),
           TEMP=str(instance / 'Temp'), TMP=str(instance / 'Temp'))
env.pop('__COMPAT_LAYER', None)
map_name = 'AD34-Capital_340_Main'
port = 55108
native_log = instance / 'Logs' / 'ad34-native.log'
url = f'{map_name}?Port={port}?ModeId=260?SubModeId=4097?Flags=0'
argv = [sys.executable, '-X', 'utf8', str(helper), '--server-mode', '--seconds', '65',
        '--startup-timeout', '52', '--game-root', str(instance),
        '--command', f'server {url} -unattended -nosound -abslog={native_log}',
        '--startup-url', f'{map_name}?listen?MaxPlayers=8?Port={port}?ModeId=260?SubModeId=4097?Flags=0',
        '--role-port', '55105', '--ds-port', str(port), '--native-log', str(native_log),
        '--ready-file', str(instance / 'Logs' / 'ad34-native.ready.json'),
        '--stop-file', str(instance / 'Logs' / 'ad34-native.stop'),
        '--parent-pid', str(os.getpid())]
report = {'map': map_name, 'mode': 260, 'submode': 4097, 'map_id': None,
          'map_id_note': 'Map package is present. Resource map ID is not yet recovered.',
          'argv': argv, 'compatibility_layer': None, 'native_multiplayer_verified': False}
result = subprocess.run(argv, env=env, cwd=instance / 'Server', capture_output=True, timeout=85)
report.update(exit_code=result.returncode, stdout=result.stdout.decode('utf-8', 'replace'),
              stderr=result.stderr.decode('utf-8', 'replace'))
(root / 'reports' / 'native-ad34-probe.json').write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding='utf-8')
print(json.dumps(report, indent=2, ensure_ascii=False))
raise SystemExit(result.returncode)
