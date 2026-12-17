#!/usr/bin/env python3
"""Validate protocol schemas, URN ids, examples, manifest-driven fixtures and fenced JSON."""
from pathlib import Path
import json, re, sys
try:
    from jsonschema import Draft202012Validator
except ImportError:
    print("Missing dependency: python -m pip install -r scripts/requirements.txt", file=sys.stderr)
    raise SystemExit(2)

ROOT = Path(__file__).resolve().parents[1]
PROTO = ROOT / "docs" / "protocols"
SCHEMAS = PROTO / "schemas"
EXAMPLES = PROTO / "examples"
TESTS = PROTO / "tests"
MANIFEST_PATH = TESTS / "manifest.json"
EXPECTED_ID_RE = re.compile(r"^urn:quest-cms:schema:[a-z0-9-]+:1\.1$")
errors = []
diagnostics = []
schema_count = 0
urn_id_count = 0
manifest_schema_count = 0
example_count = 0
valid_fixture_count = 0
invalid_fixture_count = 0
fence_count = 0


def rel(path):
    return path.relative_to(ROOT).as_posix()


def format_issues(issues, file_path, prefix):
    for issue in sorted(issues, key=lambda e: list(map(str, e.path))):
        loc = "/".join(map(str, issue.absolute_path)) or "<root>"
        errors.append(f"{prefix} {rel(file_path)} at {loc}: {issue.message}")


def discover_files(base):
    if not base.is_dir():
        return []
    return sorted(rel(p) for p in base.rglob("*") if p.is_file())


def error_matches(error, spec):
    """Core assertion: instance path and validator keyword only.

    messageContains is intentionally NOT part of pass/fail matching; it is checked
    as a supplementary diagnostic so jsonschema wording changes cannot invalidate
    an otherwise correct structural assertion.
    """
    if not isinstance(spec, dict):
        return False
    expected_path = spec.get("path")
    expected_keyword = spec.get("keyword")
    if not isinstance(expected_path, str) or not expected_path:
        return False
    if not isinstance(expected_keyword, str) or not expected_keyword:
        return False
    actual_path = "/".join(map(str, error.absolute_path)) or "<root>"
    return actual_path == expected_path and error.validator == expected_keyword


def subtree_contains(error, spec):
    if error_matches(error, spec):
        return True
    return any(subtree_contains(child, spec) for child in error.context)


def collect_core_matches(error, spec, matches):
    if error_matches(error, spec):
        matches.append(error)
    for child in error.context:
        collect_core_matches(child, spec, matches)


def error_label(error):
    path = "/".join(map(str, error.absolute_path)) or "<root>"
    return f"{path} [{error.validator}] {error.message}"


def validate_spec_fields(spec, label):
    if not isinstance(spec, dict):
        errors.append(f"Manifest {label}: expected object with path/keyword")
        return False
    ok = True
    if not isinstance(spec.get("path"), str) or not spec.get("path"):
        errors.append(f"Manifest {label}: missing non-empty string 'path'")
        ok = False
    if not isinstance(spec.get("keyword"), str) or not spec.get("keyword"):
        errors.append(f"Manifest {label}: missing non-empty string 'keyword'")
        ok = False
    if "messageContains" in spec and not isinstance(spec["messageContains"], str):
        errors.append(f"Manifest {label}: 'messageContains' must be a string when present")
        ok = False
    return ok


if not SCHEMAS.exists():
    print(f"Missing schema directory: {SCHEMAS}", file=sys.stderr)
    raise SystemExit(2)

schema_map = {}
for schema_file in sorted(SCHEMAS.glob("*.schema.json")):
    try:
        schema = json.loads(schema_file.read_text(encoding="utf-8"))
        Draft202012Validator.check_schema(schema)
        schema_map[schema_file.name.removesuffix(".schema.json")] = (schema_file, schema)
        schema_count += 1
        schema_id = schema.get("$id")
        if not isinstance(schema_id, str) or not EXPECTED_ID_RE.fullmatch(schema_id):
            errors.append(
                f"Invalid schema $id {rel(schema_file)}: "
                f"{schema_id!r} (expected urn:quest-cms:schema:<name>:1.1)"
            )
        else:
            urn_id_count += 1
    except Exception as exc:
        errors.append(f"Invalid schema {rel(schema_file)}: {exc}")

manifest = None
if not TESTS.is_dir():
    errors.append("Missing tests directory: docs/protocols/tests")
elif not MANIFEST_PATH.is_file():
    errors.append("Missing fixture manifest: docs/protocols/tests/manifest.json")
else:
    try:
        manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    except Exception as exc:
        errors.append(f"Invalid fixture manifest docs/protocols/tests/manifest.json: {exc}")

for required_dir in (TESTS / "valid", TESTS / "invalid"):
    if not required_dir.is_dir():
        errors.append(f"Missing required fixtures directory: {rel(required_dir)}")

