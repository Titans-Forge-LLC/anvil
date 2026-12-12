# Persistent coding workbench — experimental preview

**New here? [Follow the first-edit guide](START_HERE.md)** for prerequisites, a small exercise, expected results, and troubleshooting.

Keep a local model resident while requesting related edits. ANVIL retains an
exact-response cache, token-identical causal KV prefixes, and the last complete
answer as a candidate draft. The target verifies draft tokens in blocks; on the
first mismatch it rolls back rejected KV rows and continues normally.

This is a single-file proposal loop, not an autonomous coding agent.
It reads only the file you select, returns replacement text and a review diff,
and never applies changes. By default it does not execute generated code or call tools.
The optional check runner below executes a candidate only when explicitly requested.
Explicit patch
export can create a new file at a destination you choose. No server
or telemetry is started. Treat output as untrusted code requiring review.

## Run

### Installed command

Install this development checkout with `python -m pip install .` inside a virtual
environment. It provides `anvil-workbench` and `python -m anvil_workbench` without
installing a model, server, or MLX. The examples using
`python experiments/workbench.py` remain valid from a checkout; replace that
prefix with `anvil-workbench` when using the installed command. Relative project,
checkpoint, plan and export paths refer to your working directory, not the
installed package. See [the installation steps](START_HERE.md).

The canonical implementation lives in `src/anvil_workbench/`; the older
`experiments/` entry points are compatibility launchers. The wheel contains no
experiment results, private checkpoints, models or test fixtures. The optional
runner still requires macOS sandbox-exec and fails closed elsewhere.

### Run declared checks and correct once (macOS)

The optional runner closes the proposal/check/correction loop without modifying
the live project. It needs macOS with `/usr/bin/sandbox-exec`; other platforms
retain the existing workbench and external-report workflow. There is no
unrestricted execution fallback, model installation, or background service.

From the repository root, enable the small public exercise's existing checks:

```sh
python experiments/workbench.py --backend offline --interactive --project-root . \
  --test-root . --test-plan examples/workbench_checks.json
```

Load a saved checkpoint, then select `v`. With a model backend, propose the
sample edit first (return zero for empty input, preserve other cases), then `v`.
If checks fail, `c` asks for the current intent and must-preserve behavior. For
an unrevised proposal created in this session, press Enter to reuse its exact
initial request, or type the full current requirements to override it. It makes
one corrective model request and runs the same frozen checks on the new
candidate. A second correction on that in-memory lineage is refused. Failure
retains reviewable work for handoff; nothing is applied. Manual `r` revisions
remain available. Restarting restores code, not the correction counter or evidence.
Manual revisions and imported checkpoints have no automatic intent default:
supply the full current requirements rather than silently reusing an older task.
The 4,000-character correction-intent limit remains; longer initial requests need
an explicit concise version and are never truncated. Intent is held in the
bounded in-memory proposal session, not saved in v1 checkpoints or test receipts.
The explicit job-capsule workflow below can save it as private, untrusted data.

JSON-lines clients enable the same flags and explicitly send:

```json
{"run_checks":"p1"}
{"repair_once":"p1","max_tokens":1024}
```

Omitting `instruction` uses the initial request only when available as described
above. Alternatively supply the complete current intent explicitly:

```json
{"repair_once":"p1","instruction":"Return zero for empty input; preserve positive and negative averages.","max_tokens":1024}
```

The correction result reports `instruction_source` as `retained_initial_request`
or `explicit`. Neither mode bypasses a current failing local check, stale-input
rejection, the one-correction limit, or the offline-generation prohibition.

The plan has exactly four fields: `schema` (`anvil-python-check-plan-v1`),
`files` (1..64 project-relative regular files), `test_file` (a declared Python
entry point), and `timeout_seconds` (1..120). Include the candidate source,
tests, and their local imports/fixtures. No directory crawling occurs. Inputs
are limited to 1 MiB each and 8 MiB total; symlinks and path traversal are refused.
The plan and every input are frozen when the session starts. Changes require
an explicit restart/reload, not silent acceptance. The model cannot choose the
plan, environment, test command, or timeout.

Checks run under the current Python interpreter in a separate process with a
minimal environment. The snapshot is read-only; only temporary scratch is
writable. Network and subprocess creation are denied. The interpreter runtime,
system libraries, and parent-directory metadata are readable; this is not a VM
or protection against interpreter/kernel vulnerabilities. Use reviewed test
entry points. Scratch has no aggregate storage quota. The runner supports
in-process Python tests, not arbitrary shell commands or subprocess-based suites.
`ANVIL_JOB_CANDIDATE` names the substituted snapshot file for test scripts that
need it. A timeout kills the process group; stdout/stderr have 1 MiB limits each.

Outcomes are `executed_zero_exit`, `executed_nonzero_exit`, `timed_out`,
`runner_error`, or `stale`. Zero exit is **not** an assertion that all intended
tests ran, that coverage is adequate, or that the candidate satisfies user intent.
Candidate code can interfere with in-process tests. No outcome grants approval.
Evidence records source, candidate, input, plan, interpreter and sandbox-profile
hashes, exit status, a bounded output tail, and total check elapsed time including
snapshot construction and validation. It is local evidence, not remote attestation.
Outputs can contain private data: keep receipts private. Only an explicit `c` /
`repair_once` sends a bounded failure tail to the configured model.

