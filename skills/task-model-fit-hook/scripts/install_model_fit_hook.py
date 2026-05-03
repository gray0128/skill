#!/usr/bin/env python3
"""Install a Codex model/task fit hook into a project or CODEX_HOME."""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import sys
from pathlib import Path
from textwrap import dedent

HOOK_FILE_NAME = "model_task_fit.py"
HOOK_COMMAND_PROJECT = '/usr/bin/python3 "$(git rev-parse --show-toplevel)/.codex/hooks/model_task_fit.py"'
HOOK_COMMAND_GLOBAL = '/usr/bin/python3 "$HOME/.codex/hooks/model_task_fit.py"'

RUNTIME = r'''#!/usr/bin/env python3
"""Codex UserPromptSubmit hook for model/reasoning-effort fit checks."""

from __future__ import annotations

import json
import os
import re
import sys
from pathlib import Path

try:
    import tomllib
except ModuleNotFoundError:  # pragma: no cover
    tomllib = None  # type: ignore[assignment]

EFFORT_ORDER = {"low": 0, "medium": 1, "high": 2, "xhigh": 3}


def load_stdin() -> dict:
    raw = sys.stdin.read().strip()
    if not raw:
        return {}
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        return {"prompt": raw}


def load_toml(path: Path) -> dict:
    if not tomllib or not path.exists():
        return {}
    try:
        with path.open("rb") as fh:
            return tomllib.load(fh)
    except Exception:
        return {}


def find_project_root(event: dict) -> Path:
    cwd = Path(str(event.get("cwd") or os.getcwd())).resolve()
    for candidate in (cwd, *cwd.parents):
        if (candidate / ".git").exists() or (candidate / ".codex").exists():
            return candidate
    return cwd


def current_config(event: dict, root: Path) -> tuple[str, str]:
    global_cfg = load_toml(Path.home() / ".codex" / "config.toml")
    project_cfg = load_toml(root / ".codex" / "config.toml")
    model = event.get("model") or project_cfg.get("model") or global_cfg.get("model") or "unknown"
    effort = (
        event.get("model_reasoning_effort")
        or event.get("reasoning_effort")
        or project_cfg.get("model_reasoning_effort")
        or global_cfg.get("model_reasoning_effort")
        or os.environ.get("CODEX_MODEL_REASONING_EFFORT")
        or "unknown"
    )
    return str(model), str(effort)


def load_policy(root: Path) -> list[dict]:
    policy_path = root / ".codex" / "model_fit_policy.json"
    if not policy_path.exists():
        return []
    try:
        data = json.loads(policy_path.read_text(encoding="utf-8"))
    except Exception:
        return []
    rules = data.get("rules") if isinstance(data, dict) else None
    return rules if isinstance(rules, list) else []


def has_any(text: str, words: tuple[str, ...] | list[str]) -> bool:
    lowered = text.lower()
    return any(str(word).lower() in lowered for word in words)


def classify(prompt: str, root: Path) -> dict:
    text = prompt.strip()
    for rule in load_policy(root):
        keywords = rule.get("keywords", [])
        if isinstance(keywords, list) and has_any(text, keywords):
            return {
                "kind": str(rule.get("name") or "project_policy"),
                "recommended_model": str(rule.get("recommended_model") or "gpt-5.5"),
                "recommended_effort": str(rule.get("recommended_effort") or "medium"),
                "reason": str(rule.get("reason") or "Matched project-local model-fit policy."),
            }

    if has_any(text, ("frontend", "ui", "visual", "interaction", "css", "prototype", "design", "前端", "页面", "视觉", "交互", "样式", "设计")):
        return {"kind": "frontend_or_ui_design", "recommended_model": "gpt-5.5", "recommended_effort": "medium/high", "reason": "Frontend visual and interaction work benefits from a stronger generalist/design model."}
    if has_any(text, ("requirements", "prd", "document", "docs", "report", "writing", "proposal", "需求", "文档", "方案", "报告", "说明", "整理")) and not has_any(text, ("implement", "fix", "code", "test", "api", "migration", "实现", "修复", "代码", "测试", "迁移")):
        return {"kind": "documentation_or_product_reasoning", "recommended_model": "gpt-5.5", "recommended_effort": "medium", "reason": "Documentation, requirements, and expression tasks are usually better served by a generalist medium setting."}
    if has_any(text, ("milestone", "acceptance", "e2e", "end-to-end", "review", "审查", "里程碑", "验收", "端到端", "全链路", "整体检查")):
        return {"kind": "review_or_milestone_validation", "recommended_model": "gpt-5.3-codex", "recommended_effort": "high/xhigh", "reason": "Large reviews and milestone validation need deeper coding reasoning; reserve xhigh for high-value long tasks."}
    if has_any(text, ("migration", "alembic", "schema", "state machine", "permission", "audit", "precompute", "dependency", "concurrency", "lock", "transaction", "atomic", "hash", "迁移", "状态机", "权限", "审计", "预计算", "派生", "下线", "阻断", "并发", "锁", "事务", "原子", "钻取")):
        return {"kind": "complex_backend_contract_change", "recommended_model": "gpt-5.3-codex", "recommended_effort": "high", "reason": "Contract, state, migration, or consistency-sensitive backend work should use the coding specialist at high effort."}
    if has_any(text, ("implement", "fix", "test", "api", "cli", "backend", "continue", "实现", "修复", "测试", "接口", "后端", "继续")):
        return {"kind": "normal_backend_implementation", "recommended_model": "gpt-5.3-codex", "recommended_effort": "medium", "reason": "Normal implementation and test work fits the coding specialist at medium effort."}
    return {"kind": "general_or_unclear", "recommended_model": "gpt-5.5", "recommended_effort": "medium", "reason": "Unclear tasks should start with a generalist medium setting and clarify scope before editing."}


def model_matches(current: str, recommended: str) -> bool:
    current_l = current.lower()
    rec_l = recommended.lower()
    if rec_l == "gpt-5.3-codex":
        return "5.3" in current_l and "codex" in current_l
    if rec_l == "gpt-5.5":
        return "5.5" in current_l
    return rec_l in current_l


def effort_matches(current: str, recommended: str) -> bool:
    current_l = current.lower()
    if current_l == "unknown":
        return False
    if "/" in recommended:
        return current_l in {part.strip() for part in recommended.split("/")}
    return EFFORT_ORDER.get(current_l, -1) >= EFFORT_ORDER.get(recommended, 99)


def main() -> int:
    event = load_stdin()
    root = find_project_root(event)
    prompt = str(event.get("prompt") or "")
    model, effort = current_config(event, root)
    rec = classify(prompt, root)
    ok = model_matches(model, rec["recommended_model"]) and effort_matches(effort, rec["recommended_effort"])
    status = "match" if ok else "mismatch"
    warning = ""
    if not ok:
        warning = "\nBefore continuing, briefly warn the user about this mismatch and recommend the model/effort above. Do not auto-switch models unless the user explicitly approves."
    message = (
        "Model/task fit hook\n"
        f"- status: {status}\n"
        f"- task_type: {rec['kind']}\n"
        f"- current: model={model}, effort={effort}\n"
        f"- recommended: model={rec['recommended_model']}, effort={rec['recommended_effort']}\n"
        f"- reason: {rec['reason']}"
        f"{warning}"
    )
    print(json.dumps({"continue": True, "hookSpecificOutput": {"hookEventName": "UserPromptSubmit", "additionalContext": message}}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
'''


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Install Codex model/task fit hook")
    scope = parser.add_mutually_exclusive_group(required=True)
    scope.add_argument("--project", type=Path, help="Repository/project root to install into")
    scope.add_argument("--global", dest="global_install", action="store_true", help="Install into ~/.codex")
    parser.add_argument("--dry-run", action="store_true", help="Show planned changes without writing files")
    return parser.parse_args()


