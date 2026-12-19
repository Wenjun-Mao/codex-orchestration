# VPN-free iPhone access to an existing web app

Start with what the owner wants to do. For example, “Find a discussion,
follow it to a page and save a note.” Use the tasks already agreed on.
For an update, start with [Already installed?](#already-installed).

## What to decide together

- **Daily use.** Prefer the Home Screen for everyday use and Safari for setup
  and fallback. Name any tasks that must work in both. Specify how quickly a
  saved change should appear, when the app locks and what happens to drafts.
- **Access.** Say which records, files and actions are available. Include
  background jobs and any data reachable through search or earlier versions.
  Keep administration, enrollment and recovery private.
- **Exposure.** Identify the host, public sign-in surface, certificate name
  disclosure, costs, network changes, downtime and rollback. Preserve private
  access. Flag any proposed retirement separately.
- **Release.** Specify the required checks, who accepts the sample and who may
  activate the service. Default to no new spending or real test writes. Never
  infer approval from a sample plan.

## How the tasks shape the design

Reuse the UI without exposing a private service that trusts every visitor.
Require sign-in before showing private content and check permissions on every
request, including file downloads and background jobs.

A **live workbench** can reuse existing forms and validation with tightly
limited access to current records. A save or import affects real data. Jobs
can continue after Lock. On return, check receipts or job status before retrying.

A **published library** can serve a curated copy without a path back to the
source. For a report, stop there. If the owner needs to add notes, a private
writer can authorize just that action. A confirmed save and the next published
edition are separate events.

## First setup

Plan the following stages for an authorized implementation.

1. **Before the phone visit**, prepare rollback and an isolated fictional
   sample. Use test substitutes or block calls to live providers so the app
   and its background jobs cannot send real emails, incur API charges or
   publish content. Verify that the installed build reveals no private data
   when signed out and keeps enrollment private. Test session expiry,
   revocation and shutdown through restart. If writes are allowed, interrupt
   a sample save and verify recovery.
2. **With the owner**, use one trusted link. Enroll privately on the final
   origin only if needed. Close enrollment and clear setup sessions before
   opening the locked sample. The owner handles passkey prompts and confirms
   cellular access with Wi-Fi and VPN off. Try a familiar task, a quick return,
   Lock and any approved sample save. The agent verifies observable results.
3. **After required checks and any separate acceptance**, follow the approved
   activation terms. Isolate the live source from sample state. Check access
   while signed out, a fresh unlock, a familiar read and continued private access.

## Already installed?

Keep the existing origin and enrollment for compatible updates. Repeat affected
checks and mandatory project safeguards. An unchanged phone experience may need
no visit. After recreating the service, verify a fresh sign-in with the existing
passkey. Repeat the affected isolated trial if identity, permissions, exposure,
routing or recovery changes.

See the [full guide](VPN-Free-iPhone-Access.md) for the decision table, detailed
release checks and rollback.
