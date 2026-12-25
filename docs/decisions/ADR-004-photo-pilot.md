# ADR-004 · Invitation-only local task pilot

[ADR-005](ADR-005-shared-identity-and-revisions.md) supersedes the independent personal details and avatar rules, and updates second-role enrollment, applicant visibility and submission revisions for API 0.6.0.

Accepted for implementation by the user's pilot decisions and plan approval on 2026-12-21 against develop 4319c30. Human integration review and live release remain pending. Supersedes single-role, vehicle-only and simulated funding provisions of ADR-001/002/003 and historical issue criteria (including #60 item 6, #61, #7 and #11 refund). The assessed sprint stays fixed. Preserve the modular monolith, peer review, protected branches, no real payments, professional verification, inspection, custody or representation.

## Story, feature spec and acceptance mapping

- PIL-1 (#1 #2 #13, identity lead, P0). Invite-only registration, dual participation, private session cookie. Exercise one-use operator invitations, recovery, expiry, CSRF, cross-tab revocation and denied writes. One identity with independently registered role profiles, names, optional avatars, declared cities and skills. Legacy incomplete accounts may finish existing work.
- PIL-2 (#3 #4 #60 #61, marketplace lead, P0). Permit vehicle exterior, storefront and product photographs only with permission. Exact budget of 100–10000000 kuruş, no fund/release/stats operations or ledger mutations. Reject invalid prices, cities, past deadlines and unauthorized edits. Verify upgrades from 0005 without inventing amounts.
- PIL-3 (#5 #6 #11 #60, marketplace lead, P0). Edit/delete only OPEN with no application ever. Withdraw pending once, no duplicate applications, select exactly one. Owner cancels OPEN or ASSIGNED before first evidence with a visible reason. Test stale writes and races. Personal applications and applicant names respect visibility.
- PIL-4 (#8 #9 #10 #12 #13, integration lead, P0). Assignment directly enables evidence and revision. Private instructions and thread per assignment. Never grant applicants private data. Test permission, stale reviews, unread state, expiry, lifecycle history and purging. Warn at 60 inactive days and expire at 90. Purge private content after 30 terminal days, rotate backups within 30 days.
- PIL-5 (#60, UI lead, P1). Turkish public landing, branded responsive themes, accessible forms, dashboards and automatic updates. Test real journeys on mobile and desktop, including failures.
- PIL-6 (#13, integration lead, P0). Clean HTTPS deployment, isolated development data, rehearsed upgrades, database readiness, backups and restoration. Test persistence, negative access and secret handling.

## PIL-1 clarification · one account per email

One invited identity has one normalized email and password. Per the product owner, CREATE (Görev veren) and TAKE (Görev alan) each require separate registration. Initial signup creates only the selected profile. An authenticated user can register the second profile explicitly with its own name and city, without another invitation. Profile fields and avatars are independent. Sign-in and switching reject unregistered roles. A browser session has one active role across tabs. Changing roles rotates the cookie and CSRF token without extending expiry. Enforce role, ownership, assignment and lifecycle rules together. Preserve established business relationships during migration and require explicit enrollment for new roles. Test both dashboards, profile isolation, stale sessions and denied actions.

The pilot contract in api/openapi.yaml implements these decisions. Preserve /api/v1 paths unless explicitly replaced. Replace the entire browser and API together at cutover. Rehearse on isolated copies, back up before upgrade, restore the snapshot with the previous images if needed before accepting traffic. Do not downgrade across new writes. No existing GitHub review is claimed for this decision.

## Delivery refinement · 23 December 2026

The product owner approved the consolidation plan in conversation. It extends PIL-1/2/3/5 under #60 and #61. Preserve the existing login and role authorization rules. Offer a private link for enrollment, expose second-profile registration in profile settings and contextual prompts, and show switching only for two registered profiles. Validate direct links, failed enrollment and cross-tab switching.

Use lifecycle activity ordering for the creator dashboard only. Test stable pagination, unchanged discovery order and denial of activity sorting outside owned tasks. Keep messaging and retention clocks independent. Use Turkish lira input with exact kuruş submission. Validation responses may identify recognized fields but must never include input values. Test malformed amounts and private inputs. Before applications show edit and confirmed deletion, then reasoned cancellation until first submission. Keep the existing cancellation endpoint and evidence rules. Verify the full vehicle photo journey, product photos and storefront discovery on both screen sizes.