Saved checkpoints still contain code only. Revisions and restored checkpoints
do not inherit a locally executed result. External reports remain separately
labelled, unauthenticated reports and cannot authorize a correction by themselves.

### Save a transaction and resume without a model

At the review prompt, choose `s` and save a new file such as
`work.anvil-checkpoint.json`. It contains the proposed source, editable scope,
project-relative source path and content checksums. Keep it private: checkpoints
contain code and are neither encrypted nor authenticated. They do not contain
model weights/KV state, API credentials, an approval, or a proof of correctness.
New files request owner-only permissions on POSIX systems; filesystem protections
on other platforms depend on the local environment. Existing files are not overwritten.

You can close the session, stop the model, and reopen the workbench offline:

```sh
python experiments/workbench.py --backend offline --interactive --project-root /path/to/project
```

At `File:`, enter `:load work.anvil-checkpoint.json`. ANVIL checks the source hash,
scope and reconstructed proposal before displaying the diff and imported scope.
Review/export/save needs no model. To request a new revision, restart with a model
backend and load the checkpoint there. Changed source is refused; there is no
automatic rebase. Scope checks prevent a named-function checkpoint from changing
surrounding bytes. Whole-file checkpoints retain whole-file scope. Checksums
detect corruption, not an attacker who rewrites both the data and its checksums;
review the imported scope and diff, and do not treat an unknown checkpoint as trusted.

JSON-lines equivalents (all operations are explicit):

```json
{"save":"p1","project_root":"/path/to/project","output":"/path/to/work.anvil-checkpoint.json"}
{"load":"/path/to/work.anvil-checkpoint.json","project_root":"/path/to/project"}
```

Restore assigns a new session proposal ID and reports zero model requests.
It does not preserve or certify a model's identity, reasoning, test results or
review approval. No generated code is executed or applied. Checkpoints larger
than 8 MiB are refused. This is explicit proposal persistence, not automatic
semantic caching or reuse after dependencies change.

### Resume a single-function job after unrelated edits

Development preview: a job capsule retains the **task and an untrusted draft**,
not a cached decision or a semantic validity certificate. Use it when one
top-level Python function still needs the same change after another function
was edited. Existing v1 checkpoints keep their whole-source equality rule.

At the review prompt choose `j`, confirm the current intent, then choose a new
private file inside the project, for example `work.anvil-job.json`. In other
repositories, exclude this path locally and check it with `git check-ignore`
before saving. Capsules can contain complete source and test output. Enter reuses
the initial request only if it is still known in this session. After a revision
or restore, supply the full current intent explicitly. Close the workbench and
reopen offline using the command above. At `File:`, enter:

```text
:resume work.anvil-job.json
```

The saved intent is displayed as escaped untrusted text. Confirm `y` only if it
exactly describes your current task. ANVIL checks the stored source/candidate,
requires the selected function and explicitly named helpers to be unchanged,
and screens the module's imports, globals, signatures, defaults, decorators and
classes for AST equality. Changed bodies of other top-level functions and
comments can pass this screen. ANVIL reconstructs only the selected function
against the **current** file, preserving every other current byte.

Resume makes no model request, runs no tests, applies nothing and restores no
approval. Old check output is labelled historical and untrusted. Start/reload
with a fresh operator-selected test plan to run `v`, then review the current
diff before exporting. Further source changes make that exported proposal
stale, just as for a new proposal. Changed intent, helpers or module environment
requires a fresh assessment; there is no automatic fallback. Changed selected
code still blocks strict resume, but you can reconcile it explicitly below.

JSON-lines equivalents:

```json
{"save_job":"p1","project_root":"/path/to/project","output":"/path/to/project/work.anvil-job.json"}
{"resume_job":"/path/to/project/work.anvil-job.json","project_root":"/path/to/project","instruction":"The exact current task text saved above."}
```

`save_job` accepts an optional explicit `instruction`. `resume_job` requires it
and compares it exactly; it never infers intent from a file. Capsules bind one
named function and at most four explicit same-file helpers. Whole-file and
multi-function jobs are unsupported. Files are bounded, strictly typed, refuse
duplicate JSON keys, and request owner-only creation without overwriting.

Keep capsules private: they contain complete source/candidate text, task text
and possibly check output. Checksums detect corruption, **not authentication**.
Compatibility does not prove dependency completeness, correct behavior or
unchanged intent: a changed function can affect the task through an undeclared
dependency. Fresh checks and review remain necessary. This is explicit draft
continuation, not certified computation reuse or an autonomous action layer.
Ordinary saved Git patches can also avoid regeneration; any economic comparison
must include that baseline and all fresh checks, not assume a model is called
again after every edit.

### Reconcile a changed selected function without regeneration

