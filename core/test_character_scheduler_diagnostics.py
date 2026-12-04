"""Verify the private scheduler snapshot candidate against its reviewed base."""
import argparse
import itertools
import json
from pathlib import Path

import build_character_scheduler_diagnostics as scheduler
import build_zone_diagnostics as zone
from inspect_local_travel import PackageView
from test_character_route_diagnostics import evaluate
from test_zone_diagnostics import control_flow, semantic
from ue3_script import Decoder


def verify(package, candidate_path):
    output, report = scheduler.build(package)
    candidate = candidate_path.read_bytes()
    base = scheduler.BASE_PATH.read_bytes()
    assert output == candidate
    assert report["candidate_sha256"] == "4c16770369c0712a731f8cbae86089ab72a735326abb498022e3f69129ea3dfe"

    helper = package.function(zone.LOCAL_HELPER)
    start = helper["script_offset"]
    end = start + helper["script_storage_size"]
    assert len(candidate) == len(base)
    assert candidate[:start] == base[:start] and candidate[end:] == base[end:]
    assert sum(a != b for a, b in zip(base[start:end], candidate[start:end])) == 59

    current = Decoder(candidate[start:end], package)
    roots = current.decode(helper["script_memory_size"])
    old = Decoder(base[start:end], package).decode(helper["script_memory_size"])
    _, _, live = control_flow(roots)
    assert [node["opcode"] for node in roots if node["memory"] in live] == [7, 7, 25, 4]
    assert roots[0]["target"] == roots[1]["target"] == roots[3]["memory"]
    assert roots[3]["children"][0]["opcode"] == 0x0b
    assert current.memory - len(current.data) == 26 * 4
    for node in current.nodes:
        if node["opcode"] in (0x12, 0x19):
            expression = node["children"][1]
            assert node["skip"] == expression["end_memory"] - expression["memory"]
    for actual, expected in zip(roots[:2], old[:2]):
        assert semantic(actual["children"][0]) == semantic(expected["children"][0])
    assert semantic(roots[2]["children"][0]) == semantic(old[2]["children"][0])
    native, old_native = (version[2]["children"][1] for version in (roots, old))
    assert native["function"] == old_native["function"]
    item, key, mask, terminator = native["children"]
    assert [semantic(node) for node in (item, key)] == [
        semantic(node) for node in old_native["children"][:2]
    ]
    assert key["value"] == -239 and terminator["opcode"] == 0x16

    def children(node, opcode, count):
        assert node["opcode"] == opcode and len(node["children"]) == count
        return node["children"]

    queue_cast, shift, _ = children(mask, 0x9e, 3)
    timer_cast, bit, _ = children(shift, 0x94, 3)
    assert bit["opcode"] == 0x24 and bit["value"] == 1
    queue_context, = children(queue_cast, 0x38, 1)
    timer_context, = children(timer_cast, 0x38, 1)
    assert queue_cast["cast"] == timer_cast["cast"] == 65
    typed_gri, getter = children(queue_context, 0x19, 2)
    raw_gri, timer = children(timer_context, 0x19, 2)
    checked_gri, = children(typed_gri, 0x2e, 1)
    assert typed_gri["object"]["index"] == 29885
    assert semantic(checked_gri) == semantic(raw_gri)
    assert [node["object"]["index"] for node in raw_gri["children"]] == [-3235, -3401]
    assert queue_context["property"]["index"] == 29699
    assert timer_context["property"]["index"] == -225
    assert getter["function"]["name"] == "IsProcessingAvatarData"
    assert getter["function"]["number"] == 0
    assert [node["opcode"] for node in getter["children"]] == [0x16]
    assert timer["function"]["name"] == "IsTimerActive"
    assert timer["function"]["number"] == 0
    assert package.object_name(-1812) == "IsTimerActive"
    timer_name, optional_object, _ = children(timer, 0x1b, 3)
    assert timer_name["name"]["name"] == "ProcessCharacterCreation"
    assert timer_name["name"]["number"] == 0 and optional_object["opcode"] == 0x4a

    getter_name = package.names.index("IsProcessingAvatarData")
    exports = [entry["index"] for entry in package.exports if entry["row"][3] == getter_name]
    assert exports == [29700]
    assert package.exports[exports[0] - 1]["row"][2] == 29885
    assert all(row[5] != getter_name for row in package.imports)
    direct_subclasses = [
        package.path_of(entry["index"]) for entry in package.exports
        if entry["row"][0] == 0 and entry["row"][1] == 29885
    ]
    assert direct_subclasses == ["TGPVPGameReplicationInfo"]
    variants = package.function_variants("TGGameReplicationInfo.IsProcessingAvatarData")
    assert len(variants) == 2
    for variant in variants:
        assert variant["script_offset"] == 0x116ea50
        assert variant["script_memory_size"] == 25
        assert variant["script"].hex() == "04973601b77300002516043a0374000053"
    first_return = Decoder(variants[0]["script"], package).decode(25)[0]
    comparison, = children(first_return, 0x04, 1)
    array_length, zero, _ = children(comparison, 0x97, 3)
    array, = children(array_length, 0x36, 1)
    assert array["object"]["name"] == "TGGameReplicationInfo.AvatarCharStatus"
    assert zero["opcode"] == 0x25

    valid = rejected = 0
    cases = itertools.product(
        ("missing", "other", "TGPRI"), ("missing", "other", "TGGRI"),
        (False, True), (0, 17, 257)
    )
    for pri_kind, gri_kind, has_world, pid in cases:
        pri = None if pri_kind == "missing" else dict(kind=pri_kind, properties={-3097: pid})
        gri = None if gri_kind == "missing" else dict(kind=gri_kind)
        world = dict(properties={-3401: gri}) if has_world else None
        env = dict(pc=dict(properties={-3265: pri, -3235: world}))
        accepted = all(evaluate(node["children"][0], env) for node in roots[:2])
        assert accepted == (pri_kind == "TGPRI" and gri_kind == "TGGRI" and has_world)
        if accepted:
            assert evaluate(item, env) == pid
            assert evaluate(raw_gri, env) is evaluate(typed_gri, env) is gri
            valid += 1
        else:
            rejected += 1
    values = {}
    for queue, timer_active in itertools.product((False, True), repeat=2):
        queue_value = dict(queue_cast, children=[{"opcode": 0x28, "value": queue}])
        timer_value = dict(timer_cast, children=[{"opcode": 0x28, "value": timer_active}])
        shifted = dict(shift, children=[timer_value, *shift["children"][1:]])
        expression = dict(mask, children=[queue_value, shifted, mask["children"][-1]])
        values[f"{str(queue).lower()},{str(timer_active).lower()}"] = evaluate(expression, {})
    assert list(values.values()) == [0, 2, 1, 3]
    return {
        "passed": True,
        "candidate_sha256": report["candidate_sha256"],
        "changed_bytes_in_show_helper": 59,
        "guard_acceptances": valid,
        "guard_rejections": rejected,
        "queue_timer_values": values,
        "getter_export_indices": exports,
        "getter_same_name_import_count": 0,
        "visible_direct_subclasses": direct_subclasses,
        "getter_table_variants": [hex(variant["table_offset"]) for variant in variants],
        "getter_physical_script_offset": "0x116ea50",
        "scope": "Offline script and visible UTGame tables. In-engine dispatch, native optional target behavior, and report delivery are untested."
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("candidate", type=Path)
    args = parser.parse_args()
    print(json.dumps(verify(PackageView(args.source), args.candidate), indent=2))
