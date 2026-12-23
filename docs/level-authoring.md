# Authoring an offline level (schema v1)

Use `levels/ch1/storehouse/` as a working example. The contract is
[`validator/level-v1.schema.json`](../validator/level-v1.schema.json); the loader
validates YAML against it locally. A level directory contains:

| Field | Meaning |
| --- | --- |
| `schema_version`, `id`, `chapter`, `title`, `story`, `concepts` | Version `1`, stable `Lnn` (level) or `Bnn` (boss) ID and player-facing description. |
| `goal`, `concept_card` | Optional public text. Give Expert players a self-contained goal and Guided players a short explanation. Older specs fall back to `story` and `concepts` respectively. |
| `starter_code`, `fixtures`, `reference_solution` | Relative paths to the starter file, fixture directory and solution directory. Fixtures are empty for L01. |
| `allowed_resources` | Explicit allowlist of AWS resource types for this quest. |
| `resource_attributes` | Optional map from every allowed type to its permitted flat attributes. Wiring levels opt in; an absent attribute is rejected. |
| `variable_fixture` | Optional `variables.tfvars.json` inside `fixtures`. A nonempty object of named string inputs opts the level into the Signpost declaration policy. No such opt-in for L01. |
| `checks` | Ordered typed checks, evaluated against `terraform show -json`. |
| `hints`, `tiers`, `trial` | Three hints in increasing detail, the guided/standard/expert starter policies, and an optional trial. These are content, not progress records. |

`plan_resource` counts surviving managed instances of `resource_type`; **every** instance
must have the specified known `attributes`. Nested maps match the requested keys, so a
tag check need not prohibit extra tags. `plan_forbid_actions` rejects named actions and
recognizes a replacement in either create/delete order. Do not assert on values that
are unknown until apply.

In L02, `plan_resource.bindings` also checks the HCL wiring: `var.bucket_name`
means the attribute reads that input directly **and** its planned value matches
the trusted fixture; `local.*` means a direct reference to a local of any name.
Combine the latter with `attributes.tags` so a local must supply the actual tag
map. The `plan_output` check names an output and a resource type/attribute.
Terraform's `output_changes` must have the known value of that planned attribute,
and the output configuration must reference it; a matching literal is not enough.

For Wiring, `plan_reference` checks a direct HCL traversal **and** the matching
configuration reference to a surviving managed target; the target's ID need
not be known. `subnet_in_vpc` compares known IPv4 networks and the required
subnet prefix. `iam_policy` decodes the planned JSON and requires one exact
Allow statement for the specified action and service or resource. `reciprocal_rules`
checks two opposite source/destination edges between distinct groups. Pair
these checks with counts, exact ports/protocol and the no-destroy check.
Only the two IAM policy attributes accept `jsonencode`. Separate rule resources
avoid allowing nested blocks, and no data source is needed.

All levels reject visible AWS credential-shaped strings in every submitted
text file, including comments and auxiliary assets. Use only AWS's published
example credentials in teaching fixtures. Do not copy real keys into fixtures
or reports; a shape check is not a general secret detector.

The Signpost policy allows flat `variable`, `locals`, `output` and allowlisted
resource blocks. The only input names are the fixture keys. `type` (string),
`description`, `sensitive` and `default` are accepted on inputs, but the
runner's explicit `-var-file` supplies every value and overrides all defaults.
Outputs allow `value`, `description` and `sensitive`. Resource attributes are
limited to `bucket` and `tags`; no nested blocks or player variable files.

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

A `Bnn` boss requires a `goal` for the repair and a `boss` section. `symptom`
is all Expert sees before collecting evidence. `log` contains real, offline
Terraform diagnostics: label separate attempts instead of claiming Terraform
emitted all errors in one pass. Each `evidence` and `causes` entry has a
`prompt`, possible `choices` and a private zero-based `answer`. Do not put keys
in public choice labels, game code or hints. The API withholds the next phase
until the preceding set passes. All tiers receive the broken starter in phase
3; only Guided sees its teaching preamble. A repaired boss uses the same
fixture, checks, runner and negative-case conventions as a level.

