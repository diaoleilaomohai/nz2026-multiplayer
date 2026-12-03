"""Run the compiled CLI against real-file dry runs and rejected configurations.

Never starts the bundled client entry or game; no network is used by these cases.
"""
from pathlib import Path
import hashlib
import json
import subprocess
import tempfile
import sys

root = Path(__file__).resolve().parents[1]
cli = root / 'bin' / 'nz26-player-cli.exe'
game = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(r'E:\夸克\NZ2026\本体\NZ26')
base = dict(ServerIPv4='26.23.45.67', RolePort=55105, ZonePort=55106,
            PanelPort=55180, Account='联调玩家_2', Nickname='测试名字', GameRoot=str(game))
results = []

with tempfile.TemporaryDirectory(prefix='nz26-cli-verification-') as directory:
    config = Path(directory) / '中文 空格.json'

    def run(name, settings, expected, *extra):
        config.write_text(json.dumps(settings, ensure_ascii=False), encoding='utf-8')
        result = subprocess.run([str(cli), '--dry-run', '--config', str(config), *extra],
                                capture_output=True, encoding='utf-8', timeout=20)
        ok = (result.returncode == 0) == expected
        results.append(dict(name=name, passed=ok, exit_code=result.returncode,
                            stdout=result.stdout.strip(), stderr=result.stderr.strip()))

    run('valid Unicode identity and game-root normalization', base, True)
    for name, update in [
        ('reject invalid IPv4', dict(ServerIPv4='26.23.45.999')),
        ('reject host injection', dict(ServerIPv4='26.1.2.3 & calc.exe')),
        ('reject zero port', dict(RolePort=0)),
        ('reject duplicated ports', dict(ZonePort=55105)),
        ('reject identity argument injection', dict(Account='player -uin 1')),
        ('reject missing game', dict(GameRoot=str(Path(directory) / 'missing'))),
        ('reject overlong UTF8 nickname', dict(Nickname='名' * 11)),
    ]:
        run(name, dict(base, **update), False)
    run('reject unknown CLI argument', base, False, '--not-a-real-option')
    config.write_text('{broken JSON', encoding='utf-8')
    broken = subprocess.run([str(cli), '--dry-run', '--config', str(config)],
                            capture_output=True, encoding='utf-8', timeout=20)
    results.append(dict(name='reject corrupt JSON', passed=broken.returncode != 0,
                        exit_code=broken.returncode, stderr=broken.stderr.strip()))

report = dict(status='passed' if all(item['passed'] for item in results) else 'failed',
              cases=results, game_or_entry_launched=False, network_used=False,
              cli_sha256=hashlib.sha256(cli.read_bytes()).hexdigest())
target = root.parent / 'reports' / 'launcher-cli-verification.json'
target.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
print(json.dumps({'status':report['status'], 'cases':len(results), 'report':str(target)}, ensure_ascii=False))
raise SystemExit(0 if report['status'] == 'passed' else 1)
