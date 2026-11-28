# Local agent skills

This directory contains repo-local copies of canonical skills from
`The-Interdependency/skill-lib`.

Source commit: `6c74efbb1d5bd02e13ff227ee9a66a49fe03086a`

The exact file hashes are in `SOURCE.json`. After a canonical refresh, update
that manifest, this pin, `docs/MSDMD.md`, and the supplemental parser dependency
in `tools/msdmd_native/readers.json`, then run `python tools/collect_msdmd.py --write`
and `python tools/collect_msdmd.py --check` from the repository root.

Repo-local copies are not the source of truth. Edit `skill-lib` first,
then propagate from the canonical source.

Skills refreshed from the source commit above:

- `msdmd/`
- `doc-build/`
- `cap-build/`
- `deps-build/`
- `owner-build/`
- `test-build/`
- `meta-module-build/`
- `risk-boundary-build/`
- `ratios/`
- `llms-build/`
- `fresh-making/`
- `interdependent-work-graph/`
- `the-interdependency/`
- `repo-audit-repair/`
- `skill-usage/`
