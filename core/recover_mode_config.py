"""Read only the map/mode evidence needed for the AD34 experiment.

Reuses the installation's existing container decoder without calling its
patching entry point. It writes selected evidence, never the complete config.
"""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).parent / "deps"))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("game_root", type=Path)
    p.add_argument("--output", type=Path, required=True)
    a = p.parse_args()
    decoder = a.game_root / "rate_tool/rate_switch.py"
    source = a.game_root / "Client/TGame/Config/DefaultEngine.ini"
    spec = importlib.util.spec_from_file_location("readonly_f4_decoder", decoder)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    encrypted = source.read_bytes()
    raw = module.decrypt_container(encrypted)
    text = raw.decode("utf-16")
    evidence = []
    for line_number, line in enumerate(text.splitlines(), 1):
        if ("TGMapMappings" in line and re.search(r"MapId\s*=\s*457\b",line)
                or "TGMatchTypeMappings" in line and re.search(r"MatchTypeId\s*=\s*260\b",line)
                or line.startswith("TGPVESubModeTypeMappings=")):
            evidence.append({"line":line_number,"text":line})
    result = {"source":str(source), "source_sha256":hashlib.sha256(encrypted).hexdigest(),
              "decoder_source":str(decoder), "decoder_sha256":hashlib.sha256(decoder.read_bytes()).hexdigest(),
              "map":"AD34-Capital_340_Main", "map_index":270, "map_id":457,
              "mode_id":260,"ordinary_submode_id":4097,"heroic_submode_id":4099,
              "evidence":evidence, "level":"static configuration evidence; not multiplayer validation"}
    if len(evidence) != 3:
        raise ValueError("Expected exact map/mode/submode evidence not found")
    a.output.parent.mkdir(parents=True,exist_ok=True)
    a.output.write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding="utf-8")
    print(f"Recorded 3 selected configuration lines in {a.output}")


if __name__ == "__main__":
    main()
