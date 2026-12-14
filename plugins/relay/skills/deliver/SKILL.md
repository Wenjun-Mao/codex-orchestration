---
name: deliver
description: Carry out a manager's work brief with Relay forwarding the final response.
---
# Deliver with Relay

Carry out the manager's brief, follow repository instructions, and run
relevant checks. Coordinate writes with your manager so you do not edit
at the same time. Relay forwards your final response; permission to
change source comes from the brief and applicable instructions.

## Register Before Starting

Your native identity is the host-provided `CODEX_THREAD_ID`. Use it and
the manager's real task ID from the brief to register your reporting
route before starting work:

```sh
node <plugin-root>/bin/relay.mjs register --repo <repo> --worker "$CODEX_THREAD_ID" --manager <manager-id>
```

Confirm success. Identical registration by your manager is harmless.
Do not wait for the manager to discover your ID in the task list.

If the manager ID is missing or registration fails, report the problem
directly to the manager when known; otherwise ask the user. Do not
invent an ID or assume hook delivery is established.

## Do the Work and Ask When Needed

Ask mid-work questions by direct native message to your manager, and
resume when answered. Do not invent a wait-for-reply protocol. If you
end a turn while paused, its final may also be forwarded, so describe
the situation truthfully.

Follow the brief's checks and acceptance requirements. Relay adds no
extra checks, Git baseline, contract or acceptance record. Use ignored
project-local scratch only when it is useful.

### Using Native Subagents

Native subagents are attended, read-only support. Collect their results
before ending your turn; Relay does not forward their completions.

Before spawning, read and follow
[Direct's subagent rules](../direct/SKILL.md#native-subagents-need-explicit-settings).
Choose the model explicitly. Use the settings specified in the brief and
[Direct's model guide](../direct/SKILL.md#choose-the-model-for-the-work)
for choices left to you.

If explicit model selection is unavailable or restricted, pause that
work and ask the user directly for guidance. Tell the manager what
remains unfinished and continue independent work within the brief.

## Report the Result and Leave Cleanup to the Manager

Finish with a concise account of what you accomplished, where the
changes and evidence are, which checks passed, and any failures, skips
or limitations. Full logs and a work transcript are unnecessary.

The registered Stop hook forwards this final unchanged, prefixed with
`From: <current task title>`. There is no fixed template, duplicate
completion message, `finish` command, report file or manual hook call.

The manager reviews the work, archives the task and removes the route.
Leave your route, checkout or worktree, and branch intact for final
reporting. Do not self-archive or remove them yourself. The manager
cleans up after receiving the final and confirming you are idle.
