# ratios: loc_comments=188:26 imports_exports=12:5 calls_definitions=82:5
# === CONTRACTS ===
# id: inert_native_reading
#   given: tracked source contains executable expressions or misleading examples
#   then: collection reads syntax and immutable references without executing inspected source or inventing example declarations
#   class: safety
# id: qualified_source_identity
#   given: metadata repeats names or nests unknown fields across files
#   then: source identity and structural locations preserve distinct subjects and lossless access to all original bytes
#   class: evidence
# id: honest_required_coverage
#   given: required information is missing, invalid, unsupported, or conflicted
#   then: the strict native profile fails while optional unknowns and block adoption remain separately visible
#   class: evidence
# id: accountable_evidence
#   given: source obligations and test witnesses coexist with scientific receipts
#   then: explicit links resolve statically and reported scientific evidence is never promoted to independent verification
#   class: evidence
# id: reproducible_publication
#   given: exact input bytes and reader configuration govern derived outputs
#   then: regeneration is deterministic and the read-only check rejects changed inputs, reader identities, or output bytes
#   class: correctness
# === END CONTRACTS ===
"""Assemble one source-qualified collection under OPH's declared native profile."""
from __future__ import annotations

from collections import Counter
import configparser
import fnmatch
from importlib.metadata import version
from pathlib import Path
import platform
import re

import yaml

from .blocks import address, ratio_status, reconcile, supplemental
from .inventory import digest, encode, inventory, source_key
from .readers import detect, read_native, strict_json

SCHEMA = "oph.msdmd.native/v1"


def problem(path: str, kind: str, reason: str, required: bool = True) -> dict:
    return {"path": path, "kind": kind, "reason": reason, "required": required}


def verify_vendor(payloads: dict[str, bytes]) -> list[dict]:
    """Check pinned bytes and every published source pin against SOURCE.json."""
    name = ".agents/skills/SOURCE.json"
    if name not in payloads:
        return [problem(name, "missing", "exact canonical skill source manifest is required")]
    try:
        manifest = strict_json(payloads[name].decode())
        if (not isinstance(manifest, dict) or not isinstance(manifest.get("files_sha256"), dict)
                or not isinstance(manifest.get("commit"), str) or not re.fullmatch(r"[a-f0-9]{40}", manifest["commit"])):
            raise ValueError("invalid source manifest")
    except (ValueError, UnicodeError):
        return [problem(name, "invalid", "canonical source manifest requires an exact commit and file digests")]
    diagnostics = []
    for relative, expected in manifest["files_sha256"].items():
        path = ".agents/skills/" + relative
        if path not in payloads or digest(payloads[path]) != expected:
            diagnostics.append(problem(path, "conflict", "vendored bytes differ from pinned source manifest"))
    allowed = {".agents/skills/" + relative for relative in manifest["files_sha256"]} | {name, ".agents/skills/README.md"}
    for path in payloads:
        if path.startswith(".agents/skills/") and path not in allowed:
            diagnostics.append(problem(path, "conflict", "unaccounted vendored input"))
    for path in (".agents/skills/README.md", "docs/MSDMD.md", "tools/msdmd_native/readers.json"):
        if path not in payloads:
            diagnostics.append(problem(path, "missing", "canonical source provenance is required"))
            continue
        try:
            text = payloads[path].decode()
            if path.endswith(".json"):
                reader = strict_json(text)
                matches = reader["dependencies"]["canonical_supplemental_parser"] == "skill-lib@" + manifest["commit"]
            else:
                matches = re.findall(r"^Source commit: `([a-f0-9]{40})`$", text, re.MULTILINE) == [manifest["commit"]]
        except (ValueError, UnicodeError, KeyError, TypeError):
            matches = False
        if not matches:
            diagnostics.append(problem(path, "conflict", "canonical source commit differs from SOURCE.json"))
    return diagnostics