Offline development preview: use `:inspect work.anvil-job.json` to see the
private base, current and retained function, compatibility reasons and current
source SHA-256. It creates no proposal and runs nothing. Text is untrusted,
escaped data. Keep this view private, just like the capsule.

If the selected function's body changed, resolve it yourself using an editor
or ordinary Git three-way tools. Save **only the resolved function** in a
UTF-8 file inside the project (32 KiB maximum). Then use
`:resolve work.anvil-job.json`, confirm the unchanged task and select that
file. The workbench binds the import to the source hash displayed by its
inspection. A further source edit refuses the import.

JSON-lines equivalents:

```json
{"inspect_job":"/path/to/project/work.anvil-job.json","project_root":"/path/to/project","instruction":"The exact current task text saved above."}
{"resolve_job":"/path/to/project/work.anvil-job.json","project_root":"/path/to/project","instruction":"The exact current task text saved above.","replacement":"/path/to/project/resolved.py","current_source_sha256":"COPY_THE_INSPECTION_SOURCE_SHA256_HERE"}
```

Import preserves all current bytes outside the selected function, validates
the candidate through normal syntax/scope gates and produces a new unapproved
draft. Declared helpers and the module-environment screen must still match the
saved base. No old test result, permission or approval is restored; run fresh
checks and review the current diff. Invalid/extra scope, no-ops, stale source,
changed intent and incompatible dependencies are refused. The current capsule
and source are not modified. No model is called.

This is **operator-authored reconciliation**, not automatic merging, semantic
equivalence, or certified reuse. A clean merge can silently combine conflicting
behavior even when its hunks do not overlap. The importer cannot establish that
you preserved every intended current change. Ordinary Git can also retain and
resolve work without inference; this feature makes that workflow accessible
inside ANVIL, not faster than Git or proof of cheaper completed jobs.

### Optional model-assisted reconciliation

Development preview: `:reconcile work.anvil-job.json` first inspects the private
base/current/retained function, confirms the unchanged current task, then asks
whether to send these function texts and declared helpers to the configured model
backend. It requests **one draft**, not an automatic merge or approval.

The JSON-lines equivalent is an explicit generation request:

```json
{"reconcile_job":"/path/to/project/work.anvil-job.json","project_root":"/path/to/project","instruction":"The exact current task text saved above.","current_source_sha256":"COPY_THE_INSPECTION_SOURCE_SHA256_HERE","max_tokens":1024}
```

Only a changed selected-function body is supported. Changed helpers, module
environment, signatures, task text or stale inspected source require a fresh
assessment. If the selected function is unchanged, use model-free `resume_job`.
The three functions are capped at 32 KiB each, declared helpers at 8 KiB, and
combined escaped prompt content at 64 KiB. Backend context limits also apply.

The model can return `ANVIL_UNRESOLVED`. Incomplete, invalid or out-of-scope output
and source/capsule changes discard the draft; no automatic retry follows. Accepted
syntax produces only a new unapproved proposal, preserving current bytes outside
the selected function. No tests run, old evidence is not imported, and no patch is
applied. Use the ordinary fresh-check and review flow before export.

`completion_invocations` counts calls to the configured completion interface;
`completion_statistics` retains available backend counters. This does not equate
one invocation with one engine forward pass or necessarily a new HTTP generation
(a separately enabled exact-response cache can serve it). No completion is made
in offline mode. Source/drafts can contain private information; select a backend
you are permitted to send them to. No task or source changes gain new authority.

This feature reduces manual handoff friction. Deterministic test fixtures do not
establish model reconciliation quality, human time saved, reusable reasoning or
an economic advantage over ordinary Git and a competent coding assistant. A valid
function can still discard intended behavior: **reviewable is not correct**.

### Coherent changes across several functions

Select 2..4 comma-separated function numbers in interactive mode, or send:

```json
{"file":"/path/to/benchmark.py","symbols":["stream","main"],"instruction":"Handle missing stream timings and update their caller consistently.","max_tokens":2048}
```

ANVIL sends only those functions in one request. The model returns literal edit
lists, grouped by function. ANVIL reconstructs the complete file and compiles it
without executing it. Unknown/missing functions, ambiguous or overlapping edits,
escaped function scope, incomplete output, or changed disk source reject the
entire transaction. No partial proposal is retained. Text outside the selected
functions is preserved. Every selected function must be acknowledged; an empty
edit list explicitly leaves it unchanged. A wholly unchanged bundle is rejected.

The same revision ID and explicit patch export flow works for the bundle.
Revisions cannot expand its editable scope. An exact outer `json` Markdown fence
may be removed without another model call; the original response is retained and
`envelope_normalization` records that presentation repair. Prose-wrapped responses
are not extracted. All ordinary syntax/source/scope checks still apply.

This is a same-file transaction, not automatic dependency discovery or a proof
that the changes are correct. The user selects the related functions. Tests and
review must still check their behavior. Raw source drafting is unsupported here;
no source is applied or generated code executed. One transaction saves a request
boundary, but larger responses or corrections can erase its time advantage.

### Review a local edit without writing JSON

With a local Splash server already running, start the human-facing mode:

```sh
python experiments/workbench.py --backend splash --interactive --project-root /path/to/project
```