**Scale policies.** Set `scale_policy` only on the quests that need it.
`guilds` accepts the trusted `guilds: {key: bucket-name}` fixture (1-4 entries),
one S3 block using `for_each = var.guilds`, and locally computed
`aws_iam_policy_document` data with one flat `statement`. `count` is a literal
0-4 or `length(var.guilds)`. Other calls are limited to the input's `map(string)`
type and `values(var.guilds)`; arbitrary maps, ranges, comprehensions and other
data sources cannot expand a plan. `guild_roster` checks every keyed bucket and
the actual policy documents exported from the counted data instances.

`module` allows at most two root calls to the literal `./modules/bucket`, never
nested calls, downloads or computed sources. Include the child under
`modules/bucket/` in every fixture that calls it. `bucket_module` checks the
child inputs and output, both module instances and the planned names and tags.
`locked_module` takes its root from `fixtures/caller.tf` and checks input
descriptions too. Ship only a child in a valid B03 submission. Every submitted
path and byte, including auxiliary child files, passes the same Windows name,
size and secret rules. All chapters have a 20-instance preflight and plan
ceiling, including data reads and resources in child modules.

**State policies.** `archive` and `drift` load one hand-crafted managed S3
instance from the level's trusted `fixtures\seed.json`. Never put a real state
file in source control. The worker places a private copy at `terraform.tfstate`.
`seed_noop` requires that the exact original address and bucket ID survive on
both sides of one `["no-op"]` change. For Archives only, accept a direct
bucket `to` and literal `id`. Validate the HCL, then match the import to that
existing binding **before** permitting a plan. That plan does not import.
An unresolved target must never be handed to `plan`. A separate fixed
read-only worker displays the ledger without processing any submitted files.

`backend` allows no resources. Its sole Terraform block may contain only one
`backend "s3"` with literal `bucket`, `key`, `region`, `encrypt` and
`dynamodb_table`. Grade the `locked_backend` values, `encrypt = true` and
the public question's choice (`lock-answer.txt`, zero-based, from the Scroll).
Its worker stops after backend-disabled init, explicit validate and structure
checks. No backend provisioning or DynamoDB lock acquisition is implied.
For incident material, label real **local** lock errors separately from a
staged remote crash. Reproduce the fixed evidence with `python -m tools.probe_state`.

**Production policies.** Supply synthetic root buckets in `fixtures\seed.json`,
not state from an account or from an apply. `bridge` permits one `lifecycle`
per resource: literal booleans for `prevent_destroy` and `create_before_destroy`,
or a list of bare `bucket`/`tags` names for `ignore_changes`. Only `depends_on`
may refer to other declared root buckets, including declarations in another
submitted file. The `protected_bridge` check looks for the edge in the plan's
**configuration**, not its `resource_changes`. A no-op is insufficient: the
live name, its guard, both original IDs and their no-op actions must also match.

`hall` and `monolith` allow at most two root calls to `./modules/bucket`, string
inputs in the child, literal caller values and direct root-to-module `moved`
blocks. The two-file editor is available immediately at L10, but only after
the evidence and cause phases at B05. `module_moves` requires the entire set
of new addresses, each exact `previous_address`, both IDs and bucket names,
and only `["no-op"]`. Running `state mv` is not part of any check. Reproduce
the fixed casebook evidence with `python -m tools.probe_production`; measure
the actual API reference and negative pairs with `python -m tools.measure_wiring ch5`.

`tools\tasks.cmd test --all` submits every canonical reference solution to the
real API handler and asserts the exact grading stage sequence. For bosses it
first completes both answer phases. Every negative fixture goes through the
same handler and must match its expected failure stage and message; none of
these checks requires a browser, a Godot process or a listening checker port.

**Veteran trials.** A base level can define `trial: {title, goal, hints, checks}`
with three new hints and at least one additional check. Trial grading appends
these checks; it never replaces the base requirements. Put the full passing
submission under `trial\solution`. The base reference doubles as the
base-valid, trial-insufficient example; an optional `trial\bad.tf` is appended
to its `main.tf` to demonstrate a plausible wrong answer. Neither fixture is
served to the game. Register the expected failure message in `test_levels.py`.
Only the Archives trial admits one extra declaration: a `record_id` output
whose value is the direct traversal `aws_s3_bucket.records.id`.
