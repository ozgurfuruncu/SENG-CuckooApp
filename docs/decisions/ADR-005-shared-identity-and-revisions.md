# ADR-005 · Shared personal details and versioned delivery

Accepted for implementation by the product owner in conversation on 23 December 2026. Extends [ADR-004](ADR-004-photo-pilot.md) PIL-1, PIL-3, PIL-4 and PIL-5 under #1, #2, #5, #8–10, #13 and #60. Integration review remains pending.

* One invited identity owns name, surname, operating city and photograph. Preserve role enrollment, role-specific introductions and taker skills, occupation and interests. Keep direct taker signup. Addition of TAKE from CREATE requires complete personal details and a nonblank creator introduction. Resolve conflicting legacy details privately before shared edits. Test both upgrade paths, authorization, session rotation and conflict resolution.
* Project the taker profile only to eligible task owners under the existing applicant visibility rule. Threads include task and peer context, with the same protected avatar access. Verify withdrawal, rejection, cancellation, expiry and unrelated users.
* Keep a single logical delivery. Version IDs remain the review target. Corrections must reference the latest reviewed version and may keep its photos. Keep one pending review, immutable history and the 30-day purge. Test concurrent edits, stale reviews and cross-task photo references.
* Use the existing dialogs and Turkish budget controls, test mobile and desktop, and retain the budget-only pilot. No fee, payment, escrow or new category is approved.

Upgrade the client and API together to 0.6.0. Preserve the /api/v1 base. The role enrollment and correction payloads change. Back up and rehearse the upgrade before deployment.
