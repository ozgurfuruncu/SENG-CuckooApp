# Cuckoo pilot architecture

This supplement describes the invitation pilot at [API 0.6.0](../../api/openapi.yaml) and [migration 0012_revisions](../../backend/migrations/versions/0012_revisions.py). The assessed sprint diagrams remain historical. [ADR-005](../decisions/ADR-005-shared-identity-and-revisions.md) extends the pilot scope and acceptance criteria.

## C4 context · PIL-1, PIL-2 and PIL-4

```mermaid
flowchart TB
    Creator["Person acting as Görev veren"] -->|Publishes and reviews| App["Cuckoo photography marketplace"]
    Worker["Person acting as Görev alan"] -->|Applies and delivers| App
    Operator["Pilot operator"] -->|Issues links and reviews reports| App
    Operator -->|Delivers private link| Channel["External trusted channel"]
    Channel --> Creator
    Channel --> Worker
```

One person can register both profiles under one email. The operator handles delivery outside Cuckoo. Registration creates the identity automatically. A budget states what the creator offers for permitted vehicle exterior, storefront or product photographs. Cuckoo provides neither professional inspection nor payment processing.

## C4 containers · PIL-6

```mermaid
flowchart TB
    Browser["Browser · React and TypeScript"]
    subgraph Host["Production Compose host"]
        Edge["frontend · nginx"]
        API["backend · FastAPI and SQLAlchemy"]
        Migration["migrate · Alembic"]
        DB[("db · PostgreSQL 16")]
    end
    Browser <-->|HTTPS · static assets and same-origin API| Edge
    Edge -->|HTTP /api/v1| API
    API -->|Restricted runtime role| DB
    Migration -->|Owner credentials · one-time upgrade| DB
```

Only nginx publishes a port. The [production configuration](../../docker-compose.production.yml) separates the proxy and database networks. The [migration job](../../backend/migrate.py) grants runtime access and excludes the frozen simulation ledger. Production readiness checks database connectivity and migration head. The separate [local stack](../../docker-compose.yml) binds loopback ports for the UI and API. See the [operations guide](../pilot-operations.md) for backup and recovery.

## C4 components inside the backend · PIL-1 to PIL-4

```mermaid
flowchart LR
    Entry["app.main:app · /api/v1"] --> Identity["Identity and profile"]
    Entry --> Tasks["Task publication and discovery"]
    Entry --> Apps["Applications and assignment"]
    Entry --> Thread["Assignment messages and reports"]
    Entry --> Evidence["Evidence and review"]
    Tasks --> Identity
    Apps --> Identity
    Thread --> Identity
    Evidence --> Identity
    Apps --> Rules["Shared task model and lifecycle guards"]
    Tasks --> Rules
    Thread --> Rules
    Evidence --> Rules
    Entry -->|Schedules| Retention["Expiry and private data cleanup"]
    Retention --> Rules
```

Arrows show selected in-process dependencies. [Identity](../../backend/app/identity/routes.py) resolves the cookie to an unexpired session and registered profile. Authenticated writes also require origin and CSRF checks. Resource handlers enforce the relevant role, participant relationship and state. The [operator CLI](../../backend/app/identity/cli.py) runs separately inside the backend container.

The shared database lets [assignment](../../backend/app/applications/routes.py) lock a task, verify the application and record the selection in one transaction. This avoids a distributed consistency problem. In return, changes to the shared task model require regression tests across several modules.

## Persistent relationships · PIL-1 to PIL-4

The diagram shows the main live relationships. Keys and constraints are defined by the [Alembic revisions](../../backend/migrations/versions/).

```mermaid
erDiagram
    direction LR
    accounts ||--|{ role_profiles : registers
    accounts ||--o{ identity_choices : reconciles
    role_profiles ||--o{ auth_sessions : activates
    accounts ||--o{ tasks : owns
    accounts o|--o{ tasks : undertakes
    accounts ||--o{ task_applications : submits
    tasks ||--o{ task_applications : receives
    tasks ||--o{ task_events : records
    tasks ||--o{ task_messages : groups
    accounts ||--o{ task_messages : sends
    tasks ||--o{ evidence_submissions : receives
    accounts ||--o{ evidence_submissions : delivers
    accounts o|--o{ evidence_submissions : reviews
    evidence_submissions ||--o{ evidence_photos : uploads
    evidence_submissions ||--|{ evidence_version_photos : displays
    evidence_photos ||--|{ evidence_version_photos : reused
```

