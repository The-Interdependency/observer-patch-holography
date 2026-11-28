# Working in this OPH fork

This fork adds The Interdependency's MSDMD metadata tooling to Observer Patch
Holography. Scientific statements remain owned by the OPH sources.

## Source authority

- Read `claims/axiom_registry.yaml` and `docs/AXIOM_REFERENCE.md` for the axiom basis.
- Read `claims/claim_registry.yaml` for claim scope, premises, status, and declared evidence.
- Read `claims/physical_identification_registry.json` for unresolved physical identifications.
- Read `REPRODUCE.md` for scientific verification commands. Metadata extraction does not run them.
- Preserve source-local licenses, frozen artifacts, and existing receipt bindings.
- Keep declarations, syntax, reported results, and independently verified results distinct.
- Do not infer a physical identification, a discharged premise, or an owner from a filename, successful metadata check, test name, or commit author.

## Metadata changes

Load `.agents/skills/msdmd/SKILL.md` and the applicable companion skills before
changing metadata ingestion. Exact canonical provenance is in
`.agents/skills/SOURCE.json`. Local implementation and scope are documented in
`docs/MSDMD.md`; the current generated inventory is `docs/MSDMD_STATUS.md`.

Consume native declarations where they live. Supplemental blocks are for
otherwise unexpressed information. Do not insert blanket annotations into
scientific inputs or frozen receipts. New adapter modules are covered by the
native plan in `tools/msdmd_native/plan.json`; new Python adapter files carry
the canonical computed ratio seals. Existing scientific modules are inventoried
without a retroactive source rewrite.

After editing or adding tracked sources:

```sh
git add <intended-source-paths>
npm ci --ignore-scripts --prefix tools/msdmd_native
python -m unittest discover -s tools -p test_msdmd_native.py
python tools/collect_msdmd.py --write
python tools/collect_msdmd.py --check
```

Stage the generated outputs too. The collector reads current bytes at indexed
paths; it never silently picks up untracked files. `--check` is read-only and
rejects stale outputs. Exact Git blobs and SHA-256 input identities make this
work locally, on a VM, and in CI without relying on workflow timestamps.
The acceptance suite requires Node 24.22.1 and the locked TypeScript compiler
to exercise the generated module's import; the collector itself uses Python.

Unknown information remains `hmmm` with its reason. The metadata gate covers
the declared native profile, not universal documentation completeness or a full
formal/empirical audit. Treat collection schema v1 as incompatible with the
legacy block-only MSDMD schema; do not silently flatten it for old consumers.

## Unresolved stewardship

hmmm: repository-wide review/operational ownership and ongoing adapter
stewardship have not been explicitly assigned. `owner_paper` names a claim's
source paper; it does not appoint a human maintainer.
