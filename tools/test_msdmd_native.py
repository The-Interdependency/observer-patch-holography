# ratios: loc_comments=210:214 imports_exports=14:19 calls_definitions=234:18
# === CHECKS ===
# id: native_only
#   proves: tools/msdmd_native/collection.py#CONTRACTS/qualified_source_identity, tools/msdmd_native/collection.py#CONTRACTS/honest_required_coverage
#   call: self::check_native_only
#   mutates: filesystem
#   cleanup: tempdir_teardown
# id: inert_inputs
#   proves: tools/msdmd_native/collection.py#CONTRACTS/inert_native_reading
#   call: self::check_inert_inputs
#   mutates: filesystem
#   cleanup: tempdir_teardown
# id: real_comments
#   proves: tools/msdmd_native/collection.py#CONTRACTS/inert_native_reading
#   call: self::check_real_comments
#   mutates: none
#   cleanup: none
# id: bad_formats
#   proves: tools/msdmd_native/collection.py#CONTRACTS/honest_required_coverage
#   call: self::check_bad_formats
#   mutates: none
#   cleanup: none
# id: scope_and_conflict
#   proves: tools/msdmd_native/collection.py#CONTRACTS/qualified_source_identity, tools/msdmd_native/collection.py#CONTRACTS/accountable_evidence
#   call: self::check_scope_and_conflict
#   mutates: none
#   cleanup: none
# id: evidence_standing
#   proves: tools/msdmd_native/collection.py#CONTRACTS/accountable_evidence
#   call: self::check_evidence_standing
#   mutates: none
#   cleanup: none
# id: evidence_shape
#   proves: tools/msdmd_native/collection.py#CONTRACTS/accountable_evidence, tools/msdmd_native/collection.py#CONTRACTS/honest_required_coverage
#   call: self::check_evidence_shape
#   mutates: filesystem
#   cleanup: tempdir_teardown
# id: vendor_provenance
#   proves: tools/msdmd_native/collection.py#CONTRACTS/qualified_source_identity, tools/msdmd_native/collection.py#CONTRACTS/honest_required_coverage
#   call: self::check_vendor_provenance
#   mutates: filesystem
#   cleanup: tempdir_teardown
# id: typescript_import
#   proves: tools/msdmd_native/collection.py#CONTRACTS/reproducible_publication
#   call: self::check_typescript_import
#   mutates: filesystem
#   cleanup: tempdir_teardown
# id: file_boundaries
#   proves: tools/msdmd_native/collection.py#CONTRACTS/qualified_source_identity, tools/msdmd_native/collection.py#CONTRACTS/inert_native_reading
#   call: self::check_file_boundaries
#   mutates: filesystem
#   cleanup: tempdir_teardown
# id: freshness
#   proves: tools/msdmd_native/collection.py#CONTRACTS/reproducible_publication
#   call: self::check_freshness
#   mutates: filesystem
#   cleanup: tempdir_teardown
# id: required_scope
#   proves: tools/msdmd_native/collection.py#CONTRACTS/honest_required_coverage
#   call: self::check_required_scope
#   mutates: filesystem
#   cleanup: tempdir_teardown
# id: module_obligation
#   proves: tools/msdmd_native/collection.py#CONTRACTS/honest_required_coverage
#   call: self::check_module_obligation
#   mutates: none
#   cleanup: none
# id: schema_and_ratios
#   proves: tools/msdmd_native/collection.py#CONTRACTS/reproducible_publication
#   call: self::check_schema_and_ratios
#   mutates: none
#   cleanup: none
# id: native_views
#   proves: tools/msdmd_native/collection.py#CONTRACTS/inert_native_reading, tools/msdmd_native/collection.py#CONTRACTS/qualified_source_identity
#   call: self::check_native_views
#   mutates: none
#   cleanup: none
# id: supported_schema
#   proves: tools/msdmd_native/collection.py#CONTRACTS/honest_required_coverage, tools/msdmd_native/collection.py#CONTRACTS/reproducible_publication
#   call: self::check_supported_schema
#   mutates: filesystem
#   cleanup: tempdir_teardown
# === END CHECKS ===
"""Adversarial native-reader and deterministic-publication acceptance witnesses.

The top-level no-argument CHECKS are run by unittest through static methods.
Collection only resolves them; it never imports or executes inspected tests.
Install the consumer-test compiler with
``npm ci --ignore-scripts --prefix tools/msdmd_native`` before unittest discovery.
"""
from __future__ import annotations

