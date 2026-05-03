# Contract-First Control Stack Template

Use this reference when creating, reviewing, or porting the development methodology into another project.

## 1. Suggested Directory Layout

```text
docs/
+-- contracts/
|   +-- README.md
|   +-- api-contracts.md
|   +-- internal-interfaces.md
|   +-- error-codes-and-permissions.md
|   +-- data-and-task-contracts.md
+-- development-plan/
|   +-- README.md
|   +-- roadmap.md
|   +-- task-granularity.md
|   +-- engineering-standards.md
|   +-- change-control.md
|   +-- verification-and-acceptance.md
|   +-- contract-governance.md
+-- progress/
    +-- README.md
    +-- milestones.md
    +-- tasks.md
    +-- contract-checklist.md
    +-- test-acceptance-log.md
    +-- blockers.md
```

Use different names if the project already has a convention. Keep the three layers separate:

- Contract layer defines what must stay stable.
- Development-plan layer defines how work is executed.
- Progress layer records current reality.

## 2. Agent Instruction Snippet

Add a project-specific version of this snippet to `AGENTS.md`, `AGENT.md`, or the repo's equivalent instruction file:

```markdown
## Project Control Loop

- At task start, read the current progress tracker, development rules, and relevant contract/design docs before editing.
- When the user says "continue", infer the next unfinished task from `docs/progress/tasks.md`.
- Keep the task boundary to one independently verifiable slice.
- Before editing shared symbols, public contracts, data schemas, state machines, permissions, or cross-module behavior, run impact analysis with the project's configured code-intelligence tool. If none exists, use targeted `rg` searches for callers and contract references.
- If implementation needs to change a contract, update the contract document or decision record before depending on the new behavior in code.
- At task end, run the required verification, update progress tracking with actual results, and create a focused git commit when requested by the project workflow.
```

## 3. Development-Plan README Outline

```markdown
# Development Plan And Standards

## Scope

List the parts of the product covered by the first implementation phase.

## Document Priority

1. Product requirements or module README files.
2. Technical solution documents.
3. Contract/API/interface plan.
4. Development plan and engineering standards.
5. Decision records created during implementation.

If implementation conflicts with documents, update the design or decision record before changing code.

## Principles

- Module boundaries first.
- Contract stability first.
- Small, independently verifiable tasks.
- Impact analysis before cross-module or shared changes.
- Query/read surfaces before management/write surfaces when that reduces integration risk.
- Compatibility protection for published APIs, CLI outputs, state values, stable codes, and result schemas.
- Observability, permission checks, and audit hooks as part of mainline work, not cleanup.

## Task Start/End Flow

1. Read progress, development rules, and relevant contract/design docs.
2. Identify the task boundary and expected verification.
3. Run impact analysis for shared or non-trivial changes.
4. Implement the smallest complete slice.
5. Run verification.
6. Update progress tracking.
7. Commit the focused change if the workflow requires it.
```

## 4. Task Template

```text
ID:
Milestone:
Module:
Task name:
Design basis:
Change scope:
Out of scope:
Inputs:
Outputs:
Permission actions:
Error codes:
Audit requirements:
Verification requirements:
Acceptance criteria:
Impacted contracts:
Rollback or compatibility plan:
Status:
Updated at:
```

## 5. Task States

Use a small shared state vocabulary:

| State | Meaning |
| --- | --- |
| `Not started` | No design or implementation work has begun. |
| `Designing` | Interface, data model, or implementation plan is being refined. |
| `In progress` | Code or docs are being changed. |
| `Self-testing` | Implementation is complete and local tests are running. |
| `Needs integration` | Module is ready and waiting for cross-module verification. |
| `Needs acceptance` | Integration is complete and awaiting acceptance criteria. |
| `Done` | Verification, docs, and tracking are complete. |
| `Blocked` | Work cannot continue due to an unresolved dependency, defect, or decision. |

Translate labels to the project's language, but keep the meanings stable.

## 6. Change Levels

| Level | Type | Required handling |
| --- | --- | --- |
| L1 | Module-internal change | Module tests are usually enough. |
| L2 | Contract change | Update contract docs before implementation. |
| L3 | Data/schema change | Add migration, impact analysis, compatibility or rollback note. |
| L4 | Behavior/state/security semantic change | Add decision record and regression tests. |
| L5 | Breaking change to published behavior | Default to not allowed; require versioning or migration period. |

Upgrade a task to the higher level when a local change affects public contracts, state values, permissions, audit, result schemas, or downstream consumers.

## 7. Contract Checklist

Track each contract with these fields:

```text
Contract id:
Type: API | CLI | Internal interface | Data | Task/state | Permission/audit
Provider:
Consumers:
Inputs:
Outputs:
Errors:
Permissions:
Audit events:
Idempotency:
Compatibility rule:
Verification:
Status:
Last changed:
```

Freeze contracts once integration starts. After freeze, allow additive compatible changes only unless a decision record approves a versioned breaking change.

## 8. Verification Baseline

Define commands per stack. Example categories:

| Change surface | Required verification |
| --- | --- |
| Backend logic | Focused unit tests and relevant regression tests. |
| API/CLI | Success, invalid input, permission denied, not found, response shape, and generated schema/client checks. |
| Database | Migration head check, generated SQL or dry run, model tests, compatibility note. |
| Frontend | Typecheck, unit tests, build, and browser smoke for changed flows. |
| Async task/state machine | Success path, retry/failure path, concurrency/locking, old data remains usable. |
| Milestone closure | End-to-end or smoke verification that exercises the runnable user flow. |

Record commands and outcomes in `docs/progress/test-acceptance-log.md`.

## 9. Progress Tracker Rules

- Update `tasks.md` when a task starts, changes state, or finishes.
- Update `contract-checklist.md` when any contract is designed, implemented, frozen, or changed.
- Update `test-acceptance-log.md` after every meaningful verification run.
- Update `milestones.md` only when all required tasks and acceptance checks for that milestone are complete.
- Update `blockers.md` immediately when work cannot safely continue.

Never mark a task done just because code was written. It is done only when implementation, verification, documents, and tracking agree.

## 10. Commit Hygiene

Before committing:

- Review changed files for task scope.
- Exclude local indexes, caches, secrets, generated analysis folders, and unrelated metadata.
- Run the project's formatting or diff check.
- Use a commit message that names the task id or contract changed.
- If code structure or call relationships changed and the repo uses a code graph, refresh the index after commit.
