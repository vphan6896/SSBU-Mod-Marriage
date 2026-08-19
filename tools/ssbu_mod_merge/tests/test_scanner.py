import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from ssbu_mod_merge.scanner import build_report, prcxml_assignments, redact_report_paths, scan_mods, xmsbt_entries
from ssbu_mod_merge.semantic_merge import binary_delta, hash40, leaf_nodes, merge_assignments, remove_xmsbt_labels, write_full_prc_xml
from ssbu_mod_merge.slot_audit import audit_slots
from ssbu_mod_merge.slot_remap_plan import build_remap_plan
from ssbu_mod_merge.slot_remap_apply import clone_config_slot, ensure_fighter_slots, remove_vanilla_source_file_group, update_fighter_slot_count
from ssbu_mod_merge.root_integration import build_root_integration_plan, stage_root_integration, transform_string
import xml.etree.ElementTree as ET


class ScannerTests(unittest.TestCase):
    REPOSITORY_ROOT = Path(__file__).resolve().parents[3]
    def test_xmsbt_utf16(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "msg_name.xmsbt"
            path.write_text('<xmsbt><entry label="hero"><text>Hero</text></entry></xmsbt>', encoding="utf-16")
            self.assertEqual({"hero": "Hero"}, xmsbt_entries(path))

    def test_xmsbt_uses_bom_when_declaration_is_wrong(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "msg_name.xmsbt"
            payload = '<?xml version="1.0" encoding="utf-8"?><xmsbt><entry label="hero"><text>Hero</text></entry></xmsbt>'
            path.write_text(payload, encoding="utf-16")
            self.assertEqual({"hero": "Hero"}, xmsbt_entries(path))

    def test_prcxml_ignores_dummy_placeholders(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "ui_chara_db.prcxml"
            path.write_text(
                '<struct><list hash="db_root"><hash40 index="0">dummy</hash40>'
                '<struct index="20"><byte hash="n11_index">3</byte></struct></list></struct>',
                encoding="utf-8",
            )
            values = prcxml_assignments(path)
            self.assertEqual(1, len(values))
            self.assertEqual("3", next(iter(values.values())))

    def test_report_detects_binary_collision_and_never_writes_sources(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            mods = root / "mods"
            base = root / "base"
            for name, payload in (("A", b"one"), ("B", b"two")):
                target = mods / name / "ui/message/msg_name.msbt"
                target.parent.mkdir(parents=True)
                target.write_bytes(payload)
            base.mkdir()
            (base / "msg_name.msbt").write_bytes(b"base")
            before = [(p, p.read_bytes()) for p in mods.rglob("*") if p.is_file()]
            report = build_report(mods, base)
            after = [(p, p.read_bytes()) for p in mods.rglob("*") if p.is_file()]
            self.assertEqual(before, after)
            self.assertEqual(0, report["write_operations"])
            self.assertEqual("full_replacement_collision", report["collisions"][0]["classification"])

    def test_shareable_report_redacts_host_paths(self):
        report = {
            "mods_root": "private/mods", "base_root": "private/base",
            "base_files": {"msg_name.msbt": {"source": "private/base/msg_name.msbt"}},
            "files": [{"mod": "Synthetic", "path": "ui/message/msg_name.xmsbt", "source": "private/mods/Synthetic/file"}],
            "external_tools": {"converter": "private/bin/converter"},
        }
        redacted = redact_report_paths(report)
        self.assertEqual("$MODS_ROOT", redacted["mods_root"])
        self.assertNotIn("private", json.dumps(redacted))
        self.assertEqual("private/mods", report["mods_root"])

    def test_semantic_xmsbt_conflict(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            mods = root / "mods"
            base = root / "base"
            base.mkdir()
            for name, value in (("A", "Alpha"), ("B", "Beta")):
                target = mods / name / "ui/message/msg_name.xmsbt"
                target.parent.mkdir(parents=True)
                target.write_text(
                    f'<xmsbt><entry label="same"><text>{value}</text></entry></xmsbt>', encoding="utf-16"
                )
            report = build_report(mods, base)
            self.assertEqual(1, len(report["semantic_patch_conflicts"]))

    def test_hash40_normalizes_symbolic_prc_hashes(self):
        self.assertEqual("0x072A5A6784", hash40("db_root"))

    def test_prc_symbolic_and_numeric_paths_match(self):
        symbolic = ET.fromstring('<struct><list hash="db_root"><byte hash="color_num">12</byte></list></struct>')
        numeric = ET.fromstring('<struct><list hash="0x072A5A6784"><byte hash="0x090CE65AE1">8</byte></list></struct>')
        self.assertEqual(set(leaf_nodes(symbolic)), set(leaf_nodes(numeric)))
        self.assertEqual(1, len(binary_delta(numeric, symbolic)))

    def test_merge_assignments_reports_only_competing_values(self):
        merged, conflicts = merge_assignments([("A", {"x": "1", "y": "2"}), ("B", {"x": "1", "y": "3"})])
        self.assertEqual({"x": "1"}, merged)
        self.assertEqual(["y"], list(conflicts))

    def test_full_prc_writer_inserts_patch_only_field(self):
        base = ET.fromstring('<struct><list hash="db_root"><struct index="1"><byte hash="color_num">8</byte></struct></list></struct>')
        patch = ET.fromstring('<struct><list hash="db_root"><struct index="1"><byte hash="n08_index">0</byte></struct></list></struct>')
        patch_nodes = leaf_nodes(patch)
        with tempfile.TemporaryDirectory() as temp:
            output = Path(temp) / "merged.xml"
            write_full_prc_xml(base, {key: node.text for key, node in patch_nodes.items()}, patch_nodes, output)
            merged = output.read_text(encoding="utf-8")
            self.assertIn('hash="0x09D760DCEE"', merged)

    def test_slot_audit_distinguishes_vanilla_and_extra_slots(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "mods/A/fighter/mario/model/body/c01").mkdir(parents=True)
            (root / "mods/A/fighter/mario/model/body/c01/model.numdlb").write_bytes(b"x")
            (root / "mods/B").mkdir(parents=True)
            (root / "mods/B/config.json").write_text('{"new-dir-infos":["fighter/mario/c11"]}', encoding="utf-8")
            xml = root / "db.xml"
            xml.write_text('<struct><list><struct><string hash="0x0771179CD6">mario</string><byte hash="0x090CE65AE1">12</byte></struct></list></struct>', encoding="utf-8")
            report = audit_slots(root / "mods", xml)
            by_mod = {entry["mod"]: entry for entry in report["entries"]}
            self.assertFalse(by_mod["A"]["preserves_all_original_slots"])
            self.assertTrue(by_mod["B"]["preserves_all_original_slots"])
            self.assertEqual([], by_mod["B"]["potentially_unreachable_slots"])

    def test_nested_package_root_and_bntx_portrait_are_detected(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            wrapped = root / "mods/Wrapped Package/Actual Mod"
            model = wrapped / "fighter/mario/model/body/c01/model.numdlb"
            portrait = wrapped / "ui/replace/chara/chara_1/chara_1_mario_01.bntx"
            model.parent.mkdir(parents=True)
            portrait.parent.mkdir(parents=True)
            model.write_bytes(b"synthetic")
            portrait.write_bytes(b"BNTXsynthetic")
            xml = root / "db.xml"
            xml.write_text('<struct><list><struct><string hash="0x0771179CD6">mario</string><byte hash="0x090CE65AE1">8</byte></struct></list></struct>', encoding="utf-8")
            report = audit_slots(root / "mods", xml)
            entry = report["entries"][0]
            self.assertEqual("Actual Mod", entry["nested_package_root"])
            self.assertEqual([1], entry["css_portrait_slots"])
            self.assertEqual([], entry["missing_css_portrait_slots"])

    def test_scanner_canonicalizes_nested_shared_file_path(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "mods"
            target = root / "Wrapped/Inner/ui/message/msg_name.xmsbt"
            target.parent.mkdir(parents=True)
            target.write_text('<xmsbt><entry label="hero"><text>Hero</text></entry></xmsbt>', encoding="utf-16")
            files = scan_mods(root)
            self.assertEqual("ui/message/msg_name.xmsbt", files[0].path)

    def test_remap_plan_skips_auxiliary_only_group(self):
        audit = {"entries": [{
            "mod": "Result Effect", "fighter": "mario", "vanilla_replacements": [0],
            "extra_slots": [], "installed_color_num": 8, "classification": "auxiliary_only",
        }]}
        with tempfile.TemporaryDirectory() as temp:
            self.assertEqual([], build_remap_plan(audit, Path(temp))["fighters"])

    def test_journaled_deployment_is_dry_run_first_and_reversible(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            mods, overlay, backup = root / "mods", root / "overlay", root / "backup"
            active = mods / "Synthetic Mod/data.bin"
            staged = overlay / "Synthetic Mod/data.bin"
            active.parent.mkdir(parents=True)
            staged.parent.mkdir(parents=True)
            active.write_bytes(b"original")
            staged.write_bytes(b"replacement")
            deploy = self.REPOSITORY_ROOT / "tools/deploy_corrective_slots.py"
            rollback = self.REPOSITORY_ROOT / "tools/rollback_slot_deployment.py"
            base = [sys.executable, str(deploy), "--mods", str(mods), "--overlay", str(overlay), "--backup", str(backup)]
            subprocess.run(base, check=True, capture_output=True, text=True)
            self.assertEqual(b"original", active.read_bytes())
            self.assertFalse((backup / "deployment-journal.json").exists())
            subprocess.run(base + ["--apply"], check=True, capture_output=True, text=True)
            self.assertEqual(b"replacement", active.read_bytes())
            journal = json.loads((backup / "deployment-journal.json").read_text(encoding="utf-8"))
            self.assertEqual("complete", journal["status"])
            self.assertEqual("installed", journal["operations"][0]["status"])
            rollback_base = [sys.executable, str(rollback), "--mods", str(mods), "--backup", str(backup)]
            subprocess.run(rollback_base, check=True, capture_output=True, text=True)
            self.assertEqual(b"replacement", active.read_bytes())
            subprocess.run(rollback_base + ["--apply"], check=True, capture_output=True, text=True)
            self.assertEqual(b"original", active.read_bytes())

    def test_remove_xmsbt_labels_preserves_other_entries(self):
        with tempfile.TemporaryDirectory() as temp:
            source = Path(temp) / "source.xmsbt"
            output = Path(temp) / "output.xmsbt"
            source.write_text('<xmsbt><entry label="hero"><text>Custom Hero</text></entry><entry label="rival"><text>Custom Rival</text></entry></xmsbt>', encoding="utf-16")
            self.assertEqual(1, remove_xmsbt_labels(source, output, {"hero"}))
            self.assertEqual({"rival": "Custom Rival"}, xmsbt_entries(output))

    def test_remap_plan_avoids_preexisting_extra_slots(self):
        audit = {"entries": [
            {"mod": "A", "fighter": "mario", "vanilla_replacements": [0, 1], "extra_slots": [], "installed_color_num": 8},
            {"mod": "B", "fighter": "mario", "vanilla_replacements": [], "extra_slots": [8, 10], "installed_color_num": 11},
        ]}
        with tempfile.TemporaryDirectory() as temp:
            plan = build_remap_plan(audit, Path(temp))
        mappings = plan["fighters"][0]["mappings"]
        self.assertEqual([(0, 9), (1, 11)], [(m["source_slot"], m["target_slot"]) for m in mappings])
        self.assertEqual(12, plan["fighters"][0]["required_color_num"])

    def test_clone_config_slot_adds_target_without_removing_template(self):
        config = {"new-dir-infos": ["fighter/dolly/c11"], "new-dir-infos-base": {}, "share-to-vanilla": {"fighter/dolly/model/body/c00/a": ["fighter/dolly/model/body/c11/a"]}, "share-to-added": {}, "new-dir-files": {"fighter/dolly/c11": ["fighter/dolly/model/body/c11/a"]}}
        result = clone_config_slot(config, "dolly", 11, 18)
        self.assertIn("fighter/dolly/c18", result["new-dir-infos"])
        self.assertIn("fighter/dolly/c11", result["new-dir-infos"])
        self.assertIn("fighter/dolly/model/body/c18/a", result["share-to-vanilla"]["fighter/dolly/model/body/c00/a"])

    def test_remove_vanilla_source_file_group_preserves_reslotted_bucket(self):
        config = {"new-dir-files": {
            "fighter/roy/c01": ["fighter/roy/model/body/c01/model.numdlb"],
            "fighter/roy/c09": ["fighter/roy/model/body/c09/model.numdlb"],
        }}
        self.assertTrue(remove_vanilla_source_file_group(config, "roy", 1))
        self.assertNotIn("fighter/roy/c01", config["new-dir-files"])
        self.assertIn("fighter/roy/c09", config["new-dir-files"])

    def test_update_fighter_slot_count(self):
        with tempfile.TemporaryDirectory() as temp:
            source, output = Path(temp) / "in.xml", Path(temp) / "out.xml"
            source.write_text('<struct><list><struct><string hash="0x0771179CD6">dolly</string><byte hash="0x090CE65AE1">18</byte></struct></list></struct>', encoding="utf-8")
            update_fighter_slot_count(source, "dolly", 19, 18, output)
            text = output.read_text(encoding="utf-8")
            self.assertIn(">19</byte>", text)
            self.assertIn(hash40("c18_index"), text)
            self.assertIn(hash40("c18_group"), text)

    def test_ensure_fighter_slots_writes_index_and_group(self):
        with tempfile.TemporaryDirectory() as temp:
            source, output = Path(temp) / "in.xml", Path(temp) / "out.xml"
            source.write_text('<struct><list><struct><string hash="0x0771179CD6">cloud</string><byte hash="0x090CE65AE1">8</byte></struct></list></struct>', encoding="utf-8")
            ensure_fighter_slots(source, "cloud", 9, [8], output)
            text = output.read_text(encoding="utf-8")
            self.assertIn(hash40("c08_index"), text)
            self.assertIn(hash40("c08_group"), text)
            self.assertNotIn(hash40("n08_index"), text)

    def test_root_integration_requires_every_slot_gate_and_stages_without_source_writes(self):
        manifest = {
            "source_character": "customhero", "root_fighter": "rootfighter",
            "mappings": [
                {"source_slot": 64, "target_slot": 8, "source_ui_index": 0, "target_ui_index": 8},
                {"source_slot": 65, "target_slot": 9, "source_ui_index": 1, "target_ui_index": 9},
            ],
            "required_runtime_files": ["plugin.nro"],
            "runtime_gate": {"type": "marker", "relative_pattern": "fighter/{root_fighter}/model/body/c{source_slot:02d}/customhero.marker"},
            "portraits": {"required_classes": [1]},
        }
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            mod, staged = root / "mod", root / "staged"
            mod.mkdir()
            (mod / "plugin.nro").write_bytes(b"runtime")
            narration = mod / "sound/bank/narration/custom.idsp"
            narration.parent.mkdir(parents=True)
            narration.write_bytes(b"voice")
            config = {"new-dir-files": {"fighter/rootfighter/c64": ["fighter/rootfighter/model/body/c64/model.numdlb"]}}
            (mod / "config.json").write_text(json.dumps(config), encoding="utf-8")
            for source_slot, ui_index in ((64, 0), (65, 1)):
                marker = mod / f"fighter/rootfighter/model/body/c{source_slot:02d}/customhero.marker"
                portrait = mod / f"ui/replace/chara/chara_1/chara_1_customhero_{ui_index:02d}.bntx"
                marker.parent.mkdir(parents=True)
                portrait.parent.mkdir(parents=True, exist_ok=True)
                marker.write_bytes(b"gate")
                portrait.write_bytes(b"BNTXsynthetic")
            before = {path.relative_to(mod): path.read_bytes() for path in mod.rglob("*") if path.is_file()}
            plan = build_root_integration_plan(mod, manifest)
            self.assertTrue(plan["safe_to_stage"])
            self.assertEqual(["fighter/rootfighter/c64"], plan["stale_source_config_groups"])
            self.assertEqual(["sound/bank/narration/custom.idsp"], plan["shared_files"])
            staged_plan = stage_root_integration(mod, staged, manifest, plan)
            self.assertEqual("staged", staged_plan["staging_output"])
            after = {path.relative_to(mod): path.read_bytes() for path in mod.rglob("*") if path.is_file()}
            self.assertEqual(before, after)
            self.assertTrue((staged / "fighter/rootfighter/model/body/c08/customhero.marker").is_file())
            self.assertTrue((staged / "ui/replace/chara/chara_1/chara_1_rootfighter_08.bntx").is_file())
            staged_config = json.loads((staged / "config.json").read_text(encoding="utf-8"))
            self.assertIn("fighter/rootfighter/c08", staged_config["new-dir-files"])

    def test_root_integration_blocks_an_ungated_slot(self):
        manifest = {
            "source_character": "customhero", "root_fighter": "rootfighter",
            "mappings": [{"source_slot": 64, "target_slot": 8}],
            "runtime_gate": {"type": "marker", "relative_pattern": "fighter/{root_fighter}/model/body/c{source_slot:02d}/customhero.marker"},
        }
        with tempfile.TemporaryDirectory() as temp:
            mod = Path(temp)
            (mod / "config.json").write_text("{}", encoding="utf-8")
            plan = build_root_integration_plan(mod, manifest)
            self.assertFalse(plan["safe_to_stage"])
            self.assertIn("Missing slot-gate marker", plan["blockers"][0])

    def test_root_integration_blocks_runtime_that_registers_custom_css_entry(self):
        manifest = {
            "source_character": "customhero", "root_fighter": "rootfighter",
            "mappings": [{"source_slot": 64, "target_slot": 8}],
            "runtime_gate": {"type": "marker", "relative_pattern": "fighter/{root_fighter}/model/body/c{source_slot:02d}/customhero.marker"},
        }
        with tempfile.TemporaryDirectory() as temp:
            mod = Path(temp)
            (mod / "config.json").write_text("{}", encoding="utf-8")
            marker = mod / "fighter/rootfighter/model/body/c64/customhero.marker"
            marker.parent.mkdir(parents=True)
            marker.write_bytes(b"gate")
            (mod / "plugin.nro").write_bytes(
                b"ui_chara_customhero\0original_ui_chara_hash\0color_start_index"
            )
            plan = build_root_integration_plan(mod, manifest)
            self.assertFalse(plan["safe_to_stage"])
            self.assertEqual(["plugin.nro"], plan["css_registering_runtime_files"])
            self.assertTrue(any("dedicated custom CSS entry" in blocker for blocker in plan["blockers"]))

    def test_root_integration_token_rewrite_does_not_touch_longer_numbers(self):
        manifest = {"source_character": "hero", "root_fighter": "mario", "mappings": [{"source_slot": 6, "target_slot": 8, "source_ui_index": 0, "target_ui_index": 8}]}
        self.assertEqual("c08/c060/chara_1_mario_08.bntx", transform_string("c06/c060/chara_1_hero_00.bntx", manifest))


if __name__ == "__main__":
    unittest.main()
