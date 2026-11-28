# ratios: loc_comments=101:2 imports_exports=9:4 calls_definitions=47:4
"""Use the exact canonical parser on real comments, with scoped identities."""
from __future__ import annotations

from pathlib import Path
import io
import re
import sys
import tokenize
from urllib.parse import quote

SKILLS = Path(__file__).resolve().parents[2] / ".agents" / "skills"
sys.path.insert(0, str(SKILLS))
from msdmd.parsers.universal import parse_text, parse_ratios, ratios_placement
from ratios.ratios_check import COMPUTERS


def supplemental(comments: str) -> list[dict]:
    """Comments were isolated by Python tokenize, never by matching source strings."""
    lines, entries, active, start, fields = comments.splitlines(), [], None, 0, set()
    current_id = False
    for number, line in enumerate(lines, 1):
        opening = re.fullmatch(r"# === ([A-Z][A-Z0-9_]*) ===", line)
        closing = re.fullmatch(r"# === END ([A-Z][A-Z0-9_]*) ===", line)
        if opening:
            if active is not None:
                raise ValueError("nested supplemental block")
            active, start, fields = opening[1], number, set()
            current_id = False
        elif closing:
            if active != closing[1]:
                raise ValueError("unmatched supplemental fence")
            block_text = "\n".join(lines[start - 1:number])
            parsed = parse_text(block_text, active)
            if not parsed:
                raise ValueError("empty supplemental block")
            entries.extend({"block": active, "fields": entry, "lines": [start, number]} for entry in parsed)
            active = None
        elif active:
            if re.fullmatch(r"#\s*id:\s*\S+\s*", line):
                fields = set()
                current_id = True
            elif line.strip() not in ("", "#"):
                field = re.fullmatch(r"#\s+([a-z_][a-z0-9_]*):\s*(.+?)\s*", line)
                if not current_id or not field or field[1] in fields:
                    raise ValueError("malformed or duplicate supplemental field")
                fields.add(field[1])
    if active:
        raise ValueError("unterminated supplemental block")
    return entries


def address(repository: str, row: dict, pointer: str) -> str:
    return f"{repository}@sha256:{row['sha256']}/{quote(row['path'], safe='/')}#{quote(pointer, safe='/')}"


def reconcile(repository: str, rows: list[dict], entries: dict[str, list[dict]]) -> tuple[list, list]:
    by_path = {row["path"]: row for row in rows}
    declarations, contracts, checks, diagnostics = {}, {}, [], []
    for path, items in sorted(entries.items()):
        for item in items:
            fields, block = item["fields"], item["block"]
            key = path + "#" + block + "/" + fields["id"]
            if key in declarations:
                diagnostics.append({"path": path, "kind": "conflict", "reason": "duplicate supplemental identity", "required": True})
                continue
            declarations[key] = address(repository, by_path[path], block + "/" + fields["id"])
            if block == "CONTRACTS":
                contracts[key] = "deprecated" in fields
                if "deprecated" in fields:
                    diagnostics.append({"path": path, "kind": "deprecated", "reason": "retired source obligation: " + str(fields["deprecated"]), "required": False})
                    continue
                if not fields.get("given") or not fields.get("then") or "call" in fields:
                    diagnostics.append({"path": path, "kind": "invalid", "reason": "invalid source obligation", "required": True})
            if block == "CHECKS":
                checks.append((path, key, fields))
    relations = []
    for path, key, fields in checks:
        symbols = by_path[path].get("metadata", {}).get("symbols", [])
        target = fields.get("call", "")
        candidates = [symbol for symbol in symbols if symbol["scope"] == [target[6:]]]
        resolved = target.startswith("self::") and len(candidates) == 1 and all(
            symbol["kind"] == "FunctionDef" and symbol.get("required_parameters", 0) == 0 and not symbol.get("conditions")
            for symbol in candidates
        )
        if not resolved or not all(fields.get(field) for field in ("proves", "mutates", "cleanup")):
            diagnostics.append({"path": path, "kind": "invalid", "reason": "unresolved or incomplete CHECKS witness", "required": True})
        for reference in fields.get("proves", "").split(","):
            reference = reference.strip()
            if reference not in contracts:
                diagnostics.append({"path": path, "kind": "unresolved", "reason": "CHECKS requires a resolving path#CONTRACTS/id target", "required": True})
                continue
            contracts[reference] = True
            relations.append({"from": declarations[key], "to": declarations[reference],
                              "kind": "claims_proves", "standing": "declared", "call_resolved": resolved})
    for reference, covered in contracts.items():
        if not covered:
            diagnostics.append({"path": reference.split("#")[0], "kind": "missing", "reason": "source obligation lacks an explicitly linked witness", "required": True})
    return relations, diagnostics


def ratio_status(data: bytes, required: bool) -> dict:
    encoding, _ = tokenize.detect_encoding(io.BytesIO(data).readline)
    text = data.decode(encoding)
    comments = "\n".join(token.string for token in tokenize.generate_tokens(io.StringIO(text).readline) if token.type == tokenize.COMMENT)
    entries = parse_ratios(comments, "#")
    if not entries:
        return {"status": "missing" if required else "not-adopted", "required": required}
    expected = {name: computer(text) for name, computer in COMPUTERS.items()}
    valid = all(ratios_placement(text, "#")) and len(entries) == 6
    for name, value in expected.items():
        valid = valid and [e["value"] for e in entries if e["id"] == name] == [value, value]
    return {"status": "verified" if valid else "invalid", "required": required,
            "method": "skill-lib/ratios/ratios_check.py named-form computers"}
# ratios: loc_comments=101:2 imports_exports=9:4 calls_definitions=47:4