from copy import deepcopy
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from jsonschema import ValidationError

from msdmd_native.blocks import address, ratio_status, reconcile, supplemental
from msdmd_native.collection import collect, module_plan, registry_relations
from msdmd_native.inventory import digest, encode, inventory, safe_path, source_key
from msdmd_native.publication import COLLECTION, ENTRY, render, accept, check_outputs, collection_bytes, write_outputs
from msdmd_native.readers import detect, read_native, strict_json

CASE = unittest.TestCase()
REPO = Path(__file__).resolve().parents[1]
FIXTURE_PIN = "1" * 40


def fixture(root: Path, sources: dict[str, bytes]) -> dict:
    subprocess.run(["git", "init", "-q", str(root)], check=True)
    sources = dict(sources)
    sources.setdefault(".agents/skills/SOURCE.json", encode({"schema": "oph.msdmd.skill-source/v1",
                       "repository": "The-Interdependency/skill-lib", "commit": FIXTURE_PIN, "files_sha256": {}}))
    sources.setdefault(".agents/skills/README.md", f"Source commit: `{FIXTURE_PIN}`\n".encode())
    sources.setdefault("docs/MSDMD.md", f"Source commit: `{FIXTURE_PIN}`\n".encode())
    sources.setdefault("tools/msdmd_native/readers.json", encode({"schema": "oph.msdmd.readers/v1", "readers": [],
                       "dependencies": {"canonical_supplemental_parser": "skill-lib@" + FIXTURE_PIN}}))
    for name, data in sources.items():
        target = root / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
    subprocess.run(["git", "-C", str(root), "add", "--all"], check=True)
    return {"repository": "example/native", "profile": "fixture", "generated": ["generated.json"],
            "required_paths": {}, "required_globs": [], "ratio_scope": [],
            "optional_unknowns": [], "max_parse_bytes": 1000000}


def check_native_only() -> None:
    source = b'"""Native docs."""\ndef double(x: int) -> int:\n    """Double x."""\n    return x * 2\n'
    with tempfile.TemporaryDirectory() as directory:
        root = Path(directory)
        policy = fixture(root, {"a/mod.py": source, "b/mod.py": source,
                                "native.json": b'{"nested":{"unknown":[null,true,1,"secret-canary"]}}'})
        result = collect(root, policy)
        CASE.assertEqual(result["coverage"]["required_failures"], 0)
        CASE.assertEqual(result["coverage"]["block_adoption"], 0)
        rows = {row["path"]: row for row in result["sources"]}
        CASE.assertNotEqual(address(policy["repository"], rows["a/mod.py"], "double"), address(policy["repository"], rows["b/mod.py"], "double"))
        CASE.assertEqual(rows["a/mod.py"]["metadata"]["symbols"][0]["scope"], ["double"])
        CASE.assertEqual(len(rows["a/mod.py"]["metadata"]["docs"]), 2)
        CASE.assertEqual(rows["native.json"]["sha256"], digest((root / "native.json").read_bytes()))
        CASE.assertNotIn(b"secret-canary", collection_bytes(result))