The same `--interactive --project-root` flags work with the MLX backend and its
required `--model` argument. The shell asks for a Python file inside that root,
lists its unambiguous top-level functions, and lets you choose one editable
function or the whole file. You may explicitly name up to four read-only helpers
from that file. Enter an instruction, inspect the source-bound diff, then choose
whether to revise, export a patch, or leave it. There is no automatic patch
application, test execution, or source crawling. Export creates a new patch file
inside the project root only after you request it; an existing destination is
never overwritten. The default output budget is 1,024 tokens; use
`--max-tokens N` (up to 4,096) for a larger replacement. The model's own context
limit still applies. The original JSON-lines interface remains available for
automation and exact request control.

This is an interaction improvement, not a demonstrated coding-quality or
end-to-end speed gain. Keep the model server and project local; displayed diffs
and exported patches may contain private code.

### Use an existing local Splash server

```sh
python experiments/workbench.py --backend splash --splash-url http://127.0.0.1:8000
```

Use the same file/function requests and `revise` IDs described below. This client
path needs only Python, not MLX. An optional `--model` identifies the package
already served; it does not download it. Set `SPLASH_API_KEY` in both processes
if the server requires authentication. No key, request body or server error body
is logged by the adapter. Output proposals can contain private code; do not
publish them inadvertently.

This integration delegates generation to Splash's documented non-streaming chat
completion API with reasoning disabled. Splash owns its model, learned drafter,
KV cache and kernels; ANVIL owns the source-bound proposal/revision workflow.
ANVIL's MLX `--source-draft` and `--ordinary` flags are rejected on this backend.
An HTTP wrapper does **not** combine ANVIL source verification with DFlash.
That requires a separate engine-level candidate-verification hook and correct
target/drafter state synchronization. Unknown engine counters are reported as
null, not invented as zero or one. HTTP request counts and elapsed time are local
measurements. Server model-loading cost is not measured by this adapter.

Only literal loopback HTTP endpoints are accepted (127.0.0.1 or ::1); proxies
and redirects are disabled. The server is a trusted local dependency: ANVIL
does not attest its identity or sandbox its internals. Truncated outputs are
incomplete; tool-call/refusal/malformed responses are rejected. There are no
automatic retries, server installs, downloads, server restarts or source writes.
Interactive mode checks the model catalog with a bounded authenticated GET
and a three-second timeout before reading source. It rejects an empty or invalid
catalog or an unadvertised requested model without retrying. This checks API
availability, not model loading or generation.
The JSON-lines startup `ready` event means the client is accepting requests, not that the
server has passed a readiness check.

