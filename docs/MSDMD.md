# Native MSDMD in OPH

Source commit: `6c74efbb1d5bd02e13ff227ee9a66a49fe03086a`

The fork consumes `The-Interdependency/skill-lib` at this exact source commit.
Its native-first MSDMD contract
supersedes compulsory copies of native metadata into comment blocks. The
canonical reference collector remains block-only. This repository owns a
separate, explicitly versioned native adapter; the canonical parser is vendored
unchanged for genuine supplemental declarations.

## Scope and commands

`msdmd-policy.json` is the executable scope declaration. Every Git-index path
appears in the inventory, including documents, binaries, vendored skills, and
generated outputs. Current source bytes are hashed without executing them.
Generated outputs are excluded from their own input digest and validated by
the freshness receipt. Vendor copies are excluded from OPH's adoption counts
but verified against their exact source manifest. The source pins in this
document, the vendored README, and the reader manifest must agree with
`.agents/skills/SOURCE.json`; contradictory provenance fails collection.

```sh
npm ci --ignore-scripts --prefix tools/msdmd_native
python -m unittest discover -s tools -p test_msdmd_native.py
python tools/collect_msdmd.py --write
python tools/collect_msdmd.py --check
```

Python 3.12.14, `PyYAML==6.0.3`, and `jsonschema==4.26.0` are the recorded
adapter runtime. It reuses the repository's existing dependency pins.
The acceptance suite also uses Node 24.22.1 and locked TypeScript 5.8.3 to compile
and import the generated public module with its JSON payload, and to reject
malformed source revisions. Install these test dependencies once; collection
itself remains Python-only. After installation, no Lean toolchain, network access,
credential, scientific module import, or scientific simulation is needed.
The same commands run on a VM and in GitHub Actions.

## One collection, source-owned meaning

`observer-patch-holography_msdmd.json` is the versioned native collection.
Its machine schema is `tools/msdmd_native/collection.schema.json`.
The root TypeScript entry, status report, and `llms.txt` derive from it.
The receipt binds those outputs, all authoritative inputs, effective policy,
reader implementations, and parser runtime. Editing an output by hand fails
the freshness check.

Each source carries its exact digest and Git blob identity. A fact's address
combines repository, source path, content identity, and syntax location or
structural pointer. Nested native data remains available through the immutable
raw source, including unrecognized fields and repeated values. This avoids
copying large receipts or arbitrary strings into a second authority.

Reader capabilities and limits are declared in
`tools/msdmd_native/readers.json`. Python uses AST and token readers; JSON
rejects duplicate keys and non-finite numbers; YAML uses syntax nodes without
object construction. Lean receives an explicitly partial lexical outline;
the collector does not elaborate or certify proofs. TeX, BibTeX, binaries,
and unsupported conventions retain their source identities and visible gaps.

One existing survey, `code/particles/runs/flavor/k1_carrier_readout_survey.json`,
uses Python's JSON extension with 12 literal `NaN` values. Its owning writer,
`code/particles/flavor/run_k1_carrier_readout_survey.py`, emits that format.
An explicit dialect selection preserves those tokens and their JSON Pointers;
it does not convert them into nulls, strings, or finite measurements. All other
JSON inputs retain strict RFC-8259 syntax checks.

The strict profile requires readable source identities, valid supported syntax,
required OPH registries and instruction sources, exact vendoring, the adapter's
module plan and witness linkage, and fresh outputs. Required unresolved scope,
conflicts, invalid declarations, missing inputs, and stale outputs fail. Broader
semantic extraction and unassigned stewardship remain visible optional unknowns.
This is a declared profile, not a claim of complete semantic coverage.

## Evidence and ownership

OPH claim-to-evidence links mean **declared evidence**. The native status of a
claim or receipt is retained through its source pointer; collection never
promotes it to independent verification. Each claim's required `evidence` value must
be an array of strings; malformed shapes produce required invalid-source
diagnostics without publishing character, object-key, or partial-array links.
Python tests are syntactically observed
test candidates until executed by a separate test runner. A Lean theorem
declaration is not a successful Lean build.

For this adapter, source-owned `CONTRACTS` and test-owned `CHECKS` supplement
otherwise unexpressed obligations. Cross-file links use `path#CONTRACTS/id`;
bare IDs are deliberately rejected. Duplicate IDs remain conflicts. Test call
targets resolve statically; the collection does not execute them.

Missing blocks are reported only as block adoption. Documentation, symbols,
imports, requirements, schema declarations, workflow permissions, and scientific
registries retain their native owners. No CODEOWNERS is invented, and a paper's
ownership field is not mapped to human review ownership.

## Source preservation and migration

The initial adoption does not edit existing scientific sources or hash-bound
artifacts. New Python adapter files have canonical named ratio seals. Their
ratios are verified with the unchanged canonical computer. Existing Python
seal adoption is counted separately; no ratio values are inferred for Lean.

Consumers must explicitly accept `oph.msdmd.native/v1`. The legacy
`MsdmdCollection` / block visualizer cannot represent this collection and must
not be used as a lossless consumer. The root entry enforces schema negotiation.

Rollback is one revert of the adapter, dedicated workflow, vendored subset,
and generated outputs. Scientific verification continues through OPH's native
tools and workflows.