def check_inert_inputs() -> None:
    with tempfile.TemporaryDirectory() as directory:
        sentinel = Path(directory) / "executed"
        text = f"from pathlib import Path\nPath({str(sentinel)!r}).touch()\nraise RuntimeError('executed')\n__all__ = dangerous()\n"
        with patch("socket.socket", side_effect=AssertionError("network forbidden")):
            record = read_native("python", text.encode())
            CASE.assertTrue(record["dynamic_unresolved"])
            CASE.assertFalse(sentinel.exists())
            for attack in ("!!python/object/apply:os.system ['touch executed']", "a: &a [*a]", "a: !!binary eA=="):
                with CASE.assertRaises(ValueError):
                    read_native("yaml", attack.encode())
            value = read_native("json", b'{"$ref":"https://example.invalid/never-fetch"}')
            CASE.assertEqual(value["root_kind"], "dict")
            CASE.assertEqual(detect("attack.xml", b'<!ENTITY x SYSTEM "file:///etc/passwd">'), "unsupported")


def check_real_comments() -> None:
    fake = '# === CONTRACTS ===\n# id: fake\n#   then: fake\n# === END CONTRACTS ==='
    source = '#!/usr/bin/env python3\n# coding: utf-8\nvalue = """' + fake + '"""\n'
    record = read_native("python", source.encode())
    CASE.assertEqual(supplemental(record["_comments"]), [])
    actual = fake.replace("fake", "real")
    CASE.assertEqual(supplemental(read_native("python", actual.encode())["_comments"])[0]["fields"]["id"], "real")
    with CASE.assertRaises(ValueError):
        supplemental("# === DOCS ===\n# id: x\n#   summary: a\n#   summary: b\n# === END DOCS ===")
    with CASE.assertRaises(ValueError):
        supplemental("# === DOCS ===\n#   summary: orphan\n# id: x\n# === END DOCS ===")
    latin = b'# coding: latin-1\n"""caf\xe9"""\ndef sample():\n    pass\n'
    CASE.assertEqual(read_native("python", latin)["symbols"][0]["span"][0], 3)
    CASE.assertEqual(ratio_status(latin, False)["status"], "not-adopted")
    fake_ratio = 'value = """\n# ratios: loc_comments=1:2 imports_exports=0:0 calls_definitions=0:0\n"""\n'
    CASE.assertEqual(ratio_status(fake_ratio.encode(), False)["status"], "not-adopted")


def check_bad_formats() -> None:
    for text in ('{"x":1,"x":2}', '{"x":{"a":1,"a":2}}', '{"x":NaN}', '{"x":'):
        with CASE.assertRaises(ValueError):
            strict_json(text)
    extension = read_native("python-json", b'{"a/b":[NaN, Infinity, -Infinity], "not_a_token":"NaN"}')
    CASE.assertEqual(extension["nonfinite_tokens"], [{"pointer": "/a~1b/0", "token": "NaN"}, {"pointer": "/a~1b/1", "token": "Infinity"}, {"pointer": "/a~1b/2", "token": "-Infinity"}])
    with CASE.assertRaises(ValueError):
        read_native("python-json", b'{"a":NaN,"a":1}')
    for text in ("a: x\na: y", "a: {x: y, x: z}", "? [x, y]\n: z"):
        with CASE.assertRaises(ValueError):
            read_native("yaml", text.encode())
    with CASE.assertRaises(UnicodeError):
        read_native("json", b"\xff")
    with CASE.assertRaises(SyntaxError):
        read_native("python", b"def broken(:")
    with CASE.assertRaises(ValueError):
        read_native("lean-outline", b"/- never closed")
    yaml_doc = read_native("yaml", b"on: [push, pull_request]\npermissions: {contents: read}\nunknown: [true, null, 3]\n")
    CASE.assertIn("no implicit", yaml_doc["scalar_resolution"])


