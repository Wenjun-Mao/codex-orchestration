---
name: upstream-pr
description: Evaluate, prepare or independently review a pull request for someone else's project. Use for a proposed contribution, an existing patch, a pre-submission decision or a maintainer follow-up.
---

# Contribute an upstream pull request

Aim for a change the maintainers can merge as submitted. They choose how
to land it. Start at the user's current decision and reuse valid evidence.

- **Idea.** Decide whether to proceed, join existing work, discuss first or
  pass. Stop there if the user asked for advice.
- **Preparation.** Make the authorized local change, test it and prepare
  the proposed PR. Preserve unrelated work.
- **Review.** Assess the supplied revision, including relevant local edits.
  Leave it untouched unless changes were requested.
- **Follow-up.** Check what actually landed or what feedback requires.

Keep advice, drafts and review local. Posting, pushing and triggering CI
each require authorization. An invitation to review grants none of these.

## Before investing in a patch

Confirm the upstream repository, target branch and current revision.
Read the contribution guide, local instructions, issue, PR template and
required checks. Does the project accept this kind of change from this
contributor? Check for prior discussion, open PR limits, required evidence,
sign-off and AI policies. Distinguish requirements from convention. If a
prerequisite is missing, explain the next step before investing more work.

**Check for competing work.** Search issues, open and draft PRs, closed or
merged attempts and recent commits. Use the symptom, alternative terms,
affected files and symbols. Read the closest diffs and discussions.
Check the target branch itself for fixes newer than the last release.

- If the target already works, show where it changed and skip the PR.
- If a proposal overlaps, link it and compare behavior and tests. Recommend
  joining it or isolate a distinct gap worth a separate contribution.
- If maintainers declined the approach, identify what has changed. Discuss
  unresolved design choices first. Flag any limits on the search.

If a patch still makes sense, study a similar external contribution where
available. Compare a direct merge with one maintainers reworked. Read the
original, comments, landed diff and tests. What did maintainers have to
add, simplify or prove? Turn the underlying assumption into a question
about this change. Separate evidence from predictions. Keep research
proportional to the decision.

## Prove the smallest complete change

State one observable promise and where the expected result comes from.
For a bug, reproduce it on the intended base. Prefer a minimal shareable
case and a nearby control that should keep working. Distinguish observed
impact from how common it might be. For documentation or a feature, use
the corresponding reader task or agreed acceptance example.

Trace the changed assumption from each relevant entry point through
conversions, stored state, decisions and user-visible results. Look for
parallel implementations. Can an intermediate value lose meaning, or a
fallback meant for display silently drive a decision? Follow the project's
patterns. Fix one problem across the paths that share it. Leave unrelated
improvements out.

Vary what the new decision depends on. Try interacting boundaries, equivalent
inputs represented differently and a control that should change the result.
For example, test a date filter with a record at midnight and one just
outside the range. Compare the list and export. Shuffling midday records a
thousand times never checks the boundary.

Check the actual result against an expectation derived independently of
the implementation. Show that the regression fails for the intended reason
before the fix and passes after. When coverage is doubtful, introduce
a plausible mistake in an isolated copy and see if the test catches it.
Keep private material out of examples. Run applicable checks and measure
relevant costs.

## Ask an independent reviewer to think like a maintainer

For substantive changes, get a review by someone who did not write the
patch. When available and authorized, delegate a read-only review to a
fresh subagent without the author's conversation. Give them the problem,
upstream expectations, exact base and candidate including relevant local
edits, and a way to inspect and test it. Withhold the author's explanation,
test results and earlier verdicts until they form their own view.

> Start from the project's requirements. Predict one input or sequence
> that might break the promise. Then inspect the diff and try your case.
> If you maintained this project, would you merge the PR as submitted?
> If you would replace or revise it, what would you change and can you
> demonstrate why? Could the proposed tests still pass with the defect?

Ask for the smallest counterexample, expected and actual behavior, the
affected path and evidence. Separate verified problems, unresolved risks
and optional preferences. A reviewer can conclude that no change is needed.
One reviewer usually suffices. Split genuinely different risks only when
useful. An assigned reviewer returns findings without delegating again.

Reproduce material findings. When fixing them, first capture a failing
regression, then check the fix and a neighboring control. Have a non-author
review the corrected final diff and rerun the counterexample. Base the
recommendation on that reviewed revision. If independent review is
unavailable, mark it pending and label any self-check accurately.

## Give a recommendation

Lead with the recommendation and the strongest evidence. State any concrete
reason a maintainer might still need to change the patch, the smallest
remedy and what remains unverified. Keep the response short for simple work.

For a PR draft, use the project's style and template. Show how to reproduce
the problem and what changed for users. Include the reason for this design,
checks, trade-offs and limits. Follow disclosure rules and user preferences
where compatible. Never invent an attestation or promise a direct merge.

## Just before opening or updating a PR

Refresh the target and repeat the competing-work check for new activity.
If the base moved or another fix appeared, reassess the gap and repeat
affected checks and review. Compare the exact outgoing diff with the
reviewed version. Exclude unrelated commits, private data and artifacts.

Verify the account, fork and both branches. Check for conflicts,
remaining project requirements and missing evidence. Confirm the user's
explicit authorization for publication and any CI it would trigger.
Otherwise keep the draft local. After an authorized submission, verify
the actual PR, base, head and check status.

## After maintainer feedback

If asked about the outcome, distinguish a direct merge, a replacement with
or without credit, and a closed or pending proposal. Verify the landed
change and attribution. Turn any material difference into a review question
that transfers to the next contribution.
