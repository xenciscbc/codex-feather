# Resource safety for test analysis

Use this reference when designing tests or checking their speed. It supplies the resource criteria shared by `test-design` and `test-speedup`; it does not change the project's review or acceptance workflow.

## Tests

A test has unresolved resource risk when any part has no established bound on total work or retained data, or its bound exceeds the run's budget. Include input generation and rejection, shrinking, the code under test, its oracle, callbacks, retained output, descendant processes and work sent to an external service. An unknown bound counts as missing; a small input or a timeout alone does not establish a memory or total-work bound.

For each risk, name the location, evidence, likely time/memory impact, missing bound and a bounded alternative. Preserve the property under test: use smaller inputs only when size is not the property, control scheduling or clocks when that preserves the behaviour, and keep scale tests when scale is the requirement.

## Run configuration

Judge effective values, including the installed framework's defaults, for concurrency, isolation, memory and time. Check worker counts derived from machine cores, pools known to retain memory, per-worker heaps, repeated runs, coverage or race instrumentation with uncapped concurrency, disabled timeouts and watch mode. Unknown defaults remain unknown until supported by version-specific evidence.

Derive a numeric cap from explicit user/project resource guidance or measured peaks; account for all concurrent workers and their descendants. A worker count alone does not bound per-worker memory. Tests' retained output and work delegated to external services need their own bounds.

## Measurement

Authorization to measure must cover the command and scope. Keep already authorized work moving; do not ask again for the same permission. Exclude flagged tests by default. Include one only after a redesign establishes adequate bounds or an available, verified containment tool enforces the required memory, time and output limits. A timeout alone is insufficient. Codex Feather does not bundle cc-feather's resource Runner; do not refer to an unavailable executable or claim the host sandbox supplies those limits.

If adequate limits cannot be enforced, report that limitation and continue the static analysis or other bounded checks. State overrides and excluded tests with the result. Compare timings only when command, selection, concurrency, instrumentation, containment and exclusions match. Treat an interrupted, externally stopped, failed or evidence-missing run as incomplete; record it with `succeeded: false`, never as a speed improvement. A profiling run uses existing tools and the same resource and authorization boundaries.