def check_scope_and_conflict() -> None:
    rows = [{"path": name, "sha256": "1" * 64, "metadata": {"symbols": [{"scope": ["witness"], "kind": "FunctionDef"}]}} for name in ("a.py", "b.py", "tests.py")]
    contract = {"block": "CONTRACTS", "fields": {"id": "same", "given": "input", "then": "output"}}
    check = {"block": "CHECKS", "fields": {"id": "check", "proves": "a.py#CONTRACTS/same, b.py#CONTRACTS/same", "call": "self::witness", "mutates": "none", "cleanup": "none"}}
    entries = {"a.py": [contract], "b.py": [contract], "tests.py": [check]}
    relations, errors = reconcile("example/r", rows, entries)
    CASE.assertEqual(errors, [])
    CASE.assertEqual(len({relation["to"] for relation in relations}), 2)
    for mutation in ("duplicate", "orphan", "phantom", "bare", "call"):
        mutated = deepcopy(entries)
        if mutation == "duplicate":
            mutated["a.py"].append(contract)
        elif mutation == "orphan":
            mutated["tests.py"] = []
        else:
            mutated["tests.py"][0]["fields"]["call" if mutation == "call" else "proves"] = {"phantom": "missing.py#CONTRACTS/nope", "bare": "same", "call": "self::absent"}[mutation]
        CASE.assertTrue(reconcile("example/r", rows, mutated)[1], mutation)
    retired = deepcopy(contract)
    retired["fields"]["deprecated"] = "retired without replacement"
    _, diagnostics = reconcile("example/r", rows, {"a.py": [retired]})
    CASE.assertEqual([d["kind"] for d in diagnostics], ["deprecated"])
    CASE.assertFalse(any(d["required"] for d in diagnostics))
    for mutation in ({"required_parameters": 1}, {"conditions": [{"kind": "If"}]}):
        bad_rows = deepcopy(rows)
        bad_rows[-1]["metadata"]["symbols"][0].update(mutation)
        CASE.assertTrue(reconcile("example/r", bad_rows, entries)[1])


def check_evidence_standing() -> None:
    row = {"path": "claims/claim_registry.yaml", "sha256": "2" * 64, "metadata": {}}
    target = {"path": "receipt.json", "sha256": "3" * 64}
    value = {"claims": [{"claim_id": "C", "status": "claimed", "evidence": ["receipt.json", "unknown.json"]}]}
    relations, errors = registry_relations("r", row, value, {"receipt.json": target})
    CASE.assertEqual(errors, [])
    CASE.assertEqual({r["standing"] for r in relations}, {"declared"})
    CASE.assertIsNone(relations[1]["to"])
    report = read_native("json", b'{"status":"pass","commit":"wrong-revision","signature":"unverified"}')
    CASE.assertNotIn("verified", report)
    value["claims"].append(value["claims"][0])
    CASE.assertTrue(registry_relations("r", row, value, {})[1])


def check_evidence_shape() -> None:
    invalid = ({"claim_id": "C"},) + tuple({"claim_id": "C", "evidence": value} for value in
               ("", "receipt.json", {}, {"receipt.json": True}, None, 7, False,
                ["receipt.json", 7], [None], [["receipt.json"]], [{"path": "receipt.json"}]))
    with tempfile.TemporaryDirectory() as directory:
        root = Path(directory)
        policy = fixture(root, {"claims/claim_registry.yaml": b'{"claims":[]}', "receipt.json": b"{}"})
        registry = root / "claims/claim_registry.yaml"
        for claim in invalid:
            with CASE.subTest(claim=claim):
                registry.write_bytes(encode({"claims": [claim]}))
                result = collect(root, policy)
                CASE.assertEqual(result["coverage"]["required_failures"], 1)
                CASE.assertEqual(result["relations"], [])
                CASE.assertEqual(result["diagnostics"], [{"path": "claims/claim_registry.yaml", "kind": "invalid",
                                 "reason": "/claims/0/evidence must be an array of strings", "required": True}])
                CASE.assertEqual(next(row for row in result["sources"] if row["path"] == registry.relative_to(root).as_posix())["status"], "invalid")
        for claim, expected in (({"claim_id": "C", "evidence": []}, 0),
                                ({"claim_id": "C", "evidence": ["receipt.json", "missing.json"]}, 2)):
            with CASE.subTest(claim=claim):
                registry.write_bytes(encode({"claims": [claim]}))
                result = collect(root, policy)
                CASE.assertEqual(result["coverage"]["required_failures"], 0)
                CASE.assertEqual(len(result["relations"]), expected)
                if expected:
                    CASE.assertEqual([r["source_pointer"] for r in result["relations"]], ["/claims/0/evidence/0", "/claims/0/evidence/1"])
                    CASE.assertEqual([r["resolution"] for r in result["relations"]], ["tracked-source", "unresolved-native-reference"])


