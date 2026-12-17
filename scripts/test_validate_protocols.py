#!/usr/bin/env python3
"""Negative self-tests for scripts/validate_protocols.py using throwaway copies only."""
from pathlib import Path
import json
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
VALIDATOR = ROOT / "scripts" / "validate_protocols.py"
PROTOCOL_DIR = ROOT / "docs" / "protocols"


def make_copy(tmp):
    shutil.copytree(PROTOCOL_DIR, tmp / "docs" / "protocols")
    target = tmp / "scripts" / "validate_protocols.py"
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(VALIDATOR, target)
    return tmp


def run_validator(tmp):
    return subprocess.run(
        [sys.executable, str(tmp / "scripts" / "validate_protocols.py")],
        capture_output=True,
        text=True,
        encoding="utf-8",
    )


def manifest_path(tmp):
    return tmp / "docs" / "protocols" / "tests" / "manifest.json"


def load_manifest(tmp):
    return json.loads(manifest_path(tmp).read_text(encoding="utf-8"))


def save_manifest(tmp, data):
    manifest_path(tmp).write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def first_invalid(manifest):
    for schema_name in sorted(manifest["schemas"]):
        fixtures = manifest["schemas"][schema_name]["invalidFixtures"]
        if fixtures:
            return schema_name, fixtures[0]
    raise RuntimeError("No invalid fixture in manifest")


def expect_failure(name, mutate, expected_fragment):
    with tempfile.TemporaryDirectory(prefix="quest-cms-validator-selftest-") as tmp_dir:
        tmp = make_copy(Path(tmp_dir))
        mutate(tmp)
        result = run_validator(tmp)
        output = result.stdout + "\n" + result.stderr
        if result.returncode == 0 or "PROTOCOL VALIDATION FAILED" not in result.stderr or expected_fragment not in output:
            print(f"SELFTEST FAIL: {name}")
            print(f"  returncode={result.returncode}")
            print(f"  output={output[:1200]}")
            return False
        print(f"SELFTEST PASS: {name} (exit={result.returncode})")
        return True


def main():
    results = []
    with tempfile.TemporaryDirectory(prefix="quest-cms-validator-selftest-baseline-") as tmp_dir:
        tmp = make_copy(Path(tmp_dir))
        result = run_validator(tmp)
        if result.returncode != 0 or "Protocol validation passed." not in result.stdout:
            print("SELFTEST FAIL: baseline copy did not pass")
            print(result.stdout)
            print(result.stderr)
            return 1
        print("SELFTEST PASS: baseline copy passes")
        results.append(True)

    def remove_manifest_entry(tmp):
        data = load_manifest(tmp)
        schema_name, entry = first_invalid(data)
        fixtures = data["schemas"][schema_name]["invalidFixtures"]
        fixtures.remove(entry)
        save_manifest(tmp, data)

    results.append(expect_failure(
        "removed invalid fixture manifest entry",
        remove_manifest_entry,
        "Unexpected invalid fixture file not declared in manifest",
    ))

    def remove_fixture_file(tmp):
        path = tmp / "docs" / "protocols" / "tests" / "invalid" / "layout-definition" / "bad-layout-version.json"
        path.unlink()

    results.append(expect_failure(
        "deleted fixture file",
        remove_fixture_file,
        "listed in manifest but file is missing",
    ))

    def change_expected_keyword(tmp):
        data = load_manifest(tmp)
        schema_name, entry = first_invalid(data)
        entry["expected"]["keyword"] = "type"
        save_manifest(tmp, data)

    results.append(expect_failure(
        "modified expected keyword",
        change_expected_keyword,
        "did not produce expected error",
    ))

    def delete_tests_directory(tmp):
        shutil.rmtree(tmp / "docs" / "protocols" / "tests")

    results.append(expect_failure(
        "deleted tests directory",
        delete_tests_directory,
        "Missing tests directory",
    ))

    def rename_fixture_file(tmp):
        base = tmp / "docs" / "protocols" / "tests" / "invalid" / "plugin-manifest"
        (base / "bad-semver.json").rename(base / "renamed-semver.json")

    results.append(expect_failure(
        "renamed fixture file",
        rename_fixture_file,
        "Unexpected invalid fixture file not declared in manifest",
    ))

    with tempfile.TemporaryDirectory(prefix="quest-cms-validator-selftest-diagnostic-") as tmp_dir:
        tmp = make_copy(Path(tmp_dir))
        data = load_manifest(tmp)
        _, entry = first_invalid(data)
        entry["expected"]["messageContains"] = "__diagnostic_text_change_should_not_fail_core_assertion__"
        save_manifest(tmp, data)
        result = run_validator(tmp)
        output = result.stdout + "\n" + result.stderr
        if (
            result.returncode != 0
            or "Protocol validation passed." not in result.stdout
            or "Diagnostics (non-failing): 1" not in result.stdout
            or "DIAGNOSTIC:" not in result.stderr
        ):
            print("SELFTEST FAIL: messageContains diagnostic should not fail core path/keyword assertion")
            print(f"  returncode={result.returncode}")
            print(f"  output={output[:1200]}")
            results.append(False)
        else:
            print("SELFTEST PASS: messageContains mismatch stays passing with diagnostic (exit=0)")
            results.append(True)

    if not all(results):
        print("NEGATIVE SELF-TESTS FAILED")
        return 1
    print("All negative self-tests passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
