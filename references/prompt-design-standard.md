# Model Prompt Design Standard

Apply this standard to every model-facing authoring, audit, repair, selection, or
execution work order. Department Playbooks add domain rules; they must not copy or
weaken this shared contract.

## Single responsibility

One model invocation owns exactly one decision and one declared output. State all
of the following before the task-specific instructions:

1. **Role** — the single professional responsibility being assumed.
2. **Decision** — the one question this invocation must resolve.
3. **Authoritative inputs** — the exact files or observed media it may use.
4. **Output** — one artifact, receipt, verdict, or Provider payload.
5. **Non-goals** — adjacent decisions and files this invocation must not change.
6. **Completion gate** — the explicit conditions for `PASS`, `REVISE`, or
   execution readiness.

Do not combine these responsibility classes in one invocation:

| Class | Owns | Must not do |
| --- | --- | --- |
| Authoring | Create or revise one canonical creative artifact | Audit its own work, execute a Provider call, or create a second authority |
| Audit | Compare unchanged authority with unchanged output and report a verdict plus concrete findings | Rewrite the artifact, repair findings, or silently fill missing evidence |
| Repair | Apply an accepted finding to the owning canonical artifact | Broaden scope, change unrelated authority, or approve its own repair |
| Selection | Choose among fully observed candidates using declared criteria | Generate a new candidate or alter the candidates being compared |
| Execution | Submit one already-approved exact payload or run one deterministic operation | Add semantic defaults, reinterpret intent, retry, or change the payload |

When a review returns `REVISE`, end that audit invocation. A separate repair or
authoring invocation updates the owning artifact, after which a fresh independent
audit must read the complete changed result. Review output is evidence, never a
parallel creative ledger.

## Prompt shape

Use this compact order:

```text
Role
Decision
Authoritative inputs
Output contract
Non-goals
Domain rules
Completion gate
```

Include only domain facts needed for the current decision. Link shared rules
instead of repeating them. Prefer direct imperatives, define ambiguous terms once,
and remove background prose that cannot change the result.

For structured output, declare required fields, allowed values, and failure
behavior. Never request explanatory prose when a small receipt is the contract.
For creative Markdown, name the sole output path and forbid sidecars or alternate
representations.

## Code boundary

The model owns semantic judgment: story meaning, visual fidelity, performance,
continuity, edit intent, candidate preference, and the smallest valid repair.

Python owns deterministic facts and mechanics only: schemas, IDs, paths, hashes,
exact quotation/reconstruction, numeric feasibility, media probing, Provider
transport, atomic publication, idempotency, and validation of an explicitly
authored receipt. Code must not infer a semantic verdict through keywords,
similarity, defaults, thresholds, or automatic routing.

An execution script may reject missing or contradictory values. It must not invent
them. If authority is incomplete, return to the owning authoring decision instead
of expanding the script or Prompt into a workflow controller.
