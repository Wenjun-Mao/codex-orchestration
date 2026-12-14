# 0008 — Reporting-only Relay

Status: accepted; supersedes lifecycle enforcement in decisions 0001–0007.
The 0.5.0 amendment defines the skill layout. The 0.5.3 amendment updates
model selection for delegated work and plan reviews.

## Problem
The worker-to-manager reporting relationship was embedded in a source lifecycle
controller. Managers already reviewed work, while contracts, baselines, immutable
records and recovery commands imposed additional setup and failure boundaries.
The existing hook already forwarded text independently of result verification,
but still had to load the controller to discover its recipient.

## Decision
Replace the controller with one atomic worker-to-manager routing registry in the
Git common directory. Keep the existing bounded native queue transport unchanged.
Register real task IDs, preserve registration identity on replay, and require the
expected manager to unregister. Stop finals are messages, not success evidence.
Models, scope, tests, Git ownership, acceptance and archival remain manager work,
not registry fields or runtime gates. No report bodies or delivery journals persist.

## Alternatives and consequences
A lite mode or retained optional verifier would preserve two contracts and their
maintenance burden. Automatic legacy conversion could strand active old workers.
Instead, reject old control state and transition explicitly at a quiet checkpoint.
Reporting does not prevent concurrent edits or guarantee delivery after a transport
error. Skills require serial coordination and truthful review; ambiguous sends are
not retried. The client ID provides stable replay identity, not a local exactly-once
protocol or a guarantee of native deduplication. In-flight sends may complete after route removal.

## Guardrails
Serial dispatch explicitly selects the retained checkout where authorized, rather
than inheriting a worktree default. Isolation needs a stated reason or user request.
Workers never delete their own task directory or branch; managers clean up after
final receipt and idle confirmation. A Codex Usage worker deleted its worktree
before its final, preventing all Stop hooks from launching. This is a workflow
ordering correction, not a new reporting gate.

Workers register at startup using their native ID and the manager ID in the brief.
Manager registration remains an idempotent fallback. In ADE, a worker ran to
completion while the manager's task-list lookups did not expose it; no route was
registered. Registration belongs on the side that already knows both IDs, not
behind provisional-ID discovery. No discovery poller, handshake, or runtime change
is needed. Missing/conflicting IDs are reported rather than guessed; already-ended
unregistered finals are read natively, never replayed through a synthetic Stop.

Test routing replay/conflicts, locks/atomicity, malformed and legacy state, shared
worktrees, unchanged source, exact forwarding and native response validation.
Package only routing dependencies. Keep historical decisions outside the runtime.

## Reporting edge cases — 0.4.1

Fault-injection review confirmed that continued Stop events were dropped, failed
lock initialization could strand mutations, optional title lookup could exhaust the
send deadline, and cleanup uncertainty could overwrite an exact queue acknowledgement.
Correct these within existing modules: include exact report text in deterministic
message identity and accept continued finals; remove known-owned incomplete files on
handled initialization errors; give metadata only a bounded fraction of send time;
return cleanup uncertainty separately from send status. Replay identity stays stable
without persisting bodies, and ambiguous sends are never retried. Crash-left malformed
locks need quiescent, exact-file manual recovery, not automatic expiry or registry reset.
Structured UI warnings remain deferred until native rendering is verified; retain
nonblocking stderr diagnostics. No new lifecycle machinery or planning changes.
The 0.4.1 native transport probe returned different queue IDs for two acknowledged
submissions with the same client ID. Do not assume the host suppresses duplicates;
no local deduplication store or automatic retry is introduced to compensate.

## App bundle discovery — 0.4.2

App 26.924.22138 moved its CLI into `Resources/codex-cli/CodexCLI.app/Contents/MacOS/codex`.
The hardcoded legacy path failed before transport startup; a diagnostic using the
new path reached the recipient. Select an executable regular file from these two
known bundle layouts, current first, before spawning. Do not search arbitrary PATH
binaries or retry after starting transport. Existing host/home and queue-response
checks remain authoritative. Test both layouts, precedence, unusable/missing files,
and no second spawn on failure; no registry or delivery storage changes.