def check_vendor_provenance() -> None:
    with tempfile.TemporaryDirectory() as directory:
        root = Path(directory)
        policy = fixture(root, {})
        CASE.assertEqual(collect(root, policy)["coverage"]["required_failures"], 0)
        for path in (".agents/skills/README.md", "docs/MSDMD.md", "tools/msdmd_native/readers.json"):
            with CASE.subTest(path=path):
                target = root / path
                original = target.read_bytes()
                target.write_bytes(original.replace(FIXTURE_PIN.encode(), b"2" * 40))
                result = collect(root, policy)
                CASE.assertEqual(result["coverage"]["required_failures"], 1)
                CASE.assertEqual(result["diagnostics"], [{"path": path, "kind": "conflict",
                                 "reason": "canonical source commit differs from SOURCE.json", "required": True}])
                target.write_bytes(original)
        manifest = root / ".agents/skills/SOURCE.json"
        value = json.loads(manifest.read_text())
        value["commit"] = "main"
        manifest.write_bytes(encode(value))
        CASE.assertEqual(collect(root, policy)["coverage"]["required_failures"], 1)


def check_typescript_import() -> None:
    """Compile the rendered public module and import it with its real JSON payload."""
    with tempfile.TemporaryDirectory() as directory:
        root = Path(directory)
        references = ("README.md", "claims/axiom_registry.yaml", "docs/AXIOM_REFERENCE.md",
                      "claims/claim_registry.yaml", "claims/physical_identification_registry.json", "REPRODUCE.md", "AGENTS.md")
        policy = fixture(root, {path: b'{"claims":[]}' for path in references})
        result = collect(root, policy)
        outputs = render(result)
        write_outputs(root, {path: outputs[path] for path in (COLLECTION, ENTRY)})
        compiler = REPO / "tools/msdmd_native/node_modules/typescript/bin/tsc"
        CASE.assertTrue(compiler.is_file(), "Install the compiler: npm ci --ignore-scripts --prefix tools/msdmd_native")
        built = subprocess.run(["node", str(compiler), ENTRY, "--outDir", "compiled", "--module", "commonjs",
                                "--target", "es2022", "--resolveJsonModule", "--esModuleInterop", "--strict"],
                               cwd=root, capture_output=True, text=True)
        CASE.assertEqual(built.returncode, 0, built.stdout + built.stderr)
        script = '''const assert = require("node:assert/strict");
const {collection, default: exported, defineMsdmdCollection} = require("./compiled/observer-patch-holography_msdmd.js");
const data = require("./observer-patch-holography_msdmd.json");
assert.equal(collection, exported);
assert.deepEqual(collection, data);
assert.equal(collection.source_revision, process.argv[1]);
for (const source_revision of ["a".repeat(64), "sha256:", "sha256:" + "a".repeat(63),
  "sha256:" + "a".repeat(65), "sha256:" + "G".repeat(64), "sha256:" + "A".repeat(64),
  "sha1:" + "a".repeat(64), null, 42]) {
  assert.throws(() => defineMsdmdCollection({...data, source_revision}), /Incompatible collection/);
}
assert.throws(() => defineMsdmdCollection({...data, schema: "legacy"}), /Incompatible collection/);
'''
        imported = subprocess.run(["node", "-e", script, result["source_revision"]], cwd=root, capture_output=True, text=True)
        CASE.assertEqual(imported.returncode, 0, imported.stdout + imported.stderr)


