"""The two small promises that broke quietly: the fold trusts the hook the harness published, and the one-paste installer
uses the folder config/studio.json names."""

import hashlib
import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class LayoutTest(unittest.TestCase):
    def test_the_fold_reads_the_hook_hash_the_harness_published(self):
        fold = (ROOT / ".github/workflows/closeout-fold.yml").read_text(encoding="utf-8")
        self.assertIsNone(re.search(r"\b[0-9a-f]{64}\b", fold), "a copied hash goes stale when the harness updates the hook")
        published = (ROOT / ".github/workflows/harness-repository-context.yml").read_text(encoding="utf-8")
        named = re.search(r"([0-9a-f]{64})  \.claude/hooks/harness-closeout\.mjs", published).group(1)
        hook = (ROOT / ".claude/hooks/harness-closeout.mjs").read_bytes()
        self.assertEqual(hashlib.sha256(hook).hexdigest(), named)

    def test_the_one_paste_installer_uses_the_shared_layout(self):
        repos = json.loads((ROOT / "config/studio.json").read_text(encoding="utf-8"))["local_roots"]["repos"]
        parent = repos.split("\\{repo}")[0].split("krish\\", 1)[1]
        script = (ROOT / "scripts/bootstrap.ps1").read_text(encoding="utf-8")
        self.assertIn(f'$root = Join-Path $env:USERPROFILE "{parent}"\n', script.replace("\r\n", "\n"))


if __name__ == "__main__":
    unittest.main()