def registry_relations(repository: str, row: dict, value: object, paths: dict) -> tuple[list, list]:
    """Only OPH's explicit claim/evidence mapping; never infer scientific proof."""
    relations, diagnostics = [], []
    if row["path"] != "claims/claim_registry.yaml":
        return relations, diagnostics
    if not isinstance(value, dict) or not isinstance(value.get("claims"), list):
        return relations, [problem(row["path"], "invalid", "OPH claims array is required")]
    ids = set()
    for index, claim in enumerate(value["claims"]):
        if not isinstance(claim, dict) or not isinstance(claim.get("claim_id"), str):
            diagnostics.append(problem(row["path"], "invalid", "claim lacks native claim_id"))
            continue
        native_id = claim["claim_id"]
        if native_id in ids:
            diagnostics.append(problem(row["path"], "conflict", "duplicate native claim_id"))
        ids.add(native_id)
        pointer = f"/claims/{index}"
        evidence_items = claim.get("evidence")
        if not isinstance(evidence_items, list) or not all(isinstance(item, str) for item in evidence_items):
            diagnostics.append(problem(row["path"], "invalid", pointer + "/evidence must be an array of strings"))
            continue
        for position, evidence in enumerate(evidence_items):
            # External anchors and decorated path expressions remain visible unresolved.
            target = paths.get(evidence)
            relations.append({"from": address(repository, row, pointer),
                              "to": address(repository, target, "") if target and "sha256" in target else None,
                              "kind": "declares_evidence", "standing": "declared",
                              "source_pointer": pointer + f"/evidence/{position}",
                              "resolution": "tracked-source" if target and "sha256" in target else "unresolved-native-reference"})
    row["metadata"]["native_claims"] = len(ids)
    return relations, diagnostics


def module_plan(value: object) -> bool:
    required = ("schema", "module_name", "module_kind", "summary", "owner", "public_surface",
                "internal_surface", "tests", "rollout", "rollback", "auth_boundary",
                "storage_boundary", "network_boundary", "user_data_boundary", "files")
    return isinstance(value, dict) and value.get("schema") == "oph.msdmd.module-plan/v1" and all(
        value.get(field) for field in required
    ) and value.get("admin_only") in (True, False) and all(
        value[field] != "hmmm" for field in ("auth_boundary", "storage_boundary", "network_boundary", "user_data_boundary")
    )