def check_file_boundaries() -> None:
    with tempfile.TemporaryDirectory() as directory:
        root = Path(directory)
        policy = fixture(root, {"source.py": b"x = 1\n", "image.bin": b"\0\xff"})
        (root / "untracked-secret").write_text("do not collect")
        rows, _ = inventory(root, policy["generated"])
        CASE.assertNotIn("untracked-secret", [row["path"] for row in rows])
        with CASE.assertRaises(ValueError):
            safe_path(root, "../escape")
        (root / "source.py").unlink()
        CASE.assertIn("unreadable", [row["status"] for row in inventory(root, [])[0]])
        try:
            (root / "source.py").symlink_to(root / "untracked-secret")
        except OSError:
            return  # Windows runners may lack symlink privilege; other checks still ran.
        CASE.assertIn("unreadable", [row["status"] for row in inventory(root, [])[0]])
        with CASE.assertRaises(ValueError):
            write_outputs(root, {"source.py": b"no overwrite"})
        CASE.assertEqual((root / "untracked-secret").read_text(), "do not collect")


def check_freshness() -> None:
    with tempfile.TemporaryDirectory() as directory:
        root = Path(directory)
        policy = fixture(root, {"source.py": b"x = 1\n"})
        first = collect(root, policy)
        CASE.assertEqual(collection_bytes(first), collection_bytes(collect(root, policy)))
        outputs = {"generated.json": collection_bytes(first)}
        stale_temp = root / "generated.json.msdmd-tmp"
        stale_temp.write_bytes(b"interrupted or foreign data")
        write_outputs(root, outputs)
        CASE.assertEqual(stale_temp.read_bytes(), b"interrupted or foreign data")
        CASE.assertEqual(check_outputs(root, outputs), [])
        (root / "generated.json").write_text("tamper")
        CASE.assertEqual(check_outputs(root, outputs), ["generated.json"])
        CASE.assertEqual(first["source_revision"], collect(root, policy)["source_revision"])
        (root / "source.py").write_text("x = 2\n")
        CASE.assertNotEqual(first["source_revision"], collect(root, policy)["source_revision"])
        changed = deepcopy(policy)
        changed["optional_unknowns"] = [{"kind": "config", "reason": "new contract"}]
        CASE.assertNotEqual(first["policy_sha256"], collect(root, changed)["policy_sha256"])
        (root / "tools/msdmd_native/readers.json").write_bytes(encode({"readers": [], "version": "changed"}))
        CASE.assertNotEqual(first["source_revision"], collect(root, policy)["source_revision"])


def check_required_scope() -> None:
    with tempfile.TemporaryDirectory() as directory:
        root = Path(directory)
        policy = fixture(root, {"opaque.custom": b"metadata", "native.json": b"{}"})
        CASE.assertEqual(collect(root, policy)["coverage"]["required_failures"], 0)
        policy["required_paths"] = {"opaque.custom": "json", "missing.json": "json"}
        result = collect(root, policy)
        CASE.assertGreater(result["coverage"]["required_failures"], 0)
        CASE.assertIn("missing", {d["kind"] for d in result["diagnostics"]})
        CASE.assertIn("unsupported", {d["kind"] for d in result["diagnostics"]})
        policy["required_paths"] = {}
        (root / "native.json").write_text('{"x":1,"x":2}')
        CASE.assertTrue(collect(root, policy)["coverage"]["required_failures"])


def check_module_obligation() -> None:
    plan = json.loads((REPO / "tools/msdmd_native/plan.json").read_text())
    CASE.assertTrue(module_plan(plan))
    for field in ("rollback", "tests", "network_boundary"):
        bad = dict(plan)
        bad.pop(field)
        CASE.assertFalse(module_plan(bad))
    plan["network_boundary"] = "hmmm"
    CASE.assertFalse(module_plan(plan))


def check_schema_and_ratios() -> None:
    with CASE.assertRaises(ValueError):
        accept({"repo": "legacy", "declarations": []})
    CASE.assertEqual(ratio_status(b"x = 1\n", False)["status"], "not-adopted")
    CASE.assertEqual(ratio_status(b"x = 1\n", True)["status"], "missing")
    bad = b"# ratios: loc_comments=999:999 imports_exports=0:0 calls_definitions=0:0\nx=1\n"
    CASE.assertEqual(ratio_status(bad, True)["status"], "invalid")


