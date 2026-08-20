import json
import tempfile
import unittest
from pathlib import Path

from scope_fighter_effects import apply_entry, plan_entry


class ScopeFighterEffectsTests(unittest.TestCase):
    def test_scopes_and_registers_effect(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            mods = root / "mods"
            mod = mods / "Character"
            effect = mod / "effect" / "fighter" / "ike" / "ef_ike.eff"
            effect.parent.mkdir(parents=True)
            effect.write_bytes(b"effect")
            (mod / "config.json").write_text('{"new-dir-files": {}}', encoding="utf-8")
            entry = plan_entry(mods, {"mod": "Character", "fighter": "ike", "slots": [104, 105]})
            backup = root / "backup"
            backup.mkdir()
            apply_entry(mods, backup, entry)
            self.assertFalse(effect.exists())
            self.assertEqual((effect.parent / "ef_ike_c104.eff").read_bytes(), b"effect")
            config = json.loads((mod / "config.json").read_text(encoding="utf-8"))
            self.assertIn("effect/fighter/ike/ef_ike_c105.eff", config["new-dir-files"]["fighter/ike/c105"])
            self.assertTrue((backup / "mods" / "Character" / "effect" / "fighter" / "ike" / "ef_ike.eff").exists())


if __name__ == "__main__":
    unittest.main()
