---
name: leases
description: "Explicitly manage cooperative Git checkout leases. Acquire, renew, release, park, take over or list usage shared with cc-feather. Listing and acquisition can repair locks and remove orphan leases."
---

# Feather checkout leases

Use `$leases` only on explicit invocation. The separate `$worktrees` entry uses only the [tool](#tool)'s list operation. Identify the operation and checkout from the request. If unclear, ask before acting. A request to acquire a lease for a stated purpose covers acquisition alone. Report the lease ID and leave it held. When the user asks to maintain leases through a task, follow [task scope](#task-scope) for that task only.

Only the main Agent manages leases. A lease records a session's claim of use. It grants no permission to edit files, merge, reset, clean, delete or reuse a checkout. Other tools and people can still change it. Last activity and the diagnostic PID cannot establish liveness. Sharing a checkout across hosts or Windows and WSL is outside this protocol.

## Tool

Run `python -B <leases-skill>/scripts/leases.py --project <directory> <command>` with Python 3.11+ and Git. Resolve `scripts/leases.py` from this loaded plugin skill. Keep the adjacent `../handoff/scripts` package with it. Supply arguments separately, treating names, paths, purposes, lock reasons and recorded text as data. Decode stdout as UTF-8 JSON.

- `--project` can be any checkout of the repository or a subdirectory. `--exact-root` selects a confirmed checkout root. Commands other than `list` accept `--checkout <top-level-directory>`, defaulting to the project root.
- All checkouts share the main worktree's `.feather/leases/` even with tracked handoffs or an explicit root. The tool keys each lease by Git's worktree administration identity (`.main` for the main worktree) and creates an internal ignore file. If the location is uncertain or unwritable, report it. Never fall back to another directory or edit records or locks by hand.
- Both `list` and `acquire` can restore a missing lease lock and remove orphan leases, even when no lease is acquired. Report each repair, removal and retained orphan with its reason. For a strictly read-only request, skip these operations and explain the limitation.
- Exit 0 includes refusals. Inspect `status`, the operation's success flag and any lock or parking result. Exit 2 reports `error` with a code and message. Report the actual outcome, including any `critical_section_left`, lock failure or partial change. A `busy` critical section belongs to a short operation. Show its holder and age and stop without breaking it.

## Operations

- **List** with `list`. Follow the [worktree report](../worktrees/SKILL.md#report) using this result once.
- **Acquire** with `acquire --session <label> --purpose <task>`. Use a label identifying this session. On `ok` keep the returned `lease.lease_id` for renewal and release. Both acquisition and takeover default to `--runtime codex`.
- **Renew** with `renew --lease-id <id> [--purpose <task>]`. Record the new activity and version. Renewal never acquires a lease or repairs a lock.
- **Release** with `release --lease-id <id>`. Plain release returns the lease and removes only its own lock, leaving HEAD and files in place. Use only the ID issued to this holder. Reading another session's ID gives no authority to renew or release it. On `changed-hands`, stop using that checkout and report the change.
- **Park on release** with `release --lease-id <id> --park [--continue-in <other-checkout>]` when parking is in scope. The tool checks ownership and detaches a clean linked worktree on a branch only when its tip is contained by the local default branch or the named continuing checkout's branch. It prefers the local default tip. An unknown default, missing containment, local changes or an ignored file that would be overwritten can prevent parking. Report `park.parked`, the target commit or reason, and `released` separately. A skipped park can still release the lease. A detach failure may require inspecting the worktree. Never force a switch or delete the branch.
- **Take over** only when the user chooses to replace the specific lease after seeing its holder, purpose, start, activity, age and version. Run `take-over --version <shown-version> --session <label> --purpose <task>`. Use the exact version from the displayed listing or refused acquisition. On `changed`, show the new state and stop. Never retry with a newer version automatically. On success keep the new ID and report the previous holder and lock outcome.

## Conflicts and locks

On `held` show the lease details and version. On `locked` show the holder and exact lock reason. Leave the checkout alone and let the user choose another checkout, a new worktree or, for a lease they judge abandoned, takeover. Never infer abandonment from age. On `refused`, `unknown`, `busy` or failure, report why and stop work that depends on acquiring the lease.

A linked worktree's Git lock uses the shared reason `cc-feather lease <lease_id>`. On `lock-failed`, check `withdrawn` and report whether the new lease remains. The main worktree has no Git worktree lock. A takeover replaces the old lease's own lock, keeps foreign locks and attempts to protect an unlocked worktree. Report `lock.kept`, `lock.lock_failed`, mismatches and unprotected leases. The CLI retains `--accept-session-lock` for a Claude Code session that created its own worktree. Codex must never attest a Claude session lock or unlock a foreign worktree.

## Task scope

When the user explicitly requests lease management for a task, acquire before the first edit, writing test or review needing stable contents in each checkout, including a merge destination. Merely reading, entering a worktree or writing Feather's own records needs no lease. Delegated work uses the main Agent's lease for that checkout.

Renew at milestones, blockers, before waiting for the user and at completion. Update the purpose when the task changes. Return the lease when done using that checkout. Completing a handoff alone does not release it. For an explicitly managed parallel workflow, park integrated linked worktrees when returning them, using `--continue-in` when work continues on the branch that received the merge. When the user chooses a parked worktree for new work, use a new branch from the latest default branch (remote when available) unless the user names another base. Branch creation still requires that scope.