manifest_examples = []
manifest_valid = []
manifest_invalid = []
manifest_schema_count = 0
expected_counts = {}
if isinstance(manifest, dict):
    if manifest.get("manifestVersion") != "1.0":
        errors.append("Manifest manifestVersion must be \"1.0\"")
    raw_counts = manifest.get("expectedCounts")
    if not isinstance(raw_counts, dict):
        errors.append("Manifest expectedCounts must be an object")
        raw_counts = {}
    for key in ("schemas", "examples", "validFixtures", "invalidFixtures"):
        value = raw_counts.get(key)
        if not isinstance(value, int) or value < 0:
            errors.append(f"Manifest expectedCounts.{key} must be a non-negative integer")
        else:
            expected_counts[key] = value

    schemas_decl = manifest.get("schemas")
    if not isinstance(schemas_decl, dict):
        errors.append("Manifest schemas must be an object")
        schemas_decl = {}
    manifest_schema_count = len(schemas_decl)
    for missing in sorted(set(schema_map) - set(schemas_decl)):
        errors.append(f"Manifest missing schema entry: {missing}")
    for extra in sorted(set(schemas_decl) - set(schema_map)):
        errors.append(f"Manifest references unknown schema: {extra}")

    for schema_name, cfg in sorted(schemas_decl.items()):
        if not isinstance(cfg, dict):
            errors.append(f"Manifest schemas.{schema_name} must be an object")
            continue
        for field in ("examples", "validFixtures", "invalidFixtures"):
            if not isinstance(cfg.get(field), list):
                errors.append(f"Manifest schemas.{schema_name}.{field} must be a list")
        examples_list = cfg.get("examples") if isinstance(cfg.get("examples"), list) else []
        valid_list = cfg.get("validFixtures") if isinstance(cfg.get("validFixtures"), list) else []
        invalid_list = cfg.get("invalidFixtures") if isinstance(cfg.get("invalidFixtures"), list) else []
        if not examples_list:
            errors.append(f"Manifest schema {schema_name} must declare at least one example")
        if not invalid_list:
            errors.append(f"Manifest schema {schema_name} must declare at least one invalid fixture")

        for path_value in examples_list:
            if not isinstance(path_value, str) or not path_value:
                errors.append(f"Manifest schemas.{schema_name}.examples contains non-string path")
            else:
                manifest_examples.append((schema_name, path_value))
        for path_value in valid_list:
            if not isinstance(path_value, str) or not path_value:
                errors.append(f"Manifest schemas.{schema_name}.validFixtures contains non-string path")
            else:
                manifest_valid.append((schema_name, path_value))

        for entry in invalid_list:
            label = f"schemas.{schema_name}.invalidFixtures"
            if not isinstance(entry, dict):
                errors.append(f"Manifest {label} contains non-object entry")
                continue
            file_path = entry.get("file")
            if not isinstance(file_path, str) or not file_path:
                errors.append(f"Manifest {label}: missing non-empty string 'file'")
                continue
            label = f"invalid fixture {file_path}"
            if entry.get("schema") != schema_name:
                errors.append(f"Manifest {label}: 'schema' must equal '{schema_name}'")
            if not isinstance(entry.get("rule"), str) or not entry.get("rule"):
                errors.append(f"Manifest {label}: missing non-empty string 'rule'")
            source = entry.get("source")
            if not isinstance(source, dict) or not isinstance(source.get("base"), str) or not source.get("base") \
                    or not isinstance(source.get("modification"), str) or not source.get("modification"):
                errors.append(f"Manifest {label}: 'source' requires non-empty 'base' and 'modification'")
            if not validate_spec_fields(entry.get("expected"), f"{label} expected"):
                pass
            allowed_extra = entry.get("allowedAdditionalErrors", [])
            if not isinstance(allowed_extra, list):
                errors.append(f"Manifest {label}: 'allowedAdditionalErrors' must be a list")
                allowed_extra = []
            for index, extra in enumerate(allowed_extra):
                validate_spec_fields(extra, f"{label} allowedAdditionalErrors[{index}]")
            manifest_invalid.append((schema_name, entry))
else:
    errors.append("Fixture manifest is missing or invalid; cannot verify fixture counts and expectations")

for label, paths in (("examples", [p for _, p in manifest_examples]),
                     ("validFixtures", [p for _, p in manifest_valid]),
                     ("invalidFixtures", [e.get("file") for _, e in manifest_invalid if isinstance(e.get("file"), str)])):
    seen = set()
    for path_value in paths:
        if path_value in seen:
            errors.append(f"Manifest lists duplicate {label} path: {path_value}")
        seen.add(path_value)