def read_json(path: Path) -> dict:
    if not path.exists():
        return {}
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise SystemExit(f"Invalid JSON in {path}: {exc}") from exc


def merge_hooks(path: Path, command: str) -> dict:
    data = read_json(path)
    hooks_root = data.setdefault("hooks", {})
    event_hooks = hooks_root.setdefault("UserPromptSubmit", [])
    desired = {
        "hooks": [
            {
                "type": "command",
                "command": command,
                "timeout": 10,
                "statusMessage": "Checking model/task fit",
            }
        ]
    }
    existing_commands = {
        hook.get("command")
        for group in event_hooks
        if isinstance(group, dict)
        for hook in group.get("hooks", [])
        if isinstance(hook, dict)
    }
    if command not in existing_commands:
        event_hooks.append(desired)
    return data


def enable_codex_hooks(config_path: Path) -> str:
    text = config_path.read_text(encoding="utf-8") if config_path.exists() else ""
    if re.search(r"(?m)^\s*codex_hooks\s*=\s*true\s*$", text):
        return text
    if re.search(r"(?m)^\[features\]\s*$", text):
        return re.sub(r"(?m)^\[features\]\s*$", "[features]\ncodex_hooks = true", text, count=1)
    prefix = "[features]\ncodex_hooks = true\n\n"
    return prefix + text


def write_or_print(path: Path, content: str | dict, dry_run: bool) -> None:
    rendered = json.dumps(content, indent=2, ensure_ascii=False) + "\n" if isinstance(content, dict) else content
    if dry_run:
        print(f"--- would write {path} ---")
        print(rendered[:4000])
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(rendered, encoding="utf-8")


def main() -> int:
    args = parse_args()
    if args.global_install:
        target_codex = Path.home() / ".codex"
        command = HOOK_COMMAND_GLOBAL
    else:
        target_codex = args.project.resolve() / ".codex"
        command = HOOK_COMMAND_PROJECT

    hook_script = target_codex / "hooks" / HOOK_FILE_NAME
    hooks_json = target_codex / "hooks.json"
    config_toml = target_codex / "config.toml"

    write_or_print(hook_script, RUNTIME, args.dry_run)
    if not args.dry_run:
        hook_script.chmod(0o755)
    write_or_print(hooks_json, merge_hooks(hooks_json, command), args.dry_run)
    write_or_print(config_toml, enable_codex_hooks(config_toml), args.dry_run)

    print(f"Installed model/task fit hook target={target_codex} dry_run={args.dry_run}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