def check_native_views() -> None:
    lean = b'/- nested /- theorem Fake -/ -/\nimport Mathlib\ndef sample := "theorem Ghost"\n-- theorem Nope\ntheorem real : True := by trivial\n'
    outline = read_native("lean-outline", lean)
    CASE.assertEqual([n["name"] for n in outline["outline"]], ["sample", "real"])
    CASE.assertEqual(outline["imports"][0]["modules"], ["Mathlib"])
    md = read_native("markdown", b"# Real\n```python\n# Fake\n```\n## Next\n")
    CASE.assertEqual(md["headings"], [{"line": 1, "level": 1}, {"line": 5, "level": 2}])
    for marker in ("```", "~~~"):
        text = f"# Real\n{marker}python\n{marker}not-a-close\n## Still code\n{marker}   \n## Next\n"
        CASE.assertEqual(read_native("markdown", text.encode())["headings"], [{"line": 1, "level": 1}, {"line": 6, "level": 2}])
    imports = read_native("python", b"if flag:\n    import optional as alias\ntry:\n    from . import x\nexcept ImportError:\n    pass\n")["imports"]
    CASE.assertEqual(imports[0]["conditions"][0]["kind"], "If")
    CASE.assertEqual(imports[1]["level"], 1)
    CASE.assertEqual(read_native("requirements", b'# note\npkg==1; sys_platform == "win32"\n-r extra.txt\n')["lines"], [2, 3])
    CASE.assertEqual(read_native("ini", b"[pytest]\ntestpaths = code\n")["sections"], ["pytest"])
    CASE.assertEqual(read_native("text", b"leanprover/lean4:v4.26.0\n")["pointer"], "")


def check_supported_schema() -> None:
    manifest = json.loads((REPO / "tools/msdmd_native/readers.json").read_text())
    # This suite establishes structural JSON support; it does not establish
    # complete Lean/Markdown/Python semantics. A status promotion needs new tests.
    complete = {reader["id"] for reader in manifest["readers"] if reader["support"] == "implemented-and-tested"}
    CASE.assertEqual(complete, {"json", "python-json"})
    with CASE.assertRaises(ValueError):
        read_native("invented-reader", b"text")
    with tempfile.TemporaryDirectory() as directory:
        root = Path(directory)
        policy = fixture(root, {"native.py": b"value = 1\n"})
        result = collect(root, policy)
        accept(result)
        invalid = deepcopy(result)
        next(row for row in invalid["sources"] if row["path"] == "native.py").pop("sha256")
        with CASE.assertRaises(ValidationError):
            accept(invalid)


class NativeAcceptance(unittest.TestCase):
    test_native_only = staticmethod(check_native_only)
    test_inert_inputs = staticmethod(check_inert_inputs)
    test_real_comments = staticmethod(check_real_comments)
    test_bad_formats = staticmethod(check_bad_formats)
    test_scope_and_conflict = staticmethod(check_scope_and_conflict)
    test_evidence_standing = staticmethod(check_evidence_standing)
    test_evidence_shape = staticmethod(check_evidence_shape)
    test_vendor_provenance = staticmethod(check_vendor_provenance)
    test_typescript_import = staticmethod(check_typescript_import)
    test_file_boundaries = staticmethod(check_file_boundaries)
    test_freshness = staticmethod(check_freshness)
    test_required_scope = staticmethod(check_required_scope)
    test_module_obligation = staticmethod(check_module_obligation)
    test_schema_and_ratios = staticmethod(check_schema_and_ratios)
    test_native_views = staticmethod(check_native_views)
    test_supported_schema = staticmethod(check_supported_schema)


if __name__ == "__main__":
    unittest.main()
# ratios: loc_comments=210:214 imports_exports=14:19 calls_definitions=234:18