## Context-efficient review
Briefs supply relevant entrypoints; workers prepare concise, review-ready finals
with change/evidence pointers and verification limits. Managers use targeted reads
and independent, risk-based review rather than reconstructing the whole work session.
Routine completion uses Relay instead of polling. This addresses repeated discovery
and oversized tool output, not review quality: no mandatory report schema, extra
files, automated acceptance, or claimed token-saving percentage is introduced.

Directors and coordinators reuse workers for review fixes and follow-up work on
the same assignment, archiving after review and completion. Separate assignments
use new tasks where native creation is authorized. This preserves useful context
without treating each final response as a reason to replace the worker; no runtime
lifecycle tracking is added.

An active native Goal is the exception to ending the manager's turn for idle
availability: continue useful independent work, or use bounded native task waiting
when dependent on a worker. Serial-write restrictions and user communication remain.
Ending a turn does not itself pause the Goal; native lifecycle and budget rules
still govern. Relay forwarding is unchanged, with no Goal state in its registry.
See [native Goal continuation](https://developers.openai.com/cookbook/examples/codex/using_goals_in_codex#how-goals-are-designed-in-codex).

## Collaborative planning — 2026-09-23

The plan skill previously requested clarification without describing an interactive
design conversation or selecting native question tools. Adapt the core ideas of
[Superpowers brainstorming](https://github.com/obra/superpowers/blob/main/skills/brainstorming/SKILL.md):
establish shared intent, ask focused questions, compare real alternatives, review the
design, and scale planning depth to the task. Prefer available native question UI
within host restrictions, falling back to chat; a skill does not activate Plan mode.
Keep this in one skill, not a new runtime or separate brainstorming workflow. Reject
mandatory per-stage approvals and automatic heavier-process escalation; preserve
the implementation approval boundary and check plan coherence before handoff.
Validation should distinguish instruction/package checks from observed UI behavior.

The skill is named `brainstorm-and-plan` to expose both activities. Its six explicit
sections are reusable checks, not mandatory rounds: enter at the requested activity,
reuse established context, and revisit only missing or changed information. Depth
follows uncertainty and consequences, not code size. Handoff resolves user intent,
scope, acceptance criteria, and dependencies while preserving engineering discretion;
feasibility investigation precedes dependent implementation. Maintain one plan per
scope and link required durable decisions rather than duplicating rationale. These
refinements address source-review risks, not demonstrated live-conversation failures.
It replaces `plan`
without a duplicate alias; historical changelog entries retain their original names.

## End-to-end authorization — 2026-10-07

Avoiding repeated design approvals did not specify how operational authority reaches
the implementer. Surface foreseeable operational actions and affected environments,
including verification and rollback where relevant, before implementation approval.
Distinguish granted permissions from missing ones and name unavoidable later gates.
Carry actual approval into the handoff: milestones do not reset it, while uncovered
actions, material scope/risk changes and native requirements still need authority.
This is planning guidance, not blanket permission or runtime enforcement. The reported
late activation question does not establish whether activation was already authorized;
instruction validation is not proof that every director will follow the guidance.

## Independent plan-limit review — 2026-10-25

Planner self-review can miss unnecessary constraints introduced by the plan itself.
Before an implementation plan is ready for approval or handoff, Brainstorm and Plan
now requires one attended read-only subagent to identify such limits, explain their
effect, and suggest justified corrections using the goal, plan, actual authority,
and project/platform constraints. Preserve real limits and safeguards; an empty
finding set is valid. The planner assesses findings and integrates useful changes
without adding a routine human sign-off or a new review framework.

The user selected GPT-6.1 Sol / Medium explicitly for this role. Set both selectors
in a fresh-context spawn mode, announce them, and never inherit the planner's
settings. If selection is unavailable or restricted, seek user guidance rather
than silently substituting. This changes the planning skill only; the separate
approval-continuity proposal and later grilling/strategic-review design remain
pending. Runtime forwarding and task lifecycle behavior are unaffected.

## Outcome sufficiency before execution limits — 2026-10-25

UK Dev's learning-loop plan allowed an assisted application while promising less
director reconstruction. Its deliverables could pass without demonstrating the
intended improvement; later reviews also made genuine bounded successes sound
incomplete by comparing them with unrequested ambitions. A generic goal/criteria
agreement check had not caught either mismatch.

Brainstorm and Plan now ties completion evidence and relevant assistance to the
intended result. Before the limits review, a separate fresh read-only reviewer
constructs a realistic case where all planned checks pass but the outcome fails,
or explains which evidence excludes it. Correct justified gaps, including actual
use or post-repair qualification only when the claim needs them, without silently
lowering the outcome or enlarging agreed scope. Negative investigations and planned
human judgment remain legitimate bounded outcomes.

Both reviews use the existing explicit GPT-6.1 Sol / Medium dispatch rule and remain
attended. The limits reviewer receives the corrected plan; changes affecting acceptance
return to the outcome reviewer for a focused recheck. The approved outcome and criteria
remain in the implementation handoff. No mandatory report, extra human sign-off,
runtime enforcement or changes to Direct/Deliver are introduced. Scenario checks can
test these judgments, but do not guarantee future instruction compliance.

## Model guidance update — 2026-09-29

Replace GPT-6 Sol with GPT-6.1 Sol in the active manager guide, preserving Medium
for challenging work, High for difficult work, optional Xhigh, and Luna/Max for
bounded work. This applies to coordinators, executors and native subagents;
existing tasks and global defaults stay unchanged. The local native catalog
confirms these reasoning options. [Official model guidance](https://learn.chatgpt.com/docs/models#gpt-61-sol)
describes availability; [Codex credit pricing](https://learn.chatgpt.com/docs/pricing#token-rates)
keeps standard input/output rates at 50/250 credits per million tokens and halves
cached input from 5 to 2.5 credits. Cost per task still depends on token use.
The earlier comparison below is historical.

## Manager-side model guidance — 2026-09-22

Use a small, difficulty-based preference in the direct skill, shared by directors
and coordinators, applying equally to coordinator, executor and native subagent
selection. Luna/Max is the user-selected default for all Luna calls unless explicitly
overridden. Sol/Medium is the starting point for
challenging work, with High/Xhigh optional for more demanding judgment. Choose
directly, not through a mandatory escalation ladder; broader judgment can justify
Sol rather than Luna/Max. Do not duplicate model
choices in worker briefs, registry fields or runtime validation. User choices and
native dispatch permissions still govern; no automatic fallback or escalation engine.
Whichever role launches a native subagent announces its purpose and requested model/effort
before spawning, matching the dispatch request and disclosing inherited or
unverified settings. Both direct and deliver carry this visibility rule; it adds
no registry fields, worker-brief requirements or runtime checks.

Clarification (2026-10-08): an inspected ADE spawn interface exposed both selectors
but restricted model overrides separately from reasoning effort; its return supplied
IDs, not resolved settings. Distinguish missing selectors, unauthorized choices and
unverified effective settings. Set each supported, authorized field independently;
lack of returned configuration is not proof that selection was unavailable. This is
a skill wording correction, not a native-permission override or enforcement layer.

Correction (2026-10-13): Direct requires explicit subagent model selection and a
spawn mode that supports it. Disclosure of inheritance is no longer sufficient:
an Astra director can otherwise duplicate its cost through routine subagents.
If selection is unavailable or restricted, ask the user for delegation guidance
through the available native question UI and wait before starting that work.
Do not automatically substitute inherited subagents or work on the director;
guidance does not bypass native restrictions. Reasoning effort remains explicit
where supported and authorized; effective settings require host confirmation.
This changes Direct's instructions only, without runtime enforcement.

The [Codex model guide](https://developers.openai.com/codex/models) recommends
starting at Luna/High and Sol/Medium. Our Luna/Max preference instead follows the
user's quality/cost tradeoff after reviewing the [launch evaluations](https://openai.com/index/introducing-gpt-6-sol-and-luna/);
it is not a claim that Max is always faster or cheaper per task. Standard short-context
[API prices](https://developers.openai.com/api/docs/pricing), per million input/output
tokens, are $0.10/$0.50 for GPT-6 Luna and $2/$10 for GPT-6 Sol, versus
$0.20/$1.20 for GPT-5.6 Luna and $2/$12 for GPT-5.6 Terra. These are dated API
rates, not Codex subscription usage estimates or proof of universal Luna/Terra
capability parity. Review real task outcomes before broader capability claims;
retired Flow guidance remains historical rather than becoming a second maintained policy.


## Core skills and project wrappers — 0.5.0, 2026-10-27

Adopt separate Brainstorm and Plan skills, a thin Brainstorm and Plan entrypoint,
and a core Review skill. Direct owns invoking the applicable project review wrapper,
or core Review when no wrapper exists. Deliver keeps its worker reporting role.
Project wrappers add domain evidence, constraints and commands without repeating
core planning, delegation or review policy. A wrapper applying core is one pass.
This supersedes the earlier single-skill planning choice and the separate proposed
strategic-review skill name. Optional grilling remains deferred.

Brainstorm supports exploration without a compulsory plan, and Plan accepts a
settled design without repeating discovery. Plan carries sufficient outcome evidence,
relevant assistance, foreseeable permissions, an estimate and any real user limit.
Existing authorization continues through implementation, review fixes, verification,
activation, recovery and cleanup; native requirements and explicit holds still apply.
An estimate is a forecast, not a default deadline. Core skills create no scheduler,
lifecycle reminder or Goal merely by being invoked.

Keep the outcome-and-completion controls across the full workflow: define the actual
result, independently challenge whether all checks could pass while it remains false,
include the evidence required after repairs, preserve the original agreement plus
explicit user amendments, and judge that agreement first. Useful partials, publication
and cleanup cannot turn an unmet result into completion. Recognize legitimate bounded
success, agreed investigations with negative findings and planned human involvement.
Do not manufacture an autonomy requirement or silently downgrade a delivery promise.

The two sequential Plan reviewers use fresh context and explicit settings: GPT-6.1
Sol / Xhigh for outcome sufficiency and completeness, then GPT-6.1 Sol / Medium for
avoidable restrictions. Changes to the outcome, evidence, assistance or assumptions
used by the first review return to it for a focused recheck. Required proof is not
an avoidable restriction merely because it takes work. Neither review adds a routine
human approval stage. These settings supersede the earlier two-Medium proposal.

Direct, Review and Deliver use plain language and separate the decisions an agent
needs to make. Readability takes precedence over minimizing word count. Deliver now
shares Direct's explicit subagent-selection rule; disclosing inherited defaults is
not a fallback. If selection is unavailable or restricted, the worker asks the user
for guidance, informs its manager which work waits, and continues independently
useful assigned work where permitted. Waiting work stays unfinished, and other
progress cannot substitute for evidence needed by the agreed result. Guidance does
not bypass native restrictions.

Brainstorm adapts [Superpowers brainstorming at commit 2ce8aa1](https://github.com/obra/superpowers/blob/2ce8aa15d05bd57213e6f746f953aafb7ded7a8b/skills/brainstorming/SKILL.md).
Its MIT notice is packaged beside the skill in `skills/brainstorm/LICENSE`; attribution
is outside the loaded skill instructions. Native question tools and available visual
skills replace the upstream companion-server workflow. Plan is our own workflow.

The package retains the reporting-only runtime: hooks, registry, transport, commands
and archival ownership do not change. UK Dev wrapper adoption must reconcile existing
callers and overlapping guidance, while preserving its outcome contract and domain
requirements. Its optional-expiry reminder change remains separate work.

Source/package checks and independent scenario reviews establish written consistency,
not improved field results or automatic compliance. Installed discovery and hook trust
must be verified separately from source adoption. Preserve the user's Git-ignored
review drafts and pre-adoption snapshots after adoption; they are not packaged skills.

## Model choices for delegated work and plan reviews — 0.5.3 (2026-11-17)

[Direct](../../skills/direct/SKILL.md#choose-the-model-for-the-work) owns the
shared model guide, including the visual and writing role for Terra and
focused, repeatable assignments for Luna. Deliver follows it when the worker
chooses a model. [Plan](../../skills/plan/SKILL.md#use-explicit-reviewer-settings)
specifies GPT-6.2 Sol for its two independent reviewers.

## Scope and maintenance — 0.5.5 (2026-12-14)

A plan can make an unnecessary feature look essential by adding a test for it.
Plan's first reviewer checks proposed additions against the user's goal and
current project constraints. Direct can resolve newly discovered needs within
existing permissions and explains consequential choices in the handoff. Review
checks what the user actually has to learn, operate or maintain.

Retiring a checkout can leave a stale link in the owning chat. Direct verifies
the assignment's attachments during cleanup and preserves uncertain links.