def collect(root: Path, policy: dict) -> dict:
    rows, payloads = inventory(root, policy["generated"])
    diagnostics, relations, blocks = [], [], {}
    paths = {row["path"]: row for row in rows}
    required = set(policy["required_paths"])
    for pattern in policy["required_globs"]:
        matches = [path for path in paths if fnmatch.fnmatchcase(path, pattern)]
        required.update(matches)
        if not matches:
            diagnostics.append(problem(pattern, "missing", "required source pattern has no indexed input"))
    for path in sorted(required - paths.keys()):
        diagnostics.append(problem(path, "missing", "required source absent from complete index inventory"))
    diagnostics.extend(verify_vendor(payloads))
    for row in rows:
        path = row["path"]
        if row["status"] == "excluded":
            continue
        if row["status"] == "unreadable":
            diagnostics.append(problem(path, "unreadable", row["reason"]))
            continue
        row["source_authority"] = policy["repository"]
        if path.startswith(".agents/skills/"):
            row.update(status="excluded", reason="pinned vendor; verified separately from OPH adoption")
            continue
        data = payloads[path]
        reader = detect(path, data)
        if path in policy.get("dialects", {}):
            reader = policy["dialects"][path]["reader"]
        row.update(reader=reader, standing="syntactically-observed", raw_reference={"git_blob": row["git_blob"], "pointer": ""})
        expected = policy["required_paths"].get(path)
        if expected and expected != reader:
            diagnostics.append(problem(path, "unsupported", "required convention does not match detected reader"))
        if reader == "unsupported" or len(data) > policy["max_parse_bytes"]:
            row.update(status="unsupported", reason="no eligible syntax reader" if reader == "unsupported" else "reader resource limit")
            diagnostics.append(problem(path, "unsupported", row["reason"], path in required))
            continue
        try:
            metadata = read_native(reader, data)
            comments = metadata.pop("_comments", "")
            value = metadata.pop("_value", None)
            row.update(metadata=metadata, status="provided")
            if path == "tools/msdmd_native/plan.json" and not module_plan(value):
                diagnostics.append(problem(path, "missing", "native module plan lacks required purpose, surface, boundary, test, rollout or rollback information"))
            elif path == "tools/msdmd_native/plan.json":
                planned = set(value["files"])
                for source in paths:
                    if any(fnmatch.fnmatchcase(source, pattern) for pattern in policy["ratio_scope"]) and source not in planned:
                        diagnostics.append(problem(source, "missing", "new adapter source lacks a native module-plan entry"))
            if reader == "python":
                entries = supplemental(comments)
                blocks[path] = entries
                row["supplemental"] = [{"block": item["block"], "native_id": item["fields"]["id"],
                                        "lines": item["lines"], "field_names": list(item["fields"]),
                                        "standing": "declared"} for item in entries]
                required_ratio = any(fnmatch.fnmatchcase(path, pattern) for pattern in policy["ratio_scope"])
                row["ratios"] = ratio_status(data, required_ratio)
                if row["ratios"]["status"] in ("invalid", "missing"):
                    diagnostics.append(problem(path, "invalid", "required ratio seals missing or recorded ratio drift"))
            new_relations, new_diagnostics = registry_relations(policy["repository"], row, value, paths)
            relations.extend(new_relations)
            diagnostics.extend(new_diagnostics)
            if any(item["kind"] == "invalid" for item in new_diagnostics):
                row.update(status="invalid", reason="invalid native claim registry")
        except (ValueError, SyntaxError, UnicodeError, RecursionError, yaml.YAMLError, configparser.Error) as error:
            row.update(status="invalid", reason=type(error).__name__)
            diagnostics.append(problem(path, "invalid", "reader rejected source; source content withheld from diagnostic"))
    new_relations, new_diagnostics = reconcile(policy["repository"], rows, blocks)
    relations.extend(new_relations)
    diagnostics.extend(new_diagnostics)
    for item in policy["optional_unknowns"]:
        diagnostics.append(problem(".", item["kind"], item["reason"], False))
    key = source_key(rows)
    reader_manifest = strict_json(payloads["tools/msdmd_native/readers.json"].decode())
    for reader in reader_manifest["readers"]:
        reader["implementation_sha256"] = paths[reader["implementation"]]["sha256"]
        reader["fixtures_sha256"] = paths[reader["fixtures"]]["sha256"]
    return {
        "schema": SCHEMA, "repository": policy["repository"], "profile": policy["profile"],
        "source_revision": "sha256:" + key, "policy_sha256": digest(encode(policy)),
        "runtime": {"python_grammar": "3.12", "python_version": platform.python_version(), "python_implementation": platform.python_implementation(), "pyyaml": yaml.__version__, "jsonschema": version("jsonschema")},
        "identity_rule": "repository + source path + SHA-256 + native pointer/span; generated addresses are not native IDs",
        "extraction_rule": "source row inherits reader/config identity; native values stay in immutable raw references; spans are [start line, UTF-8 column, end line, UTF-8 column] for Python",
        "reader_manifest": reader_manifest, "sources": rows, "relations": relations,
        "diagnostics": sorted(diagnostics, key=lambda d: (d["path"], d["kind"], d["reason"])),
        "coverage": {
            "denominator": "all indexed paths plus declared generated outputs", "paths": len(rows),
            "information": dict(sorted(Counter(row["status"] for row in rows).items())),
            "reader_support": dict(sorted(Counter(
                next((r["support"] for r in reader_manifest["readers"] if r["id"] == row.get("reader")), "outside-reader-scope")
                for row in rows
            ).items())),
            "block_adoption": sum(bool(row.get("supplemental")) for row in rows),
            "ratio_adoption": dict(sorted(Counter(row["ratios"]["status"] for row in rows if "ratios" in row).items())),
            "required_failures": sum(item["required"] for item in diagnostics),
            "optional_unknowns": sum(not item["required"] for item in diagnostics),
            "unresolved_native_relations": sum(relation.get("resolution") == "unresolved-native-reference" for relation in relations),
            "behavior_verification": "not performed by metadata collection",
        },
    }
# ratios: loc_comments=188:26 imports_exports=12:5 calls_definitions=82:5