if manifest_invalid:
    actual_invalid = discover_files(TESTS / "invalid")
    expected_invalid_paths = [entry["file"] for _, entry in manifest_invalid if isinstance(entry.get("file"), str)]
    for missing in sorted(set(expected_invalid_paths) - set(actual_invalid)):
        errors.append(f"Invalid fixture listed in manifest but file is missing: {missing}")
    for unexpected in sorted(set(actual_invalid) - set(expected_invalid_paths)):
        errors.append(f"Unexpected invalid fixture file not declared in manifest: {unexpected}")
else:
    errors.append("No invalid fixtures declared in manifest")

# Examples: manifest drives schema selection and exact file inventory.
example_files = sorted(EXAMPLES.glob("*.json"))
actual_examples = [rel(p) for p in example_files]
expected_example_paths = [p for _, p in manifest_examples]
for missing in sorted(set(expected_example_paths) - set(actual_examples)):
    errors.append(f"Example file listed in manifest but missing: {missing}")
for unexpected in sorted(set(actual_examples) - set(expected_example_paths)):
    errors.append(f"Unexpected example file not declared in manifest: {unexpected}")
for schema_name, path_value in manifest_examples:
    file_path = ROOT / path_value
    if schema_name not in schema_map:
        errors.append(f"Example {path_value} references unknown schema: {schema_name}")
        continue
    if not file_path.is_file():
        errors.append(f"Missing example file: {path_value}")
        continue
    try:
        instance = json.loads(file_path.read_text(encoding="utf-8"))
        validator = Draft202012Validator(schema_map[schema_name][1])
        issues = sorted(validator.iter_errors(instance), key=lambda e: list(map(str, e.path)))
        if issues:
            format_issues(issues, file_path, "Example rejected:")
        else:
            example_count += 1
    except Exception as exc:
        errors.append(f"Invalid example {path_value}: {exc}")

# Valid fixtures: exact inventory and schema validation.
if manifest_valid:
    actual_valid = discover_files(TESTS / "valid")
    expected_valid_paths = [p for _, p in manifest_valid]
    for missing in sorted(set(expected_valid_paths) - set(actual_valid)):
        errors.append(f"Valid fixture listed in manifest but file is missing: {missing}")
    for unexpected in sorted(set(actual_valid) - set(expected_valid_paths)):
        errors.append(f"Unexpected valid fixture file not declared in manifest: {unexpected}")
    for schema_name, path_value in manifest_valid:
        file_path = ROOT / path_value
        prefix = f"docs/protocols/tests/valid/{schema_name}/"
        if not path_value.startswith(prefix):
            errors.append(f"Manifest valid fixture {path_value} must live under {prefix}")
        if schema_name not in schema_map:
            errors.append(f"Valid fixture {path_value} references unknown schema: {schema_name}")
            continue
        if not file_path.is_file():
            errors.append(f"Missing valid fixture file: {path_value}")
            continue
        try:
            instance = json.loads(file_path.read_text(encoding="utf-8"))
            validator = Draft202012Validator(schema_map[schema_name][1])
            issues = sorted(validator.iter_errors(instance), key=lambda e: list(map(str, e.path)))
            if issues:
                format_issues(issues, file_path, "Valid fixture rejected:")
            else:
                valid_fixture_count += 1
        except Exception as exc:
            errors.append(f"Invalid valid fixture {path_value}: {exc}")

