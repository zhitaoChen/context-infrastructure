import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from tools.brain import bootstrap


class BootstrapTests(unittest.TestCase):
    def test_preserves_content_and_is_idempotent(self):
        with tempfile.TemporaryDirectory() as directory, patch.dict(os.environ, {}, clear=True):
            home = Path(directory)
            root = home / "brain"
            root.mkdir()
            (root / "AGENTS.md").write_text("fixture", encoding="utf-8")
            skill = root / "integrations/pi/skills/ste-zh/SKILL.md"
            skill.parent.mkdir(parents=True)
            skill.write_text("fixture", encoding="utf-8")
            file = home / ".claude/CLAUDE.md"
            file.parent.mkdir()
            file.write_text("Existing instructions\n", encoding="utf-8")
            bootstrap.install(root, home)
            self.assertEqual(file.read_text(), "Existing instructions\n")
            result = bootstrap.install(root, home, True)
            self.assertEqual(len(result["entries"]), 6)
            self.assertTrue(file.read_text().startswith("Existing instructions\n"))
            self.assertTrue(file.with_name(file.name + ".personal-brain.bak").exists())
            self.assertFalse(any(e["changed"] for e in bootstrap.install(root, home, True)["entries"]))

    def test_pi_only_uses_device_paths_and_preserves_settings(self):
        with tempfile.TemporaryDirectory() as directory:
            home = Path(directory)
            root = home / "brain with spaces"
            skill = root / "integrations/pi/skills/ste-zh/SKILL.md"
            skill.parent.mkdir(parents=True)
            skill.touch()
            (root / "AGENTS.md").touch()
            pi = home / "custom agent"
            pi.mkdir()
            with patch.dict(os.environ, {"PI_CODING_AGENT_DIR": str(pi)}):
                instructions = pi / "AGENTS.override.md"
                instructions.write_text("Keep me\n<!-- context-infrastructure:begin -->\nold\n"
                                        "<!-- context-infrastructure:end -->\n", encoding="utf-8")
                settings = pi / "settings.json"
                original = {"skills": ["other-skill"], "enableSkillCommands": True}
                settings.write_text(json.dumps(original), encoding="utf-8")
                self.assertEqual(len(bootstrap.install(root, home, agents=["pi"])["entries"]), 2)
                self.assertEqual(json.loads(settings.read_text()), original)
                bootstrap.install(root, home, True, ["pi"])
                self.assertEqual(json.loads(settings.read_text()),
                                 {**original, "skills": ["other-skill", skill.parent.resolve().as_posix()]})
                self.assertTrue(instructions.read_text().startswith("Keep me\n" + bootstrap.START))
                self.assertFalse((home / ".claude").exists())
                self.assertFalse(any(e["changed"] for e in bootstrap.install(root, home, True, ["pi"])["entries"]))
                settings.write_text(json.dumps({"skills": ["-" + skill.parent.as_posix()]}), encoding="utf-8")
                with self.assertRaisesRegex(ValueError, "explicitly disabled"):
                    bootstrap.install(root, home, True, ["pi"])

    def test_rejects_broken_markers(self):
        for text in (bootstrap.START, bootstrap.END + bootstrap.START,
                     bootstrap.START + bootstrap.END + bootstrap.START + bootstrap.END):
            with self.assertRaises(ValueError):
                bootstrap.merge(text, "replacement")

    def test_override_and_environment_paths(self):
        with tempfile.TemporaryDirectory() as directory, patch.dict(os.environ, {}, clear=True):
            home = Path(directory)
            codex = home / ".codex"
            codex.mkdir()
            (codex / "AGENTS.override.md").touch()
            self.assertEqual(bootstrap.targets(home)["codex"].name, "AGENTS.override.md")
            with patch.dict(os.environ, {"PI_CODING_AGENT_DIR": str(home / "custom")}):
                self.assertEqual(bootstrap.targets(home)["pi"], home / "custom/AGENTS.md")


if __name__ == "__main__":
    unittest.main()
