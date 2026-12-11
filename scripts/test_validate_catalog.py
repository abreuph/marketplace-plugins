import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import validate_catalog as validator


class CatalogTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        (self.root / ".bithub-plugin").mkdir()
        self.entries = []
        self.manifest()

    def manifest(self):
        (self.root / ".bithub-plugin/marketplace.json").write_text(json.dumps({"name": "bithub-plugins", "plugins": self.entries}), encoding="utf-8")

    def plugin(self):
        path = self.root / "plugins/demo"
        path.mkdir(parents=True)
        (path / "SKILL.md").write_text("# Apenas dados", encoding="utf-8")
        self.entries = [{"name": "demo", "version": "1.0.0", "source": "./plugins/demo"}]
        self.manifest()
        return path

    def test_empty_and_valid(self):
        self.assertEqual(validator.validate(self.root), (0, 0))
        self.plugin()
        self.assertEqual(validator.validate(self.root), (1, 1))

    def test_sensitive_and_excluded(self):
        path = self.plugin()
        for name in (".env.production", "private.key", "credentials.json", ".git", "node_modules"):
            with self.subTest(name=name):
                blocked = path / name
                blocked.write_text("secret", encoding="utf-8")
                with self.assertRaises(ValueError):
                    validator.validate(self.root)
                blocked.unlink()

    def test_source_and_duplicate(self):
        self.plugin()
        self.entries[0]["source"] = "../outside"
        self.manifest()
        with self.assertRaises(ValueError):
            validator.validate(self.root)
        self.entries[0]["source"] = "./plugins/demo"
        self.entries.append(dict(self.entries[0]))
        self.manifest()
        with self.assertRaises(ValueError):
            validator.validate(self.root)

    def test_limits(self):
        self.plugin()
        for setting, value in (("MAX_FILES", 0), ("MAX_BYTES", 0), ("MAX_ZIP_BYTES", 0)):
            with self.subTest(setting=setting), patch.object(validator, setting, value), self.assertRaises(ValueError):
                validator.validate(self.root)

    def test_links_when_platform_supports_them(self):
        path = self.plugin()
        link = path / "linked"
        try:
            link.symlink_to(path / "SKILL.md")
        except OSError as error:
            self.skipTest(f"Symlink indisponível nesta plataforma: {error}")
        with self.assertRaises(ValueError):
            validator.validate(self.root)

    def test_plugin_code_is_only_data(self):
        path = self.plugin()
        sentinel = self.root / "executed"
        (path / "plugin.py").write_text(f"open({str(sentinel)!r}, 'w').write('ran')", encoding="utf-8")
        validator.validate(self.root)
        self.assertFalse(sentinel.exists())

    def test_windows_paths_and_orphans(self):
        self.plugin()
        for name in ("CON", "trailing.", "foo:bar", "../escape", "a\\b"):
            self.assertFalse(validator.safe_segment(name))
        (self.root / "plugins/orphan").mkdir()
        with self.assertRaises(ValueError):
            validator.validate(self.root)

    def test_ascii_names_match_app_and_remain_case_insensitive(self):
        self.plugin()
        (self.root / "plugins/demo").rename(self.root / "plugins/Rune")
        self.entries[0].update(name="Rune", source="./plugins/Rune")
        self.manifest()
        self.assertEqual(validator.validate(self.root), (1, 1))
        self.entries.append({"name": "rune", "source": "./plugins/rune", "version": "1.0.0"})
        self.manifest()
        with self.assertRaises(ValueError):
            validator.validate(self.root)


if __name__ == "__main__":
    unittest.main()