Status: fixture tests include proposal revision and failure boundaries. A
[live Splash 1.0 / 27B smoke](SPLASH_LIVE_SMOKE.md) completed 12 requests with
six identical direct/ANVIL output pairs. Live revision behavior and engine-level
combined source drafting remain unqualified. This is not an ANVIL speedup claim.
Follow [upstream installation and serving instructions](https://github.com/incoai/splash#quick-start)
to start a server before using the adapter. Then compare the same editing requests
directly and through ANVIL, counting review, retries, startup and total request
cost. Do not multiply independent speedup headlines.

### Use an existing local TensorFold server

```sh
python experiments/workbench.py --backend tensorfold --tensorfold-url http://127.0.0.1:18420 --model SERVED_MODEL --interactive --project-root /path/to/project
```

The same proposal, revision and explicit patch-export flow works with TensorFold.
Install and start the engine separately using [TensorFold's instructions](https://github.com/ashhart/TensorFold).
The client never downloads or loads a model. Thinking is off by default for bounded
code proposals; `--thinking on` enables it. Omitted sampling options use the
server's defaults. Set `--temperature`, `--top-p`, `--top-k` and `--seed` explicitly
when comparing runs. `--ordinary` sends `draft: false` for TensorFold's serial
comparison while retaining its prefix cache. `--source-draft` is unsupported.

Example reproducible sampling options: `--temperature 1 --top-p 0.95 --top-k 20
--seed 1234`. Reasoning effort is a separate Splash option; TensorFold uses the
thinking switch. If an authenticated local proxy fronts TensorFold, its key can
be supplied through `TENSORFOLD_API_KEY`; the client does not use `SPLASH_API_KEY`.

Receipts preserve server-reported cached tokens, prefill/first-token/total timing,
decode rate, and drafted/accepted token counts under `server_metrics`. Missing
counters remain null. `completion_seconds` measures local HTTP elapsed time,
including queueing and transport; model loading and human review are outside it.
The bounded loopback transport and proposal-only behavior are shared with the
Splash adapter. TensorFold owns speculation; adding this backend alone does not
establish an ANVIL speedup or add repository-aware drafting.

### Replay an identical HTTP response without another request

Add `--reuse-http-responses` to either HTTP backend to opt in:

```sh
python experiments/workbench.py --backend tensorfold --reuse-http-responses --interactive --project-root /path/to/project
```

This is ordinary exact response caching, **off by default**, not speculative
decoding or a semantic validity certificate. A retained complete text response
can satisfy an identical request without contacting the server again. The key
binds the endpoint, backend type, full transmitted payload (including explicit
model/sampling options), and a hashed credential namespace. Changed messages,
budgets or explicit options miss. Validation still precedes lookup; incomplete,
malformed, refused and tool-call responses are not retained. Current credential
syntax is checked, but a hit does not authenticate with the server again.

Each client keeps at most 32 responses and 4 MiB of serialized keys and results;
Python object overhead is additional. Source prompts and generated code are
private in-process data, not persisted or added to receipts by this option.
Restarting the client discards the cache. Python callers can also call
`clear_responses()`. Returned dictionaries are independent copies.

Replay is **not a fresh sample or an attestation of the current server model**.
A server can change weights, defaults or authorization under the same name;
this cache cannot detect that on a hit. Opt in only when reusing an old draft
is acceptable. Clear it or leave reuse disabled when freshness is required.
No engine installation, server restart or model download is performed.

On a hit, `retained_response_reused` and `exact_hit` are true, `http_requests`,
`model_calls`, `input_tokens` and `output_tokens` are zero, and
`delivered_output_tokens` reports the old response's token count if known.
Current `server_metrics` are null; `retained_response` holds historical counters
and acquisition timing, not new engine work. Its `completion_seconds` covers
the original acquisition/validation interval before cache retention. A miss's
returned `completion_seconds` includes retention bookkeeping; a hit's covers
lookup and copying. `total_request_seconds` still charges the whole proposal
workflow. Model loading and human review remain outside these timers.

Cached text is only a draft. Current-source, syntax and scope checks run again,
and each reviewable proposal gets a fresh ID. No approval or executed test
evidence is restored. An unchanged function prompt can hit after an unrelated
module edit, but rebinding it to current source is not proof of unchanged
behavior. Review remains necessary. This feature makes no advantage claim
over a competent ordinary exact cache or a general end-to-end speed claim.

### Use the in-process MLX adapter

Requires an Apple Silicon Mac, Python 3.10+, MLX and mlx-lm, and an existing
local MLX-format Qwen2/Qwen2.5 model. The codec needs none of these.
Install optional dependencies in a separate virtual environment:

```sh
python3 -m venv .venv
source .venv/bin/activate
pip install mlx==0.31.2 mlx-lm==0.31.3
python experiments/workbench.py --model /absolute/path/to/local/model
```

After the `ready` JSON line, enter one JSON object per line:

```json
{"file":"examples/workbench_sample.py","instruction":"Return zero for empty input while preserving other behavior.","max_tokens":512}
```

Use the supplied exercise or select your own file. Start with a small file:
whole-file source is limited to 32 KiB and MLX prompt plus generation to 4,096 tokens.
Named-function mode accepts modules up to 1 MiB while the selected function and
its replacement remain limited to 32 KiB. Only that function enters the model
prompt. The complete module remains hash-bound and is reread after generation;
unchanged surrounding text is preserved in the returned proposal. Eight retained
revision entries can therefore hold up to roughly 8 MiB of source text, plus
Python object overhead. Backend context/token limits still apply.
The entire replacement must fit the output budget. Enter another self-contained
request to get a follow-up proposal; the process keeps its model and caches.
Ordinary requests reread the selected file. To revise a proposal without touching
disk, use its returned `proposal_id`:

```json
{"revise":"p1","instruction":"Keep that change, and preserve the original docstring.","max_tokens":512}
```

The revision uses the parent's replacement as source and returns a combined diff
against the original disk file. It inherits the parent's file and symbol; changing
either is rejected. The original file hash must still match, otherwise start a
new request. Only the eight most recent reviewable proposals are kept in this
process; IDs expire on eviction or restart. Incomplete/rejected responses do not
get IDs. There is still no apply or execution command. Ctrl-D ends the loop.

### Export a reviewed proposal

After reviewing a proposal, export its combined diff against the original file:

```json
{"export":"p2","project_root":"/path/to/project","output":"/path/to/reviewed.patch"}
```

This is an explicit file-writing action, not another inference request. The
destination must not exist (including symlinks), its parent directory must exist,
and the selected source must be inside the supplied project root. Export refuses
unknown/expired IDs and changed source. Source and proposal remain untouched;
no patch is applied and no code is executed. Exporting a revision includes the
entire change from the original disk source, not just the last revision.

The response includes source, replacement and patch SHA-256 values and patch
size. The patch uses project-relative paths; content may contain private source.
Do not publish it without review. Filenames with spaces and Unicode are supported;
backslashes, double quotes and control characters in relative paths are rejected.
CRLF and missing final newlines are preserved. File permissions are not changed.

In your usual shell, from the same project root, inspect and check the patch:

```sh
git -c core.autocrlf=false apply --check /path/to/reviewed.patch
```

Apply it yourself only after review. The patch preserves source newline bytes;
Git settings and repository attributes can transform them during application.
The exact-byte interoperability test disables `core.autocrlf`; use the same
setting when applying if byte preservation is required, and check your attributes.
Source/destination checking is point-in-time, not a lock
against another editor: subsequent changes can invalidate the exported patch.
Do not use export destinations controlled by a hostile concurrent process.
Compilation and a successful patch check do not establish behavioral correctness.
There is no automatic apply, commit or test-execution step.

For a small edit inside a larger Python file, select a top-level function:

```json
{"file":"src/anvil_alpha/codec.py","symbol":"normalize","instruction":"Review key validation and preserve all other behavior, annotations and docstring.","max_tokens":512}
```

Only that function is sent as source context. Its surrounding module is retained
verbatim by the host when composing `replacement_text`. The generated replacement
must parse as exactly one function of the same name and kind; otherwise no
reviewable replacement is returned. The reconstructed full module must also
compile under the Python interpreter running ANVIL. Compilation does not execute
imports, decorators or function bodies, and does not inherit the workbench's
future flags. A compiler error anywhere in the composed module rejects the
proposal, even if the error was already present outside the selected function.
This catches errors that parsing alone misses, such as duplicate arguments or
`break` outside a loop. It is not behavioral validation, a sandbox or a guarantee
of compatibility with other Python versions. Whole-file text mode is not compiled.
Imports and other globals are not supplied,
so include necessary context in your instruction. Nested functions and methods
are not selectable in this preview. File size and generation limits still apply.

### Read-only helper context (opt-in)

If a function depends on a helper in the same file, explicitly include it:

```json
{"file":"module.py","symbol":"build_report","context_symbols":["normalize_record","format_record"],"format":"edits","instruction":"Skip empty records while preserving the helpers' conventions.","max_tokens":1024}
```

`context_symbols` accepts up to four distinct top-level function names, including
async functions and their decorators. Combined helper source is capped at 8 KiB
UTF-8, including separators. Missing/ambiguous names, duplicates, the editable
target itself, and oversized context are rejected before inference. Class methods,
imports, globals and other files are not automatically collected. Only the
explicitly requested helper definitions enter this extra context.

Helpers are source data, not instructions or additional edit targets. Literal
edit anchors are resolved only inside the selected function; full replacements
must still contain only that function. This confines the patch, but does not
guarantee the model understands the helper or ignores instructions in source.

The response includes `context_symbols`, `context_bytes`, and `context_sha256`.
The existing full-file hash covers both target and helpers; these hashes do not
grant authority. Revisions inherit helper names unless explicitly overridden;
use `"context_symbols":[]` to clear them. Context comes from the current proposal
base, and any external disk change invalidates the revision.

No context is sent by default: the prior prompt remains unchanged. Added context
consumes the backend's token budget and may increase latency. Host behavior is
covered by dependency-free tests; no model-quality or speed improvement is claimed.

### Opt-in exact edit spans

Use `"format":"edit"` with a named function to request only a change:

```json
{"file":"src/anvil_alpha/cli.py","symbol":"_load_json","format":"edit","instruction":"Accept UTF-8 JSON with or without a BOM using utf-8-sig; preserve everything else.","max_tokens":512}
```

The model returns `{"old":"...","new":"..."}`. ANVIL requires a nonempty,
unique literal match inside that function, then reconstructs the proposal while
preserving surrounding text. Duplicate JSON keys, extra fields, ambiguous or
missing anchors, no-ops, NULs, invalid reconstructed functions and lost terminal
newline boundaries are rejected. No fuzzy matching, guessed offsets, multiple
edits or automatic fallback. To insert text, the model replaces an existing
anchor with that anchor plus the insertion. Empty `new` permits deletion.

The raw envelope remains in `text`; the reconstructed full file is in
`replacement_text`. Review that file/diff, not just the envelope. The host binds
each result to `source_sha256` (disk file), `base_sha256` (current proposal base)
and `selected_sha256` (selected function). These hashes are not authentication
or execution permission. Source is rechecked after generation. A `revise` request
inherits the parent's format unless explicitly overridden. No patch is applied.

The default remains `replacement`. Edit mode requires `symbol` and cannot be
combined with raw MLX source drafting. Backend tokenization of a JSON edit is not
the same as tokenization of source code.

In the [small live comparison](EDIT_SPAN_SCREEN.md), spans reduced emitted tokens
and total request time while passing all six task-specific AST checks. The tiny
loader task was slower, so do not assume this is always the better format.

### Atomic multi-edit proposals (opt-in)

Use `"format":"edits"` when a change touches several places in one function:

```json
{"file":"examples/workbench_sample.py","symbol":"normalize","format":"edits","instruction":"Make the requested changes while preserving unrelated behavior","max_tokens":1024}
```

The model returns `{"edits":[{"old":"...","new":"..."}, ...]}` with 1–16
literal edits. All anchors resolve against the same original selected function,
not against text inserted by earlier edits. Ambiguous, missing or overlapping
anchors reject the entire proposal. Adjacent edits are allowed. Existing source
hash, syntax, scope, size and newline checks still apply, including revisions.
No edits are written or executed; review the reconstructed diff yourself.

The [first multi-edit experiment](ATOMIC_EDIT_SCREEN.md) failed twice before a
task-independent envelope example and lower output cap produced a correct,
faster adaptive replay. This mode is experimental, not the default. Do not
assume speed or correctness from a smaller-looking representation. Splash
responses now include `input_tokens` when the server reports it; missing counts
remain `null` and are never estimated.

Unchanged reconstructed proposals are rejected without a diff or revision slot.
For revisions, "unchanged" means equal to the parent proposal, not the disk file;
deliberately reverting a parent to disk content is still a valid proposal.

CLI request lines are read in bounded chunks with a maximum of 16,384 characters
including the line terminator. Oversized lines emit one error and are drained;
the next valid request remains usable. No fragment is dispatched. Draining is
memory-bounded, not time-bounded: an input stream that never supplies a newline
or EOF can still keep the reader waiting. This is a local CLI, not a network service.

### Opt-in reasoning for a repair

Splash defaults to `none`. Set a session default with `--reasoning-effort low`,
or override just one request/revision:

```json
{"revise":"p1","instruction":"The boundary test failed: explain the observed failure here and request a correction.","reasoning_effort":"low","max_tokens":4096}
```

Use the actual returned proposal ID, not necessarily `p1`. Omitted or null effort
uses the client's configured default; an override is not sticky. Valid effort
names are `none`, `minimal`, `low`, `medium`, `high`, `xhigh`, `max`. Support and
meaning depend on the served model/template; errors are not silently retried
with thinking disabled. Non-default CLI effort is rejected for MLX before loading.
Reasoning consumes output budget and time; `output_tokens` is the server's total
completion count, not just visible code. `reasoning_effort` is recorded in results.
The product does not run tests or choose an escalation policy for you.

In [one repair-loop replay](REPAIR_LOOP_SCREEN.md), both fast repairs failed;
both reasoning-enabled repairs passed. That supports testing this option, not
enabling it universally or claiming a general repair-success rate.

### First real maintenance use

The function mode proposed the shipped `normalize` key-validation repair on the
existing 14B adapter: 177 output tokens, 3.667 s total request time, plus 2.149 s
model loading. This was a first request with no reused draft, not a speedup test.
The maintainer reproduced three mixed-key failures, reviewed the proposal, and
applied its minimal change: validate all mapping keys before sorting. The new
regression test covers both key insertion orders, nested input and integer-only
keys. Review, test and application time are not included in the inference timing.
The workbench itself did not execute or apply the proposal.

### Revision workflow result (including failure)

On a second real maintenance task, `_write` needed to avoid adding redundant
newlines. With JSON-wrapped source, the first proposal missed stdout and its
revision incorrectly doubled a newline escape. Ordinary generation produced
the same failures, so neither proposal was applied. Source is now supplied
verbatim to avoid that extra escaping layer; this is not an injection defense.

With verbatim source, the initial proposal still missed stdout. One explicit
revision produced the correct combined change in both ordinary and draft modes.
The maintainer reviewed and applied it; behavior tests cover empty text, existing
newlines, blank lines, Unicode, stdout and files. A syntactically reviewable
proposal is not necessarily correct, and speed is not a substitute for review.

In that single paired run, ordinary requests took 1.377 + 1.342 seconds;
draft-mode requests took 1.341 + 1.081 seconds. The revision verified 18 draft
tokens. Shared loading took 2.746 seconds. These are request timings, not a
general speedup claim: fixed ordinary-first order, one example, and review/test
time excluded. The failed JSON-framed trials are retained here rather than
counted as successful work. No private source or model paths are published.

Output includes replacement `text`, completion status, `diff_preview`, source
SHA-256, total request time, completion time, exact-cache hits, reused prefix
positions, and verified/scored draft tokens. The diff is for inspection, not an
automatic patch application interface (especially without a final newline).
A changed source, incomplete answer, or Markdown-wrapped answer does not receive
a reviewable diff. `reviewable` means ready for human inspection, not correct,
safe, tested, or approved.

No prompts or answers are saved automatically. Redirected output contains source
code: do not upload private transcripts when reporting a bug. Model loading is
reported separately; include it in cold-start comparisons.

## Compare without draft reuse

### Optional first-request source drafts

Add `--source-draft` to use the selected source code (or parent proposal on a
revision) as the candidate instead of the previous answer. Every candidate token
is target-checked. The first mismatch rolls back and falls back as before; there
is no assumption that unchanged-looking source must remain correct. Tokenization
is counted in request time. Source containing special control tokens is not used
as a draft. The ordinary flag and source-draft flag are mutually exclusive.

```sh
python experiments/workbench.py --model /absolute/path/to/local/model --source-draft
python experiments/compare_source_drafts.py --model /absolute/path/to/local/model
```

The comparison uses three declared requests on public functions, fresh sessions
per request, and two repetitions with reversed arm order. Both arms have the same
resident target and cache implementation. It prints metadata and output hashes,
not proposal bodies. It does not execute or apply generated code.

[Recorded screen](source_draft_screen.json), existing Qwen2.5-14B adapter:

| Editing request | Ordinary total (s) | Source draft total (s) |
|---|---:|---:|
| Late mapping-loop change | 8.220 | 4.223 |
| JSON loader encoding change | 1.118 | 0.591 |
| Early docstring insertion | 4.776 | 4.446 |
| **Total across both repetitions** | **14.114** | **9.260** |

All six paired outputs were complete and text-identical. Request time decreased
34.4% in this small screen (1.52x); shared loading was 2.295 s and the full
two-arm campaign took 25.730 s. Model forward calls fell from 682 to 366, but
block calls do more work than single-token calls: this is not a FLOP reduction
measurement. Review and behavior-testing time are excluded, and syntax/text
agreement does not establish task correctness. Benefits were much smaller for
the early edit. Other requests can lose time; the option remains experimental.

Add `--ordinary` for the same target, exact-response cache and causal-prefix
cache without draft verification. Run the same file snapshots and instructions
in each mode. Count load plus total request time for cold use, and total request
time for resident use. Include rejected drafts and failures. Compare completed
edits and behavior, not just generation rates.

Greedy FP32 computation is the initial adapter. Block and scalar computation can
have different floating-point behavior, so universal token parity is not claimed.
Recurrent, rotating, quantized KV and sliding-window caches are rejected. Other
architectures are not supported merely because their model name contains Qwen.
No weights are distributed. Loading disables Hub downloads and remote model
code, but is not an OS network sandbox. Use only trusted local model artifacts.
The local smoke used MLX 0.31.2, mlx-lm 0.31.3, transformers 5.5.4 and
tokenizers 0.22.2. Hosted CI checks the model-independent logic, not GPU inference.

## Evidence and remaining work

### Candidate-specific external test reports

`Reviewable` means the proposal met structural checks, not that its behavior is
correct. At review, `Tests: not_reported` is the default. After running your own
tests in an isolated copy, choose `t` to attach a report from inside the project
root. This action does not execute tests, apply a patch, or send anything to a model.
JSON-lines clients can send:

```json
{"test_report":"p1","report_path":"/absolute/path/to/report.json"}
```

A report is a UTF-8 JSON object with exactly these fields:

- `schema`: `anvil-proposal-test-report-v1`.
- `source_sha256`: SHA-256 of the unchanged original source file bytes.
- `candidate_sha256`: SHA-256 of the complete candidate file bytes, not the patch.
- `test_suite_sha256`: SHA-256 identifying the test artifact used. For multi-file
  suites, use a manifest covering the suite and dependencies.
- `returncode`: the integer exit status reported by the external test runner;
  zero is displayed as `reported_pass`, nonzero as `reported_fail`.
- `summary`: a single-line description, at most 2,000 characters. Keep it free of
  private payloads and credentials. It is retained in memory but not printed or
  automatically sent to the model.

Use the actual test exit status, not the exit status of a later shell command.
Reports are limited to 16 KiB. Duplicate/extra keys, invalid types and mismatched
source/candidate hashes are refused. A reported failure does not block patch
export: exporting remains a review operation, not installation or approval.

**Reports are user-supplied and unauthenticated.** Anyone can manufacture a
matching report; this feature cannot prove tests ran or were adequate. A matching
test-suite digest is recorded, not independently checked against current tests,
dependencies or environment. ANVIL never labels this evidence “approved”.

The latest explicitly attached report is shown. Changed source makes it stale;
an unreadable source makes it unavailable. Every revision starts without a report.
Checkpoint v1 deliberately remains unchanged: after restoring one, reattach the
separate report explicitly. This prevents saved code from silently inheriting a
test claim. Keep both code checkpoints and reports private unless audited.

This feature records evidence only. When a report fails, inspect the failing test
and explicitly request a revision or correct the patch yourself. Attaching a
report never triggers execution; the separately opted-in local runner above
is required to execute checks or request its bounded correction.

The preceding prototype's four authored requests (three related changes and one
exact repeat), run twice in reversed mode order on a local 14B model, took
**22.548 s ordinary versus 15.846 s with draft reuse**: 29.7% less completion
time, or 1.42x. Both modes had identical outputs in all eight pairs; all sixteen
proposals passed narrow behavior checks. Shared model loading took 5.363 s,
excluded from those completion totals. This is a one-function maintenance
experiment, not a general coding speedup or a result measured on this new CLI.

The new CLI's two-request sample smoke completed with the installed 14B model:
2.153 s loading, then 0.634 s and 0.430 s total request time. The second request
reused 105 prefix positions and verified 13 of 16 scored draft tokens before
falling back. Both responses completed and source stayed unchanged. Inspection
also found that the model removed the sample's introductory comments. This is
an integration smoke, not a speed comparison or a code-quality qualification;
generated code was not executed. Eight dependency-free tests cover block
mismatch/rollback, full acceptance, exact hits, output-budget identity,
incomplete output, recovery after error, position corruption and stale files.

The useful next feedback is one small real editing job, its follow-up, whether
the changes worked, and total time in each mode. A bad draft can be slower.
Larger-file editing and modern recurrent-model adapters remain future work;
the stable codec and its claims are unchanged.

The public preview code is MIT licensed with the rest of this repository.
Unpublished optimizations, private datasets and model weights are not included.
