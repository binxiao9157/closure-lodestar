# Lodestar and Recursive Closure Mapping

## Concept Map

| Lodestar | Recursive Closure | Notes |
| --- | --- | --- |
| Goal in `task_plan.md` | Root problem `P000` | Lodestar goal is broader; recursive root should be one bounded work package. |
| `docs/plans/task_N.md` | Ledger root problem package | A task can initialize a ledger. |
| Step in `task_N.md` | `next_action` sequence | Recursive actions are more granular and legally scheduled by CLI. |
| Step verification | Result + check | Recursive result records execution; check judges success. |
| Blocker | Problem `blocked` or follow-up | Local gaps can be follow-ups; project drift becomes Lodestar blocker. |
| Task complete | `next_action=none` | Still requires Lodestar progress update and review path. |
| Lodestar Review | Final project quality gate | Never replaced by recursive checks. |

## State Mapping

Use this mapping only for summaries. Do not mechanically overwrite either system from the other.

| Recursive state | Lodestar summary |
| --- | --- |
| Problem `todo` | Task ledger initialized, not started. |
| Problem `doing` | Task in progress. |
| Ticket `splitting` | Task decomposing into child problems. |
| Ticket `executing` | Task executing current solution path. |
| Problem `checking` | Task verifying evidence. |
| Problem `followup` | Verification found a gap; follow-up active. |
| Problem `blocked` | Record Lodestar blocker if it affects project progress. |
| Problem `done` and `next_action=none` | Candidate to mark Lodestar Step/Task complete. |

## File Boundary

- Recursive state lives under `.complex-problems/`.
- Lodestar state lives in `task_plan.md`, `findings.md`, `progress.md`, and `docs/plans/`.
- `sync_recursive_to_lodestar.py` appends compact checkpoints; it does not rewrite the plan.
