import json
import stat
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent / "maskcode-files"
SCRIPT = ROOT / "scripts" / "maskfile.py"
# Built at runtime so no key-shaped string sits in the repository.
FAKE_KEY = "ghp_" + "a1B2c3D4e5" * 3


class MaskFileTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.dir = Path(temporary.name)

    def run_cli(self, *args, code=0):
        done = subprocess.run([sys.executable, str(SCRIPT), *args], cwd=self.dir,
                              capture_output=True, text=True)
        self.assertEqual(done.returncode, code, done.stdout + done.stderr)
        return done.stdout + done.stderr

    def put(self, name, text):
        (self.dir / name).write_bytes(text.encode("utf-8"))

    def get(self, name):
        return (self.dir / name).read_bytes().decode("utf-8")

    def test_round_trip_is_exact_and_output_has_no_values(self):
        text = f"mail a@example.com\r\ncall +971 50 000 0001\r\napi_key={FAKE_KEY}\r\nمرحبا\r\n"
        self.put("notes.txt", text)
        out = self.run_cli("scan", "notes.txt") + self.run_cli("mask", "notes.txt")
        masked = self.get("notes.masked.txt")
        for value in ("a@example.com", "+971 50 000 0001", FAKE_KEY):
            self.assertNotIn(value, masked)
            self.assertNotIn(value, out)
        self.assertIn("مرحبا", masked)
        out = self.run_cli("restore", "notes.masked.txt")
        self.assertNotIn("a@example.com", out)
        self.assertEqual(self.get("notes.restored.txt"), text)

    def test_example_columns_and_new_file_restore(self):
        self.put("customers.csv", (ROOT / "examples" / "customers.csv").read_text())
        self.run_cli("mask", "customers.csv", "--columns", "name,company")
        masked = self.get("customers.masked.csv")
        for value in ("Sara", "Omar", "Dune", "Palm", "example.com", "+971"):
            self.assertNotIn(value, masked)
        rows = [line.split(",") for line in masked.splitlines()]
        self.assertEqual(rows[1][0], rows[3][0])
        self.assertNotEqual(rows[1][0], rows[2][0])
        self.put("mail.md", f"Hi {rows[1][0]}, about your invoice")
        self.run_cli("restore", "mail.md")
        self.assertEqual(self.get("mail.restored.md"), "Hi Sara Example, about your invoice")

    def test_same_value_shares_placeholder_across_files(self):
        self.put("a.txt", "x@example.com")
        self.put("b.txt", "again x@example.com")
        self.run_cli("mask", "a.txt", "b.txt")
        self.assertEqual("again " + self.get("a.masked.txt"), self.get("b.masked.txt"))

    def test_secret_learned_in_one_file_is_masked_in_an_earlier_one(self):
        self.put("a.txt", "the word is hunter-two")
        self.put("b.env", "password=hunter-two")
        self.run_cli("mask", "a.txt", "b.env")
        self.assertNotIn("hunter-two", self.get("a.masked.txt"))

    def test_policy_file_is_used_automatically(self):
        self.put("maskcode.policy.json", json.dumps(
            {"literals": [{"value": "Alice Smith", "label": "PERSON", "ignore_case": True}]}))
        self.put("n.txt", "ALICE SMITH called")
        self.run_cli("mask", "n.txt")
        self.assertNotIn("ALICE", self.get("n.masked.txt"))
        self.run_cli("restore", "n.masked.txt")
        self.assertEqual(self.get("n.restored.txt"), "ALICE SMITH called")

    def test_bad_policy_fails_without_leaking(self):
        self.put("maskcode.policy.json", '{"literals": [{"value": "TopName"}]}')
        self.put("n.txt", "TopName")
        self.assertNotIn("TopName", self.run_cli("mask", "n.txt", code=2))
        self.assertFalse((self.dir / "n.masked.txt").exists())

    def test_changed_placeholder_is_reported(self):
        self.put("n.txt", "a@example.com")
        self.run_cli("mask", "n.txt")
        token = self.get("n.masked.txt")
        self.put("out.txt", f"{token} and {token[:-1]}9 and {token.lower()}")
        self.assertIn("2 changed or unknown", self.run_cli("restore", "out.txt", code=3))

    def test_vault_is_private_ignored_and_forgettable(self):
        self.put("n.txt", "a@example.com")
        self.run_cli("mask", "n.txt")
        vault = next((self.dir / ".maskcode").glob("vault-*.json"))
        self.assertEqual(stat.S_IMODE(vault.stat().st_mode), 0o600)
        self.assertEqual(self.get(".maskcode/.gitignore"), "*\n")
        self.run_cli("forget")
        self.assertFalse(vault.exists())
        self.run_cli("restore", "n.masked.txt", code=2)

    def test_does_not_overwrite_without_force(self):
        self.put("n.txt", "a@example.com")
        self.run_cli("mask", "n.txt")
        before = self.get("n.masked.txt")
        self.run_cli("mask", "n.txt", code=2)
        self.assertEqual(self.get("n.masked.txt"), before)
        self.run_cli("mask", "n.txt", "--force")
        self.assertNotEqual(self.get("n.masked.txt"), before)

    def test_rejects_binary_missing_column_and_bad_encoding(self):
        (self.dir / "b.bin").write_bytes(b"\0\1")
        (self.dir / "l.txt").write_bytes(b"caf\xe9")
        self.put("c.csv", "name\nSara\n")
        self.run_cli("mask", "b.bin", code=2)
        self.run_cli("mask", "l.txt", code=2)
        self.run_cli("mask", "c.csv", "--columns", "nope", code=2)

    def test_one_letter_cells_are_flagged(self):
        self.put("c.csv", "name\nX\nSara\n")
        self.assertIn("1 one-character", self.run_cli("mask", "c.csv", "--columns", "name"))

    def test_skill_frontmatter_and_references_exist(self):
        text = (ROOT / "SKILL.md").read_text()
        self.assertTrue(text.startswith("---\nname: maskcode-files\ndescription: Use when"))
        for name in ("references/policy.md", "references/detection.md",
                     "examples/walkthrough.md", "scripts/maskfile.py"):
            self.assertIn(name, text)
            self.assertTrue((ROOT / name).is_file())


if __name__ == "__main__":
    unittest.main()
