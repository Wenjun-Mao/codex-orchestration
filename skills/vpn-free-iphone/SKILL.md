---
name: vpn-free-iphone
description: Plan how one owner can use an existing private web app on an iPhone without a daily VPN. Covers first access and updates to an existing setup.
---

# VPN-free iPhone access

Produce a plan and stop. Read the project and existing evidence without changing
code, data, accounts, enrollment, services or network access. The checks in the
guides describe future work. Do not run a rollout or invoke another workflow.

Start with the [short brief](references/Passkey-Access-for-Existing-Apps.md).
For first-time public access or changes to authentication, permissions or
network exposure, read the relevant sections of the
[full guide](references/VPN-Free-iPhone-Access.md) before recommending a plan.
For compatible updates, consult it only as needed.

## Start with this app

Resolve what you can from the project, existing decisions and observable
evidence. Involve the owner only for material decisions, required approvals
and actions that genuinely require their presence. Do not turn internal
verification into additional owner steps.

Find the owner's everyday tasks and prior decisions in the conversation and
project. Inspect the current UI, authorization, data flow and deployment.
For an existing installation, first identify what changed and which checks
already passed. Distinguish verified facts from assumptions.

Check what the owner can still read or save if the host sleeps, restarts or
loses connectivity, and what recovers automatically. Raise availability
concerns or propose extra infrastructure only if the current setup falls
short of the owner's needs.

Recommend one approach. Reuse the current interface and existing passkey or
other maintained sign-in support where they fit. Decide how the phone gets
data separately from which actions it may take. Leave out writes the tasks
do not need. Never carry over another project's credentials, network rules,
permissions, private data or approvals.

## Return one decision

Lead with what the owner can do, what stays private and why this is the
simplest fit. Explain the consequences of an unlocked phone session and of
a compromised service. Bundle any unresolved decisions into one reply with
recommended defaults. Preserve decisions already made.

Finish with a short handoff the owner can use if they invoke Relay Direct.
Include the proposed scope, remaining approvals, verification, conditions for
activation and rollback. Assign observable checks to the agent. Reserve native
prompts and cellular confirmation for the owner, ideally in one short visit.
Keep compatible enrollment and require a fresh sign-in after service recreation.
