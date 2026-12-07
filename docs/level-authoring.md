# Authoring an offline level (schema v1)

Use `levels/ch1/storehouse/` as a working example. The contract is
[`validator/level-v1.schema.json`](../validator/level-v1.schema.json); the loader
validates YAML against it locally. A level directory contains:

| Field | Meaning |
| --- | --- |
| `schema_version`, `id`, `chapter`, `title`, `story`, `concepts` | Version `1`, stable `Lnn` ID and player-facing description. |
| `goal`, `concept_card` | Optional public text. Give Expert players a self-contained goal and Guided players a short explanation. Older specs fall back to `story` and `concepts` respectively. |
| `starter_code`, `fixtures`, `reference_solution` | Relative paths to the starter file, fixture directory and solution directory. Fixtures are empty for L01. |
| `allowed_resources` | Explicit allowlist of AWS resource types for this quest. |
| `checks` | Ordered typed checks, evaluated against `terraform show -json`. |
| `hints`, `tiers`, `trial` | Three hints in increasing detail, the guided/standard/expert starter policies, and an optional trial. These are content, not progress records. |

`plan_resource` counts surviving managed instances of `resource_type`; **every** instance
must have the specified known `attributes`. Nested maps match the requested keys, so a
tag check need not prohibit extra tags. `plan_forbid_actions` rejects named actions and
recognizes a replacement in either create/delete order. Do not assert on values that
are unknown until apply.

L01 accepts flat `.tf` files and optional `.txt`/`.tftpl` assets. Declare resources,
not the AWS provider: the runner supplies it. `file()` and `templatefile()` need a
literal submitted filename; templates can interpolate simple variable names only.
Provisioners, data sources, module calls, provider selection, backend configuration,
overrides, heredocs and unlisted functions are rejected before `terraform init`.

Add a passing `solution/` and one directory under `bad/` for every known mistake.
Record each directory's expected failing stage and a diagnostic substring in
`bad/expected.yaml`. Pytest discovers the directories automatically; a sandbox error
or unrelated Terraform failure is **not** an acceptable negative result. Run
`tools\tasks.cmd test --all` for all level regressions (`test` alone omits real
Terraform invocations) and `tools\tasks.cmd lint` for formatting and
authoring diagnostics. Keep fixtures on a local disk; Windows device names, hard
links and reparse points (including junctions) are not valid player files.

Put Guided-only starter notes in consecutive `#` lines at the very top of the
starter. Standard removes just that preamble, not comments inside the HCL. The API
serves the starter and fixture filenames, never `solution/`, `bad/` or the checks.
