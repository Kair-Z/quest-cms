#!/usr/bin/env python3
"""Validate protocol JSON Schemas, example JSON files, and fenced JSON blocks."""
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
errors = []
schema_count = 0
example_count = 0
fence_count = 0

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
    except Exception as exc:
        errors.append(f"Invalid schema {schema_file.relative_to(ROOT)}: {exc}")

for example_file in sorted(EXAMPLES.glob("*.json")):
    stem = example_file.name.removesuffix(".example.json")
    if stem not in schema_map:
        errors.append(f"No matching schema for example: {example_file.relative_to(ROOT)}")
        continue
    try:
        instance = json.loads(example_file.read_text(encoding="utf-8"))
        validator = Draft202012Validator(schema_map[stem][1])
        issues = sorted(validator.iter_errors(instance), key=lambda e: list(map(str, e.path)))
        if issues:
            for issue in issues:
                loc = "/".join(map(str, issue.absolute_path)) or "<root>"
                errors.append(f"{example_file.relative_to(ROOT)} at {loc}: {issue.message}")
        else:
            example_count += 1
    except Exception as exc:
        errors.append(f"Invalid example {example_file.relative_to(ROOT)}: {exc}")

# Parse fenced JSON in protocol Markdown. This catches malformed examples, but does not
# assume every fenced JSON fragment is a complete schema instance.
for md in sorted(PROTO.glob("*.md")):
    text = md.read_text(encoding="utf-8")
    for idx, match in enumerate(re.finditer(r"```json\s*\n([\s\S]*?)\n```", text, re.IGNORECASE), start=1):
        fence_count += 1
        try:
            json.loads(match.group(1))
        except Exception as exc:
            errors.append(f"Invalid JSON fence {md.relative_to(ROOT)} #{idx}: {exc}")

print(f"Schemas validated: {schema_count}")
print(f"Example files validated: {example_count}")
print(f"Markdown JSON fences parsed: {fence_count}")
if errors:
    print("\nPROTOCOL VALIDATION FAILED:", file=sys.stderr)
    for error in errors:
        print(f"- {error}", file=sys.stderr)
    raise SystemExit(1)
print("Protocol validation passed.")
