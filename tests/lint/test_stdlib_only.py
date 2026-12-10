from pathlib import Path

from scripts.lint.stdlib_only import check_file, main

FIXTURES = Path(__file__).parent / "fixtures"
SKILL = Path(__file__).resolve().parents[2] / "skill"


def test_third_party_import_is_reported_with_a_fix() -> None:
    problems = check_file(FIXTURES / "third_party.py")
    assert len(problems) == 1
    assert "'requests' is not in the standard library" in problems[0]
    assert "move the code out of skill/" in problems[0]


def test_module_newer_than_python_38_is_reported() -> None:
    problems = check_file(FIXTURES / "newer_stdlib.py")
    assert len(problems) == 1
    assert "after Python 3.8" in problems[0]


def test_stdlib_and_local_package_imports_pass() -> None:
    assert check_file(FIXTURES / "clean.py") == []


def test_exit_code_reflects_findings() -> None:
    assert main([str(FIXTURES / "clean.py")]) == 0
    assert main([str(FIXTURES / "third_party.py")]) == 1


def test_the_skill_itself_passes() -> None:
    assert main([str(SKILL)]) == 0