- Each session references an existing profile through `(account_id, active_role)`. One account shares name, city and avatar across CREATE and TAKE. Conflicting legacy details stay separate until the owner resolves them. Descriptions remain role-specific. The legacy preference grants no permissions. Single-use `auth_tokens` are keyed by digest and unique by email and kind so an invitation can precede its account.
- A delivery has one original ID and one row per version. Version-specific photo links preserve display order and reuse the original private bytes. Each review targets an immutable version ID.
- Ownership and assignment reference account IDs. A unique task and worker pair prevents reapplication after withdrawal. [Application outcomes](../../backend/app/applications/model.py) derive from withdrawal, assignment and task state. The task holds the only selected worker. That immutable pairing also defines the [message thread](../../backend/app/applications/conversations.py), with read receipts and report reasons on messages.
- New tasks require an integer budget of 100–10,000,000 kuruş. Legacy amounts that could not be converted exactly remain unavailable for discovery. Evidence bytes live in PostgreSQL alongside submission notes and review decisions. This simplifies atomic writes and increases database and backup size. A partial unique index allows at most one unreviewed submission per task.

## Task states · PIL-2 to PIL-4

```mermaid
stateDiagram-v2
    [*] --> OPEN : publish
    OPEN --> ASSIGNED : select pending applicant
    OPEN --> CANCELLED : cancel with reason
    ASSIGNED --> CANCELLED : cancel before delivery
    ASSIGNED --> EVIDENCE_SUBMITTED : submit
    EVIDENCE_SUBMITTED --> REVISION_REQUESTED : request changes
    REVISION_REQUESTED --> EVIDENCE_SUBMITTED : resubmit
    EVIDENCE_SUBMITTED --> COMPLETED : approve
    OPEN --> EXPIRED : deadline or inactivity
    ASSIGNED --> EXPIRED : inactivity
    REVISION_REQUESTED --> EXPIRED : inactivity
    EVIDENCE_SUBMITTED --> EXPIRED : inactivity
```

[Editing and permanent deletion](../../backend/app/tasks/routes.py) require an open task with no application ever and a matching version. Deletion removes the record. The UI offers cancellation once someone has applied. The API also accepts early cancellation. Completed threads are read-only. Cancelled or expired threads are inaccessible.

The creator list requests `scope=created&sort=activity`. Applications, withdrawals and lifecycle events update `last_activity_at`. Chat has its own ordering. Messages alone do not postpone [expiry after 90 inactive days](../../backend/app/evidence/retention.py). The hourly cleanup also expires open tasks past deadline and purges private task content 30 days after closure.

## Sequence · why the owner cannot apply under a second profile

```mermaid
sequenceDiagram
    participant B as Browser
    participant I as Identity
    participant A as Applications
    participant D as PostgreSQL
    B->>A: POST /tasks/{taskId}/applications<br/>with task version
    A->>I: Resolve session and require TAKE
    I->>D: Check session and active profile
    D-->>I: Registered profile and account ID
    I-->>A: Applicant after CSRF check
    A->>D: Lock task row for update
    D-->>A: Owner, state and version
    alt Applicant account owns the task
        A->>D: Roll back
        A-->>B: 403 FORBIDDEN
    else Different account and eligible application
        A->>A: Check open task, version and uniqueness
        A->>D: Insert application, update activity<br/>and commit
        A-->>B: 201 PENDING
    end
```

The sequence assumes a complete TAKE profile. A CREATE session is rejected earlier with `403 ROLE_REQUIRED`. Review [dual participation tests](../../backend/tests/test_dual_participation.py), [application tests](../../backend/tests/test_applications.py), [evidence tests](../../backend/tests/test_evidence.py) and the [two-browser walkthrough](../teammate-review.md).