# Invalid fixtures: every file is checked against its declared expected error path/keyword/message.
for schema_name, entry in manifest_invalid:
    path_value = entry.get("file")
    if not isinstance(path_value, str) or not path_value:
        continue
    file_path = ROOT / path_value
    prefix = f"docs/protocols/tests/invalid/{schema_name}/"
    if not path_value.startswith(prefix):
        errors.append(f"Manifest invalid fixture {path_value} must live under {prefix}")
    if schema_name not in schema_map:
        errors.append(f"Invalid fixture {path_value} references unknown schema: {schema_name}")
        continue
    if not file_path.is_file():
        errors.append(f"Missing invalid fixture file: {path_value}")
        continue
    expected = entry.get("expected")
    if not isinstance(expected, dict) or not all(
        isinstance(expected.get(k), str) and expected.get(k) for k in ("path", "keyword")
    ):
        errors.append(f"Cannot verify expected error for {path_value}: manifest expected.path/keyword invalid")
        continue
    try:
        instance = json.loads(file_path.read_text(encoding="utf-8"))
    except Exception as exc:
        errors.append(f"Invalid JSON fixture {path_value}: {exc}")
        continue
    validator = Draft202012Validator(schema_map[schema_name][1])
    issues = list(validator.iter_errors(instance))
    if not issues:
        errors.append(f"Invalid fixture unexpectedly accepted: {path_value}")
        continue

    allowed_extra = entry.get("allowedAdditionalErrors") if isinstance(entry.get("allowedAdditionalErrors"), list) else []
    target_matches = []
    for top in issues:
        collect_core_matches(top, expected, target_matches)
    target_matched = bool(target_matches)
    message_contains = expected.get("messageContains")
    if target_matched and isinstance(message_contains, str):
        if not any(message_contains in matched.message for matched in target_matches):
            diagnostics.append(
                f"Invalid fixture {path_value}: core assertion (path={expected.get('path')!r}, "
                f"keyword={expected.get('keyword')!r}) matched, but optional messageContains diagnostic "
                f"{message_contains!r} was not found in matched message(s): "
                f"{'; '.join(matched.message[:180] for matched in target_matches)}"
            )
    allowed_matched = [
        any(subtree_contains(top, extra) for top in issues)
        for extra in allowed_extra
        if isinstance(extra, dict)
    ]
    unexpected = []
    for top in issues:
        if subtree_contains(top, expected):
            continue
        if any(isinstance(extra, dict) and subtree_contains(top, extra) for extra in allowed_extra):
            continue
        unexpected.append(error_label(top))

    fixture_ok = target_matched and not unexpected and all(allowed_matched)
    if not target_matched:
        errors.append(
            f"Invalid fixture {path_value} did not produce expected error "
            f"path={expected.get('path')!r} keyword={expected.get('keyword')!r}; "
            f"actual top-level errors: {'; '.join(error_label(e) for e in issues)}"
        )
    if unexpected:
        errors.append(
            f"Invalid fixture {path_value} has unexpected unrelated errors not declared in manifest: "
            f"{'; '.join(unexpected)}"
        )
    if allowed_extra and not all(allowed_matched):
        missing_allowed = [
            f"{extra.get('path')}[{extra.get('keyword')}]"
            for extra, matched in zip([e for e in allowed_extra if isinstance(e, dict)], allowed_matched)
            if not matched
        ]
        errors.append(
            f"Invalid fixture {path_value} is missing declared additional errors: {', '.join(missing_allowed)}"
        )
    if fixture_ok:
        invalid_fixture_count += 1

# Manifest counts must match actual validated results and discovered files.
if isinstance(manifest, dict):
    actual_counts = {
        "schemas": schema_count,
        "examples": example_count,
        "validFixtures": valid_fixture_count,
        "invalidFixtures": invalid_fixture_count,
    }
    for key, actual in actual_counts.items():
        if key in expected_counts and expected_counts[key] != actual:
            errors.append(
                f"Manifest expectedCounts.{key}={expected_counts[key]} does not match actual validated count {actual}"
            )
    if manifest_schema_count != schema_count:
        errors.append(f"Manifest declares {manifest_schema_count} schemas; found {schema_count} schema files")
    if expected_counts.get("examples") != len(manifest_examples):
        errors.append(
            f"Manifest expectedCounts.examples={expected_counts.get('examples')} does not match "
            f"{len(manifest_examples)} declared example entries"
        )
    if expected_counts.get("validFixtures") != len(manifest_valid):
        errors.append(
            f"Manifest expectedCounts.validFixtures={expected_counts.get('validFixtures')} does not match "
            f"{len(manifest_valid)} declared valid fixture entries"
        )
    if expected_counts.get("invalidFixtures") != len(manifest_invalid):
        errors.append(
            f"Manifest expectedCounts.invalidFixtures={expected_counts.get('invalidFixtures')} does not match "
            f"{len(manifest_invalid)} declared invalid fixture entries"
        )

# Parse fenced JSON in protocol Markdown. This catches malformed examples, but does not
# assume every fenced JSON fragment is a complete schema instance.
for md in sorted(PROTO.glob("*.md")):
    text = md.read_text(encoding="utf-8")
    for idx, match in enumerate(re.finditer(r"```json\s*\n([\s\S]*?)\n```", text, re.IGNORECASE), start=1):
        fence_count += 1
        try:
            json.loads(match.group(1))
        except Exception as exc:
            errors.append(f"Invalid JSON fence {rel(md)} #{idx}: {exc}")

print(f"Schemas validated: {schema_count}")
print(f"Schema URN $id validated: {urn_id_count}")
print(f"Manifest schema entries validated: {manifest_schema_count}")
print(f"Example files validated: {example_count}")
print(f"Valid fixture files validated: {valid_fixture_count}")
print(f"Invalid fixture files rejected for expected rules: {invalid_fixture_count}")
print(f"Markdown JSON fences parsed: {fence_count}")
print(f"Diagnostics (non-failing): {len(diagnostics)}")
for diagnostic in diagnostics:
    print(f"DIAGNOSTIC: {diagnostic}", file=sys.stderr)
if errors:
    print("\nPROTOCOL VALIDATION FAILED:", file=sys.stderr)
    for error in errors:
        print(f"- {error}", file=sys.stderr)
    raise SystemExit(1)
print("Protocol validation passed.")
