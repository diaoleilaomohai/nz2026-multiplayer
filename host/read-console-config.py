"""Read selected console/engine configuration evidence without modifying assets."""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import re
import sys

sys.dont_write_bytecode=True
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'core'/'deps'))
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('game_root',type=Path)
args=parser.parse_args()
decoder=args.game_root/'rate_tool'/'rate_switch.py'
spec=importlib.util.spec_from_file_location('coop26_readonly_ini_decoder',decoder)
module=importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
files=['DefaultEngine.ini','DefaultEngineUDK.ini','DefaultEnginePC.ini','DefaultInput.ini','DefaultInputDefaults.ini','DefaultGearInput.ini','DefaultGame.ini']
records=[]
for name in files:
    source=args.game_root/'Client'/'TGame'/'Config'/name
    blob=source.read_bytes()
    plain=module.decrypt_container(blob)
    text=plain.decode('utf-16') if plain.startswith((b'\xff\xfe',b'\xfe\xff')) else plain.decode('utf-8','replace')
    section=''
    evidence=[]
    for line_no,line in enumerate(text.splitlines(),1):
        if line.startswith('['):section=line
        if re.search(r'Console|GameEngine|GameViewport|NetDriver|NetworkDevice|DefaultGame|StartupMap|LocalMap|ServerMap|Exec\b',line,re.I):
            evidence.append({'line':line_no,'section':section,'text':line})
    records.append({'source':str(source),'sha256':hashlib.sha256(blob).hexdigest(),'selected_evidence':evidence})
result={'level':'Read-only configuration evidence; bindings are not verified runtime interfaces.','decoder_source':str(decoder),'decoder_sha256':hashlib.sha256(decoder.read_bytes()).hexdigest(),'files':records}
target=root/'reports'/'console-config-evidence.json'
target.write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps(result,ensure_ascii=False,indent=2))
