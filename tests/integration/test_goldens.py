"""Golden tests: the scanner's Markdown output for fixed fixture repositories.

Regenerate after an intended output change with UPDATE_GOLDENS=1 and review the diff.
"""

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCANNER = ROOT / "skill" / "scripts" / "scanner.py"
GOLDENS = ROOT / "tests" / "goldens"


def build_web_fixture(repo: Path) -> None:
    files = {
        "package.json": json.dumps(
            {
                "name": "golden-web",
                "scripts": {"ready": "biome check . && tsc --noEmit && vitest run"},
                "dependencies": {"react": "^19.0.0", "zod": "^3.23.0"},
                "devDependencies": {"@biomejs/biome": "^1.9.0", "fast-check": "^3.20.0", "knip": "^5.0.0"},
            }
        ),
        "pnpm-lock.yaml": "lockfileVersion: '9.0'\n",
        ".nvmrc": "22\n",
        "tsconfig.json": '{"compilerOptions": {"strict": true}}\n',
        ".github/workflows/ci.yml": "name: ci\njobs: {}\n",
        "src/features/cart/total.ts": "// TODO: currency\nexport const total = (xs: any[]) => xs.length;\n",
        "src/features/cart/total.test.ts": "export {};\n",
        "e2e/checkout.e2e.ts": "export {};\n",
        "templates/feature-map.md": "# Template, not evidence\n",
        "AGENTS.md": "# Guide\nRun `pnpm ready`.\n",
        "SCRATCH.md": "notes\n",
    }
    for rel, text in files.items():
        path = repo / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")


def scan(repo: Path, *args: str) -> str:
    proc = subprocess.run(
        [sys.executable, str(SCANNER), *args],
        capture_output=True,
        text=True,
        check=True,
    )
    return proc.stdout.replace(str(repo.resolve()), "<repo>")


class GoldenOutputTest(unittest.TestCase):
    def assert_golden(self, name: str, actual: str) -> None:
        path = GOLDENS / name
        if os.environ.get("UPDATE_GOLDENS") == "1":
            path.write_text(actual, encoding="utf-8")
        self.assertEqual(path.read_text(encoding="utf-8"), actual, f"{name} changed; rerun with UPDATE_GOLDENS=1")

    def test_detect_markdown(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            build_web_fixture(repo)
            self.assert_golden("detect-web.md", scan(repo, "detect", str(repo), "--raw"))

    def test_diff_markdown_after_regression(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            build_web_fixture(repo)
            scan(repo, "init-state", str(repo))
            target = repo / "src" / "features" / "cart" / "total.ts"
            target.write_text(target.read_text(encoding="utf-8") + "// @ts-ignore\nexport const n: any = 1;\n")
            self.assert_golden("diff-regression.md", scan(repo, "diff-state", str(repo)))


if __name__ == "__main__":
    unittest.main()
