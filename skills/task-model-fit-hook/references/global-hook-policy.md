# Global Hook Policy

## Default Position

Do not install the model-fit hook globally as a hard policy by default.

Project-local hooks are safer because model choice depends on project type, task mix, accepted risk, and team conventions. A backend service, frontend prototype, document-heavy repo, and research repo should not share one strict model policy.

## When Global Is Acceptable

A global hook is acceptable only when it is weak and advisory:

- It never blocks prompts.
- It never auto-switches models.
- It uses broad defaults and tells the agent to verify project-local policy first.
- It allows project-level `.codex/model_fit_policy.json` to override built-in rules.
- It is installed with explicit user approval.

## When Global Is Not Appropriate

Avoid global install when:

- Different projects use different model names or providers.
- Some projects are document/product/design heavy and others are backend-heavy.
- The hook would create noisy warnings on casual conversations.
- The team expects project governance to live in repo-local config.
- The environment has unstable hook support or unmanaged global config.

## Recommended Pattern

Use a global hook only as a weak reminder to check fit. Use project-local hooks for actual recommendation matrices.

For most teams:

1. Keep a global skill available.
2. Install project-local hook during project onboarding.
3. Put project-specific overrides in `.codex/model_fit_policy.json`.
4. Record the rule in `AGENTS.md` or project development docs.
