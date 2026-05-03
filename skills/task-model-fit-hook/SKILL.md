---
name: task-model-fit-hook
description: Install and maintain Codex project hooks that check whether the active model and reasoning effort match each incoming task. Use when a user wants model/智能等级 fit checks, task-type based model recommendations, Codex hook registration, project-level hook setup, or guidance on whether this should be a global hook.
---

# Task Model Fit Hook

## Purpose

Install a deterministic `UserPromptSubmit` hook that classifies the next user prompt, compares it with the active model and reasoning effort, and injects a concise warning when the configuration is mismatched.

Use project-local hooks by default. Use global hooks only for weak, organization-wide reminders or when every project shares the same model policy.

## Install Workflow

1. Confirm target scope:
   - Project scope: default and recommended.
   - Global scope: only after explaining the risks in `references/global-hook-policy.md`.
2. Run the installer from this skill:

```bash
python3 <skill-dir>/scripts/install_model_fit_hook.py --project <repo-root>
```

3. For preview only:

```bash
python3 <skill-dir>/scripts/install_model_fit_hook.py --project <repo-root> --dry-run
```

4. For a global weak reminder hook:

```bash
python3 <skill-dir>/scripts/install_model_fit_hook.py --global --dry-run
```

Only run `--global` for real after the user explicitly approves global behavior.

## What The Installer Does

- Creates `<target>/.codex/hooks/model_task_fit.py` for project installs, or `~/.codex/hooks/model_task_fit.py` for global installs.
- Creates or merges `hooks.json` without deleting existing hook entries.
- Ensures `config.toml` contains `[features] codex_hooks = true` without replacing other config.
- Installs a general task classifier with optional project-local policy override at `.codex/model_fit_policy.json`.

## Policy Override

If a project needs custom categories, create `.codex/model_fit_policy.json`:

```json
{
  "rules": [
    {
      "name": "critical-backend",
      "keywords": ["migration", "schema", "permission", "audit"],
      "recommended_model": "gpt-5.3-codex",
      "recommended_effort": "high",
      "reason": "Critical backend contract changes require deeper coding reasoning."
    }
  ]
}
```

Rules are checked before built-in defaults. Keep rules simple and deterministic.

## Validation

After installation, run:

```bash
python3 -m json.tool <target>/.codex/hooks.json
printf '{"hook_event_name":"UserPromptSubmit","model":"gpt-5.5","prompt":"continue implementation"}' | <target>/.codex/hooks/model_task_fit.py
```

For global installs, replace `<target>/.codex` with `~/.codex`.

## Recommendation Matrix

Default built-in behavior:

- Normal backend/API/test/CLI implementation: `gpt-5.3-codex medium`.
- Migrations, schema, state machines, permissions, audit, precompute, dependency blocking, concurrency, transaction semantics: `gpt-5.3-codex high`.
- Large reviews, milestone closeout, end-to-end failure diagnosis: `gpt-5.3-codex high/xhigh`.
- Frontend visual/interaction/design work: `gpt-5.5 medium/high`.
- Product docs, requirements, report writing, expression cleanup: `gpt-5.5 medium`.
- Unclear tasks: `gpt-5.5 medium` and clarify scope before editing.

## Global Hook Policy

Before installing globally, read `references/global-hook-policy.md`. Default answer: do not use a strong global hook for all projects. Prefer project-local hooks because task categories, model availability, and repository workflows differ.
