# VPN-free iPhone access for a private web app

Use the relevant sections to plan the work. The examples and checklists give
the future implementer a way to verify the plan. They grant no permission to
change an app, expose a service or use live data.

[Decision](#agree-on-the-scope) · [Architecture](#choose-an-architecture) ·
[Checks](#release-checks) · [Updates and rollback](#updates-and-recovery)

## Agree on the scope

Fill in what the project already answers. Lead with one recommendation and
surface only the decisions that still need the owner. A small update may need
just a few sentences.

| Decision | What the plan should settle |
| --- | --- |
| Daily use | Who uses the app, the familiar tasks, which icon to open, what must also work in Safari and how fresh the screen needs to be. |
| Permissions | What the phone can read and change, what stays private and the maximum impact of a compromised service. Include files, jobs and indirect actions. |
| Privacy | What an unlocked session exposes, when it expires, how to lock manually and whether unsent text is discarded or can be recovered. Consider App Switcher previews. |
| Operations | The host and operator, public sign-in surface and certificate disclosure, account and network changes, cost, interruption, rollback and any retirement. |
| Release | Mandatory checks, optional checks, any separate sample acceptance, final editing state, activation authority and private services to preserve. |

Keep existing project requirements. If activation needs a further decision,
say so in the handoff. A failed safeguard blocks activation. A higher cost,
wider access, weaker privacy or an irreversible step outside the agreed scope
needs a new decision. Do not ask again for routine steps already authorized.

## Choose an architecture

Choose the interface, data path and write authority independently. Keep the
current UI if it works on the phone. A passkey establishes who signed in.
The service still needs limits on what it can read and change.

| Everyday need | Candidate data path | Main trade-off |
| --- | --- | --- |
| Check the latest report or status | Small read-only snapshot | Publication adds delay. The viewer needs no connection to the source. |
| Search documents and follow links | Published edition of approved content | Everything in the copy could be exposed. A save may precede republication. |
| Look up a fresh answer without holding a copy | Narrow on-demand read API | Each lookup reaches a private service. Bound the data and work per request. |
| Use existing workflows against current records | Restricted live workbench | A compromised service could exercise its granted rights against live data. |

Start with the smallest option that meets the actual freshness and access
needs. Reuse an existing suitable route or identity provider. The examples
below describe two different decisions for a single owner. For multiple users,
external transactions or administration, reassess authorization and recovery.

### A live workbench

An owner needs existing forms, validation, imports and job progress. The
phone service reuses those workflows with a restricted database role. Limit
the service to reviewed actions and necessary destinations. Keep administration,
permanent deletion and credential recovery private.

A save changes real records. A quick return might preserve a form. In this
example, Lock or five minutes without an accepted interaction discards unsent
fields. Time away counts. Accepted jobs and saved results can outlive the
session. Unlock returns to a safe read. Check the receipt, job or file before
retrying an interrupted action. Never resubmit on unlock.

### A published library with optional editing

A private publisher assembles a consistent edition of approved material. The
isolated viewer reads only that edition. Review every included field, search
result, earlier version, link and attachment for disclosure. A read-only
library needs no writer.

If the owner needs edits, one approach is a separate private writer. In this
example a designated browser controls whether phone editing is available.
Verify that browser's binding and start with editing off. The writer checks
permission and the current version at commit. Switching editing off blocks
further changes and preserves accepted saves. Require fresh verification for
sensitive actions such as restoring an earlier version. Keep device management
and source synchronization private.

An encrypted draft belongs to that installation until the service confirms
the save. Explain what clearing site data or losing the credential could cost.
Offer a way to check an uncertain save before retrying it. Distinguish a
confirmed revision from a refreshed reading copy.

### How quickly should a change appear?

Measure from confirmed save to visible change on the phone. Separate the time
of the source data from the time it was published. A fresh build can contain
older data. Live reports may still depend on upstream feeds or background jobs.

For a published copy, account for the publisher's interval, build time and
viewer refresh. Test a change just after a publisher read. Validate a complete
edition before replacing the previous one atomically. Confirm the running
viewer sees the replacement. Check failed builds, stale data, expiry and
recovery. Publication expiry and session expiry serve different purposes.

## Release checks

Use these checks to design the verification and rollback sections of the
handoff. Select the ones that apply. For a working installation, start with
[updates and recovery](#updates-and-recovery).

### Before any public access

- Confirm the provider's current terms, capacity, costs and account changes.
  Record the known-good version, private entrance and neighboring services
  privately. Identify how to withdraw only this route and recover accepted work.
- Expose only a service that requires authentication before returning private
  content. Never forward an existing private site that trusts all visitors.
  Keep setup, recovery and administration private. Separate each app's origin,
  credentials, sessions, signing keys, network access and shutdown controls.
- If considering [Tailscale Funnel](https://tailscale.com/docs/features/tailscale-funnel),
  anyone on the internet can reach that endpoint. Choose a neutral name before
  requesting HTTPS because [certificate names can become public](https://tailscale.com/docs/how-to/set-up-https-certificates).
  Check the [plan](https://tailscale.com/pricing), combined grants and app-specific
  node permissions. Limit outbound access separately. Keep the public proxy
  away from management sockets, databases and unrelated services.
- Check [authorization on every request](https://cheatsheetseries.owasp.org/cheatsheets/Authorization_Cheat_Sheet.html),
  including methods and actions inside shared forms, files, APIs and jobs.
  Check actual database privileges, including inherited rights. A read-only
  copy needs no source credentials. If write permission cannot be confirmed,
  deny the write.

### Prepare without the owner

- Stage a conspicuously labeled fictional sample. Separate its records,
  sessions, grants, drafts, receipts and jobs from live state. Before the
  trial, verify that the app and its workers route provider calls to test
  substitutes or block them, including read-only calls. Keep any necessary
  live checks separate and within the owner's authorization.
- Exercise the installed build with its actual assets and mounts. Check
  signed-out denial, private actions, small screens, larger text, interrupted
  loads and offline return.
- For passkeys, use maintained [WebAuthn](https://www.w3.org/TR/webauthn-3/)
  support. Verify the expected HTTPS origin, relying party ID, challenge,
  signature, owner binding and user verification. Use short-lived, single-use
  challenges and rate limits. Choose a narrowly scoped relying party ID for a
  new app. Separate ports or paths alone do not isolate passkeys.
- Enforce [session expiry on the server](https://cheatsheetseries.owasp.org/cheatsheets/Session_Management_Cheat_Sheet.html).
  If the project has no policy, propose a five-minute idle lock including time
  away and a separate maximum lifetime appropriate to the app. Background
  polling must not extend access. Use host-only Secure, HttpOnly, SameSite
  session cookies and [protect state changes against forged requests](https://cheatsheetseries.owasp.org/cheatsheets/Cross-Site_Request_Forgery_Prevention_Cheat_Sheet.html).
- Check Lock, revocation in an open tab, Back, logs, caches and offline storage.
  Close [persistent connections](https://cheatsheetseries.owasp.org/cheatsheets/WebSocket_Security_Cheat_Sheet.html)
  on expiry or revocation. Keep private replies out of shared caches and
  prevent private content from reappearing after Lock.
- If writing is allowed, interrupt a fictional save after acceptance but
  before the reply. The accepted result should be discoverable exactly once.
  Check permission withdrawal during an edit, stale versions and draft recovery
  where applicable. Do not use real writes to prove a release.
- Rehearse shutdown and recovery with disposable credentials. Verify denial
  from outside the private network, including after restart, and confirm the
  private app and neighboring services remain available.

### One short phone visit

Prepare one trusted link, the correct icon, a familiar result and any fictional
files. Give one next action at a time. The owner handles native prompts and
confirms connectivity. With permission the agent can drive mirrored navigation
and check results directly. Never request codes in chat or repeated confirmations
of results the agent can observe.

1. **Enrollment when needed.** Keep public access closed and enroll privately
   on the final HTTPS origin. Setup may briefly require a VPN. Withdraw setup,
   disable enrollment and clear setup sessions. Enrollment alone must not open
   live data.
2. **Connection.** Open only the locked sample. Verify signed-out denial and
   private recovery. Ask the owner to check cellular access directly on the
   phone with Wi-Fi and VPN off. Check VPN status again after opening because
   [VPN On Demand](https://tailscale.com/docs/features/client/ios-vpn-on-demand)
   can reconnect. [iPhone Mirroring requires Wi-Fi](https://support.apple.com/en-us/120421).
3. **App entry and privacy.** Test the primary entry first. Check other promised
   workflows where they must work. [Home Screen installation can copy cookies](https://webkit.org/blog/14787/webkit-features-in-safari-17-2/).
   Verify a fresh sign-in separately. Do not assume local drafts or pairings
   move with the cookies. Check App Switcher previews with fictional text.
   If sensitive text remains visible, explain the limitation and check that
   tapping Lock before leaving clears the view.
4. **A familiar journey.** For a library, search a phrase, jump to the source,
   follow a link and return to the same line. For forms, try a fictional save
   and quick return. Check Lock. When a menu covers active controls, verify a
   tap affects only the menu. Include accessibility and offline journeys the
   owner relies on. Obtain separate sample acceptance if required.

### Activation and closeout

Only after authorization and required checks, close the sample route, stop
sample writers and invalidate sample access. Keep the intended enrollment.
Bind the approved data and permissions privately. Compare a familiar result
at the same cutoff. Reopen only the protected service. Verify signed-out
denial, a fresh owner unlock, a familiar live read and continued private
access. Coordinate the unlock during the same visit when feasible.

Restore normal preferences and tell the owner when the phone is no longer
needed. Remove disposable credentials, sample files and temporary downloads.
Report what is live, what stays private and what remains unverified. Distinguish
real handset results from emulation. Keep secrets, private hostnames, policy
exports, real content and screenshots out of shared handoffs.

## Updates and recovery

| Situation | What to verify or preserve |
| --- | --- |
| Compatible update | Preserve the origin, owner binding and credential. Verify changed behavior and required safeguards. No phone visit is needed if handset behavior is unchanged and fresh verification is unnecessary. |
| Service recreated | Keep compatible enrollment. Prove a fresh sign-in with the existing passkey. A surviving session cannot prove the credential still works. |
| Interaction changed | Repeat the affected journey in the supported entries it touches. Keep unrelated passing results. |
| Identity, permissions, exposure, routing or recovery changed | Reassess the changed boundary and repeat the relevant isolated trial before exposing real data. Obtain approval for increased risk. |
| Save interrupted | Check receipts and persisted results. Retry only after confirming rejection or absence. Unlock must never replay the action. |
| Lost credential, suspected exposure or integrity failure | Close the affected route, verify denial, invalidate sessions and revoke affected credentials. Preserve accepted work and use private recovery. |

For rollback, withdraw only this app's public route. Check actual route state
and external denial through restart. A closed terminal proves little.
[Background Funnel routes can resume after restart](https://tailscale.com/docs/reference/tailscale-cli/funnel).
A foreground listener inside a container may outlive its controlling command.

Restore a verified version compatible with current data and credentials, or
remain private. Recheck private access and neighboring services. Retire only
approved resources. Preserve unrelated policy changes, accepted work and
recovery material. Removing a service cannot erase certificate history.
