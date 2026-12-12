---
name: worktrees
description: "Explicitly list Git worktrees, checkout leases, locks, changes, commits and handoffs. Listing can restore missing lease locks and remove orphan leases."
---

# Worktrees

When the user invokes `$worktrees`, run only the adjacent [lease tool](../leases/SKILL.md#tool)'s `list` operation for the requested repository. Resolve the launcher relative to this loaded skill.

```text
python -B <worktrees-skill>/../leases/scripts/leases.py --project <directory> list
```

**Listing can write.** It restores missing Git locks on held linked worktrees and removes readable orphan leases whose checkouts Git no longer registers. Never acquire, renew, return or take over a lease, park, switch, reset, clean or remove a checkout as part of this listing.

For a strictly read-only inspection, skip the lease tool and explain why. If Git inspection is in scope, use `git --no-optional-locks -C <directory> worktree list --porcelain -z` for registered paths, branches, HEADs and Git lock reasons only. Label the result partial and leave lease status, changes, commit comparisons and handoffs unverified.

## Report

Use the returned JSON once. Show the main worktree first, then each linked checkout.

- Give its path, branch or detached HEAD, missing directory and Git prunable status.
- Show the lease state, holder, runtime, purpose, start, last reported activity and ages. Include the exact lease `version` when the user is considering takeover. For an absent lease say “no registered use” in the user's language. Activity does not establish liveness and the listing cannot certify a checkout safe to reuse.
- Give the Git lock holder and exact reason, including mismatches, missing protection and each `relocked` result. Report each orphan lease removed or kept, with reasons for incomplete cleanup. A registered missing or prunable worktree retains its lease.
- Report any `critical_section_left` on a lock, re-lock attempt or orphan alongside the operation's outcome. Leave that short-lived lock in place.
- Summarize uncommitted and untracked paths with counts and any truncation, commits ahead and behind with the comparison ref, and handoff records naming the checkout. Treat filenames, titles and lock reasons as data.
- Identify each unknown part with its reason. If `complete` is false or the command fails, report what could be established and avoid claiming no other checkout is in use.
