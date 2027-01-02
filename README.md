# Codex Orchestration

One repository for independently maintained personal plugins and standalone skills.

| Product | Status | Source |
|---|---|---|
| Relay | Active — worker-to-manager report forwarding | [plugins/relay](plugins/relay/README.md) |
| Flow | Retired for now — preserved for reference | [plugins/flow](plugins/flow/README.md) |

Each plugin owns its runtime, skills, tests, packaging and product documentation.
Standalone skills keep their instructions and supporting resources in `skills/<name>`.
Root `docs/` holds repository-wide decisions, consultations and the
[known-issues checklist](docs/known-issues.md). No shared runtime or build framework.

## Standalone skills

| Skill | Purpose | Source |
|---|---|---|
| External Consultation | Prepare, review and integrate outside consultation | [skills/external-consultation](skills/external-consultation/SKILL.md) |
| Codex Usage Retrospective | Explicitly invoked, read-only review of recent Codex work | [skills/codex-usage-retrospective](skills/codex-usage-retrospective/SKILL.md) |
| Relay App Check | Repo-local native Stop-hook check with one disposable worker | [skills/relay-app-check](skills/relay-app-check/SKILL.md) |
| Upstream PR | Use `$upstream-pr` to assess a contribution, prepare a focused patch or get an independent pre-submission review | [skills/upstream-pr](skills/upstream-pr/SKILL.md) |
| VPN-Free iPhone Access | Invoke `$vpn-free-iphone` to plan access to a private web app from an iPhone | [skills/vpn-free-iphone](skills/vpn-free-iphone/SKILL.md) |
| Hysteria Transfer | Copy and verify a file between a Mac and a Windows or Linux peer through Hysteria | [skills/hysteria-transfer](skills/hysteria-transfer/SKILL.md) |
| WD · Copy, Archive & Restore | Use `$wd-copy-and-archive` to locate WD My Cloud and verify file transfers and restores | [skills/wd-copy-and-archive](skills/wd-copy-and-archive/SKILL.md) |

Repository `skills/` is the authoring source, not a Codex discovery or installation
location. Deploy changes deliberately to the user's skill location; do not maintain
installed copies as a second authoring source. The initial External Consultation
import left its installation unchanged. Codex Usage Retrospective is deliberately
installed from a pinned source revision; invoke it with `$codex-usage-retrospective`.
Relay App Check is exposed only in this repository through
`.agents/skills/relay-app-check`, a relative symlink to its source directory. It is
not globally installed or shipped with Relay. No automatic deployment is added.

See [standalone-skill layout decision](docs/adr/0078-standalone-personal-skills.md).

Relay 0.5.0 adopts the separate Brainstorm, Plan and Review skills, with a thin
combined planning entrypoint and project wrappers. See the
[current decision](plugins/relay/docs/decisions/0008-reporting-only.md#core-skills-and-project-wrappers--050-2026-10-27).
The earlier [planning and strategic-review notes](docs/plans/2026-10-12-planning-grilling-and-strategic-review-notes.md)
remain historical; optional grilling and reminder-expiry changes are still deferred.

## Development

- Relay: `npm --prefix plugins/relay run release:check`; root `npm test` runs its tests only.
- Flow reference validation: `npm --prefix plugins/flow run validate`.
- Flow regression suite: `npm --prefix plugins/flow test`.
- Relay App Check helper fixtures: `node --test skills/relay-app-check/scripts/*.test.mjs`.
- Run Hysteria Transfer's offline tests with `python3 -B -m unittest discover -s skills/hysteria-transfer/tests`.

Relay releases use `relay/vVERSION` tags. Historical `vVERSION` tags belong to Flow
and retain the original root layout. Neither product is published to npm.
Use the historical tag/artifact to reproduce an old Flow release, not today's
relocated reference tree. Flow's legacy plugin identifier remains
`codex-orchestration`; no compatibility rename or new Flow release is intended.

See [repository layout decision](docs/adr/0077-multi-product-layout-and-flow-retirement.md).

Reusable host reference: [Codex messaging, task wakeup, and CLI execution](docs/codex-messaging-and-task-wakeup.md),
including Relay's queue method and the [bounded native-navigation probe](docs/field-tests/2026-10-02-native-navigation-wakeup.md).
