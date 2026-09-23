# ratios: loc_comments=51:1 imports_exports=10:1 calls_definitions=28:1
"""Collect OPH native metadata; --check is read-only, --write publishes views."""
from __future__ import annotations

import argparse
from importlib.metadata import version
import json
from pathlib import Path
import sys

from msdmd_native.collection import collect
from msdmd_native.inventory import read_regular
from msdmd_native.publication import check_outputs, render, write_outputs
from msdmd_native.readers import strict_json


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--check", action="store_true", help="fail on required gaps or any stale generated output")
    mode.add_argument("--write", action="store_true", help="write validated derived outputs, with receipt last")
    args = parser.parse_args()
    if sys.version_info[:3] != (3, 12, 14):
        parser.error("the declared native profile requires Python 3.12.14")
    if version("PyYAML") != "6.0.3" or version("jsonschema") != "4.26.0":
        parser.error("native profile requires PyYAML==6.0.3 and jsonschema==4.26.0")
    root = args.root.resolve()
    if root != Path(__file__).resolve().parents[1]:
        parser.error("run the target checkout's own collector so its reader identity is authoritative")
    policy = strict_json(read_regular(root, "msdmd-policy.json").decode())
    if policy.get("schema") != "oph.msdmd.policy/v1":
        parser.error("unsupported policy schema")
    collection = collect(root, policy)
    print(json.dumps(collection["coverage"], sort_keys=True))
    if collection["coverage"]["required_failures"]:
        for diagnostic in collection["diagnostics"]:
            if diagnostic["required"]:
                print(json.dumps(diagnostic, sort_keys=True))
        return 1
    outputs = render(collection)
    if set(outputs) != set(policy["generated"]):
        parser.error("policy output set differs from implemented publication set")
    if args.write:
        write_outputs(root, outputs)
        print("Wrote the native collection, its views, and the freshness receipt.")
    elif args.check:
        stale = check_outputs(root, outputs)
        if stale:
            print("Stale or missing generated outputs: " + ", ".join(stale))
            return 1
        print("Native profile and generated-output freshness: PASS.")
    else:
        print("Inventory only; behavior verification and publication freshness were not checked.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
# ratios: loc_comments=51:1 imports_exports=10:1 calls_definitions=28:1
