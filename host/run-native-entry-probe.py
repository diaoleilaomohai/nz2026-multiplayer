"""Bounded native command using the shipped launcher's real handoff mapping."""
from pathlib import Path
import json
import os
import ctypes
import shutil
import subprocess
import sys
import time

root = Path(__file__).resolve().parents[1]
if not ctypes.windll.shell32.IsUserAnAdmin():
    raise SystemExit('Administrator PowerShell 7 context required. Use reviewed admin-baseline.ps1; no permissions workaround is applied.')
pwsh = os.environ.get('COOP26_PWSH') or shutil.which('pwsh.exe')
if not pwsh:
    raise SystemExit('PowerShell 7 executable not found')
major = subprocess.run([pwsh, '-NoProfile', '-Command', '$PSVersionTable.PSVersion.Major'], capture_output=True, text=True, check=True).stdout.strip()
if not major.isdigit() or int(major) < 7:
    raise SystemExit('PowerShell 7 or newer is required')
instance = root / 'sandbox' / 'host-pve-01'
sys.path.insert(0, str(root / 'core'))
from probe_engine_command import udp_owners, log_evidence, read_log

env = os.environ.copy()
env.update(NZ_GAME_ROOT=str(instance), NZ_NATIVE_SANDBOX_ROOT=str(instance),
           TEMP=str(instance / 'Temp'), TMP=str(instance / 'Temp'))
env.pop('__COMPAT_LAYER', None)
map_name = 'AD34-Capital_340_Main'
port = 55108
mode = sys.argv[1] if len(sys.argv) > 1 else 'server'
if mode not in ('server', 'normal'):
    raise SystemExit('Expected server or normal')
tag = sys.argv[2] if len(sys.argv) > 2 else 'baseline'
if not tag.replace('-', '').isalnum():
    raise SystemExit('Invalid report tag')
native_log = instance / 'Logs' / f'ad34-entry-{mode}-{tag}.log'
native_log.unlink(missing_ok=True)
url = f'{map_name}?Port={port}?ModeId=260?MapId=457?SubModeId=4097?Flags=0'
argv = [str(instance / 'client-entry.exe'), '-game-root', str(instance / 'Client'),
        '-server', '127.0.0.1', '-port', '55105', '-uin', '424242', '-wait=true', '--']
if mode == 'server':
    argv += ['server', url, '-unattended', '-nosound', f'-abslog={native_log}']
else:
    argv += ['-windowed', '-ResX=1280', '-ResY=720']
    if tag != 'minimal-rootcwd':
        argv += ['-nosound', f'-abslog={native_log}']
report = {'map': map_name, 'mode': 260, 'submode': 4097, 'map_id': 457, 'probe_mode': mode,
          'argv': argv, 'compatibility_layer': None,
          'native_multiplayer_verified': False, 'samples': []}
started = time.monotonic()
stdout = instance / 'Logs' / f'ad34-entry-{mode}-{tag}-stdout.log'
with stdout.open('wb') as stream:
    entry = subprocess.Popen(argv, env=env, cwd=instance if tag == 'minimal-rootcwd' else instance / 'Client' / 'Binaries' / 'Win64',
                             stdout=stream, stderr=subprocess.STDOUT, creationflags=subprocess.CREATE_NO_WINDOW)
    report['launcher_pid'] = entry.pid
    try:
        while time.monotonic() - started < 65:
            owners = sorted(udp_owners(port))
            report['samples'].append({'seconds': round(time.monotonic()-started, 2), 'udp_owners': owners})
            if entry.poll() is not None:
                break
            time.sleep(1)
        report['launcher_exit_code'] = entry.poll()
        report['elapsed_seconds'] = round(time.monotonic()-started, 2)
        report['log_evidence'] = log_evidence(read_log(native_log), map_name)
    finally:
        # Only this launcher and children it created may be stopped.
        if entry.poll() is None:
            subprocess.run([pwsh, '-NoProfile', '-Command',
                            '$p=Get-CimInstance Win32_Process | Where-Object { $_.ParentProcessId -eq ' + str(entry.pid) +
                            ' -and $_.ExecutablePath -and $_.ExecutablePath.StartsWith("' + str(instance) + '\\") }; '
                            '$p | ForEach-Object { Stop-Process -Id $_.ProcessId }; Stop-Process -Id ' + str(entry.pid)], check=False)
            entry.wait(timeout=10)
report['launcher_stdout'] = stdout.read_text(encoding='utf-8', errors='replace')
(root / 'reports' / f'native-ad34-entry-{mode}-{tag}.json').write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding='utf-8')
print(json.dumps(report, indent=2, ensure_ascii=False))
