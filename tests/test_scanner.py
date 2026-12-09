import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCANNER = ROOT / "skill" / "scripts" / "scanner.py"


def run_scanner(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(SCANNER), *args],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        check=False,
    )


def git_init(repo: Path) -> None:
    subprocess.run(["git", "init", "-b", "main"], cwd=repo, check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    subprocess.run(["git", "config", "user.email", "test@example.test"], cwd=repo, check=True)
    subprocess.run(["git", "config", "user.name", "Test User"], cwd=repo, check=True)
    subprocess.run(["git", "add", "."], cwd=repo, check=True)
    subprocess.run(["git", "commit", "-m", "initial"], cwd=repo, check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)


class TestScanner(unittest.TestCase):
    def test_detect_typescript_web_repo(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            (repo / "package.json").write_text(
                json.dumps(
                    {
                        "name": "demo-web",
                        "scripts": {
                            "ready": "biome check . && tsc --noEmit && vitest run",
                            "test": "vitest run",
                        },
                        "dependencies": {"react": "^19.0.0", "zod": "^3.23.0"},
                        "devDependencies": {
                            "@biomejs/biome": "^1.9.0",
                            "fast-check": "^3.20.0",
                            "knip": "^5.0.0",
                            "playwright": "^1.48.0",
                        },
                    }
                ),
                encoding="utf-8",
            )
            (repo / "pnpm-lock.yaml").write_text("lockfileVersion: '9.0'\n", encoding="utf-8")
            (repo / "mise.toml").write_text('[tools]\nnode = "22"\n', encoding="utf-8")
            (repo / "tsconfig.json").write_text('{"compilerOptions": {"strict": true}}\n', encoding="utf-8")
            (repo / "biome.json").write_text("{}\n", encoding="utf-8")
            (repo / ".dependency-cruiser.cjs").write_text("module.exports = {};\n", encoding="utf-8")
            (repo / ".github" / "workflows").mkdir(parents=True)
            (repo / ".github" / "workflows" / "ci.yml").write_text("name: ci\n", encoding="utf-8")
            (repo / "docs").mkdir()
            (repo / "docs" / "feature-map.md").write_text("# Feature Map\n", encoding="utf-8")
            (repo / "src" / "features" / "auth").mkdir(parents=True)
            (repo / "src" / "features" / "auth" / "login.ts").write_text(
                "// TODO: clean up\nexport function login(x: any) { return x; }\n",
                encoding="utf-8",
            )
            (repo / "e2e").mkdir()
            (repo / "e2e" / "login.e2e.ts").write_text("export {};\n", encoding="utf-8")
            (repo / "AGENTS.md").write_text("# Guide\nRun `pnpm run ready`.\n", encoding="utf-8")
            (repo / "NOTES.md").write_text("unsolicited\n", encoding="utf-8")
            git_init(repo)

            proc = run_scanner("detect", str(repo), "--format", "json")
            self.assertEqual(proc.returncode, 0, proc.stderr)
            data = json.loads(proc.stdout)

            self.assertIn("typescript", data["stack"]["languages"])
            self.assertIn("pnpm", data["stack"]["package_managers"])
            self.assertIn("web", data["stack"]["surfaces"])
            self.assertEqual(data["controls"]["static.formatter"]["status"], "active")
            self.assertEqual(data["controls"]["static.import-boundaries"]["status"], "active")
            self.assertEqual(data["controls"]["static.dead-code"]["status"], "active")
            self.assertEqual(data["controls"]["runtime.feature-map"]["status"], "active")
            self.assertEqual(data["controls"]["loop.unified-gate"]["status"], "active")
            self.assertEqual(data["controls"]["loop.hermetic-env"]["status"], "active")
            self.assertEqual(data["hygiene"]["type_escapes"]["ts_any"], 1)
            self.assertEqual(data["hygiene"]["todo_count"], 1)
            self.assertEqual(data["hygiene"]["unsolicited_root_markdown"], ["NOTES.md"])

    def test_init_diff_ratchet_and_update_lifecycle(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            (repo / "pyproject.toml").write_text('[project]\nname = "demo"\n', encoding="utf-8")
            (repo / "src").mkdir()
            target = repo / "src" / "app.py"
            target.write_text(
                "# comment one\n"
                "# TODO: fix later\n"
                "def greet(x: Any) -> Any:  # type: ignore\n"
                "    return x\n",
                encoding="utf-8",
            )
            git_init(repo)

            init_proc = run_scanner("init-state", str(repo))
            self.assertEqual(init_proc.returncode, 0, init_proc.stderr)
            self.assertTrue((repo / ".good-engineering" / "state.json").is_file())

            check_proc = run_scanner("check-state", str(repo))
            self.assertEqual(check_proc.returncode, 0, check_proc.stderr)

            # Set a deferred control without reason -> must fail
            bad_set = run_scanner("set-control", str(repo), "--id", "formal.model-checking", "--status", "deferred")
            self.assertNotEqual(bad_set.returncode, 0)

            # Set with reason -> succeeds
            good_set = run_scanner(
                "set-control",
                str(repo),
                "--id",
                "formal.model-checking",
                "--status",
                "na",
                "--reason",
                "Simple stateless CLI script",
            )
            self.assertEqual(good_set.returncode, 0, good_set.stderr)

            # Introduce a regression (add another type: ignore)
            target.write_text(
                "# comment one\n"
                "# TODO: fix later\n"
                "def greet(x: Any) -> Any:  # type: ignore\n"
                "    y: Any = x  # type: ignore\n"
                "    return y\n",
                encoding="utf-8",
            )
            diff_reg = run_scanner("diff-state", str(repo), "--strict", "--format", "json")
            self.assertEqual(diff_reg.returncode, 1)
            diff_data = json.loads(diff_reg.stdout)
            self.assertTrue(any(r["metric"] == "type_escape_total" for r in diff_data["regressions"]))

            # update-state refuses to raise baseline without --allow-regression
            upd_fail = run_scanner("update-state", str(repo), "--summary", "should fail")
            self.assertEqual(upd_fail.returncode, 1)

            # Fix the debt below baseline -> shrink opportunity + clean update
            target.write_text("def greet(x: str) -> str:\n    return x\n", encoding="utf-8")
            diff_ok = run_scanner("diff-state", str(repo), "--strict", "--format", "json")
            self.assertEqual(diff_ok.returncode, 0, diff_ok.stdout)
            ok_data = json.loads(diff_ok.stdout)
            self.assertTrue(any(o["metric"] == "type_escape_total" for o in ok_data["shrink_opportunities"]))

            upd_ok = run_scanner("update-state", str(repo), "--summary", "Removed all type ignores and TODOs")
            self.assertEqual(upd_ok.returncode, 0, upd_ok.stderr)

            saved = json.loads((repo / ".good-engineering" / "state.json").read_text(encoding="utf-8"))
            self.assertEqual(saved["baselines"]["type_escape_total"], 0)
            self.assertEqual(saved["baselines"]["todo_count"], 0)
            self.assertEqual(saved["controls"]["formal.model-checking"]["status"], "na")

            history_lines = (repo / ".good-engineering" / "history.jsonl").read_text(encoding="utf-8").strip().splitlines()
            self.assertEqual(len(history_lines), 2)

    def test_check_state_catches_missing_path_evidence(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            (repo / "go.mod").write_text("module example.com/demo\n\ngo 1.23\n", encoding="utf-8")
            (repo / "main.go").write_text("package main\nfunc main() {}\n", encoding="utf-8")
            git_init(repo)

            self.assertEqual(run_scanner("init-state", str(repo)).returncode, 0)
            self.assertEqual(
                run_scanner(
                    "set-control",
                    str(repo),
                    "--id",
                    "runtime.feature-map",
                    "--status",
                    "active",
                    "--evidence",
                    "path:docs/feature-map.md",
                ).returncode,
                0,
            )
            check_proc = run_scanner("check-state", str(repo))
            self.assertEqual(check_proc.returncode, 1)
            self.assertIn("missing path", check_proc.stderr)

    def test_detect_rust_workspace_and_formal_specs(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            (repo / "Cargo.toml").write_text("[workspace]\nmembers = ['crates/core']\n", encoding="utf-8")
            (repo / "Cargo.lock").write_text("# lock\n", encoding="utf-8")
            (repo / "rust-toolchain.toml").write_text('[toolchain]\nchannel = "stable"\n', encoding="utf-8")
            (repo / "deny.toml").write_text("[licenses]\n", encoding="utf-8")
            (repo / "crates" / "core" / "src").mkdir(parents=True)
            (repo / "crates" / "core" / "src" / "lib.rs").write_text("pub fn add(a: i32, b: i32) -> i32 { a + b }\n", encoding="utf-8")
            (repo / "specs" / "tla").mkdir(parents=True)
            (repo / "specs" / "tla" / "Protocol.tla").write_text("---- MODULE Protocol ----\n====\n", encoding="utf-8")

            proc = run_scanner("detect", str(repo), "--format", "json")
            self.assertEqual(proc.returncode, 0, proc.stderr)
            data = json.loads(proc.stdout)
            self.assertIn("rust", data["stack"]["languages"])
            self.assertIn("cargo-workspace", data["stack"]["monorepo_tools"])
            self.assertEqual(data["controls"]["static.import-boundaries"]["status"], "active")
            self.assertEqual(data["controls"]["static.security-guards"]["status"], "active")
            self.assertEqual(data["controls"]["formal.model-checking"]["status"], "active")


if __name__ == "__main__":
    unittest.main()
