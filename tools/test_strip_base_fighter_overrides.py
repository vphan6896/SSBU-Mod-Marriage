import tempfile
import unittest
from pathlib import Path, PurePosixPath

from strip_base_fighter_overrides import apply_plan, build_plan, classify


class StripBaseFighterOverridesTests(unittest.TestCase):
    def test_classification_preserves_slot_scoped_effects(self):
        self.assertEqual(
            classify(PurePosixPath("effect/fighter/ike/ef_ike.eff"), "ike"),
            "unscoped_effect_archive",
        )
        self.assertEqual(
            classify(PurePosixPath("effect/fighter/ike/trail/tex_ike_sword1.nutexb"), "ike"),
            "shared_trail_asset",
        )
        self.assertIsNone(classify(PurePosixPath("effect/fighter/ike/ef_ike_c08.eff"), "ike"))
        self.assertIsNone(classify(PurePosixPath("fighter/ike/motion/body/c120/update.prc"), "ike"))

    def test_apply_backs_up_before_removal(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            mods = root / "mods"
            source = mods / "Skin" / "effect" / "fighter" / "ike" / "ef_ike.eff"
            source.parent.mkdir(parents=True)
            source.write_bytes(b"effect")
            manifest = {
                "fighter": "ike",
                "remove": [{"mod": "Skin", "paths": ["effect/fighter/ike/ef_ike.eff"]}],
            }
            plan = build_plan(mods, manifest)
            backup = root / "backup"
            apply_plan(mods, backup, plan)
            self.assertFalse(source.exists())
            self.assertEqual(
                (backup / "mods" / "Skin" / "effect" / "fighter" / "ike" / "ef_ike.eff").read_bytes(),
                b"effect",
            )


if __name__ == "__main__":
    unittest.main()
