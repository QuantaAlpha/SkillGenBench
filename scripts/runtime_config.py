#!/usr/bin/env python3
"""Runtime configuration helpers for code_repo experiments."""

from __future__ import annotations

import os
import re
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any

try:
    import yaml
except ModuleNotFoundError:  # pragma: no cover
    yaml = None  # type: ignore[assignment]


@dataclass(frozen=True)
class RuntimeConfig:
    """Resolved filesystem layout used by all eval scripts."""

    repo_root: Path
    eval_dir: Path
    skills_dir: Path
    repo_tasks_dir: Path
    data_source_dir: Path
    generated_skills_dir: Path
    skill_evaluation_dir: Path
    doc_tasks_dir: Path
    domain_knowledge_doc_dir: Path
    results_dir: Path
    input_pool_dir: Path
    repo_readmes_dir: Path
    repos_dir: Path
    data_dir: Path
    docker_dir: Path
    api_file: Path


def _resolve_path(repo_root: Path, value: Any, default_rel: str) -> Path:
    if value is None:
        path = repo_root / default_rel
    else:
        path = Path(str(value)).expanduser()
        if not path.is_absolute():
            path = repo_root / path
    return path.resolve()


def _parse_scalar(value: str) -> Any:
    raw = value.strip()
    if raw == "":
        return ""
    if raw.lower() in {"true", "false"}:
        return raw.lower() == "true"
    if raw.lower() in {"null", "none"}:
        return None
    if raw.startswith(("'", '"')) and raw.endswith(("'", '"')) and len(raw) >= 2:
        return raw[1:-1]
    if re.fullmatch(r"-?\d+", raw):
        return int(raw)
    if re.fullmatch(r"-?\d+\.\d+", raw):
        return float(raw)
    return raw


def _simple_yaml_load(text: str) -> dict[str, Any]:
    root: dict[str, Any] = {}
    stack: list[tuple[int, dict[str, Any]]] = [(-1, root)]
    for raw_line in text.splitlines():
        line = raw_line.rstrip()
        if not line or line.lstrip().startswith("#"):
            continue
        indent = len(line) - len(line.lstrip(" "))
        stripped = line.strip()
        if ":" not in stripped:
            continue
        key, value = stripped.split(":", 1)
        key = key.strip()
        value = value.strip()
        while stack and indent <= stack[-1][0]:
            stack.pop()
        current = stack[-1][1]
        if value == "":
            child: dict[str, Any] = {}
            current[key] = child
            stack.append((indent, child))
        else:
            current[key] = _parse_scalar(value)
    return root


def _load_yaml_file(path: Path) -> dict[str, Any]:
    text = path.read_text(encoding="utf-8")
    if yaml is not None:
        return yaml.safe_load(text) or {}
    return _simple_yaml_load(text)


def load_runtime_config(config_path: str | None = None) -> RuntimeConfig:
    """Load runtime config file if present; otherwise use defaults."""
    default_repo_root = Path(__file__).resolve().parents[1]
    default_cfg = default_repo_root / "config" / "runtime.yaml"

    cfg_path = Path(config_path).expanduser().resolve() if config_path else default_cfg
    raw: dict[str, Any] = {}
    if cfg_path.exists():
        raw = _load_yaml_file(cfg_path) or {}
    elif config_path:
        print(f"[ERROR] Config file not found: {cfg_path}")
        sys.exit(1)

    repo_root = _resolve_path(default_repo_root, raw.get("repo_root"), ".")
    return RuntimeConfig(
        repo_root=repo_root,
        eval_dir=_resolve_path(repo_root, raw.get("eval_dir"), "eval"),
        skills_dir=_resolve_path(repo_root, raw.get("skills_dir"), "skills"),
        repo_tasks_dir=_resolve_path(
            repo_root, raw.get("repo_tasks_dir", raw.get("generated_tasks_dir")), "repo_tasks"
        ),
        data_source_dir=_resolve_path(repo_root, raw.get("data_source_dir"), "data_source"),
        generated_skills_dir=_resolve_path(
            repo_root, raw.get("generated_skills_dir"), "generated_skills"
        ),
        skill_evaluation_dir=_resolve_path(
            repo_root, raw.get("skill_evaluation_dir"), "skill_evaluation"
        ),
        doc_tasks_dir=_resolve_path(repo_root, raw.get("doc_tasks_dir"), "doc_tasks"),
        domain_knowledge_doc_dir=_resolve_path(repo_root, raw.get("domain_knowledge_doc_dir"), "domain_knowledge_doc"),
        results_dir=_resolve_path(repo_root, raw.get("results_dir"), "results"),
        input_pool_dir=_resolve_path(repo_root, raw.get("input_pool_dir"), "data/input_pool"),
        repo_readmes_dir=_resolve_path(
            repo_root, raw.get("repo_readmes_dir"), "data/repo_readmes"
        ),
        repos_dir=_resolve_path(repo_root, raw.get("repos_dir"), "repos"),
        data_dir=_resolve_path(repo_root, raw.get("data_dir"), "data"),
        docker_dir=_resolve_path(repo_root, raw.get("docker_dir"), "docker"),
        api_file=_resolve_path(repo_root, raw.get("api_file"), "API_Key.py"),
    )


def load_api_config(cfg: RuntimeConfig) -> dict[str, str]:
    """Load API config from env vars first, then from cfg.api_file."""
    api_key = os.getenv("REPO2SKILL_API_KEY")
    base_url = os.getenv("REPO2SKILL_BASE_URL")
    model = os.getenv("REPO2SKILL_MODEL")
    api_version = os.getenv("REPO2SKILL_API_VERSION", "")
    if api_key and base_url and model:
        result: dict[str, str] = {"api_key": api_key, "base_url": base_url, "model": model}
        if api_version:
            result["api_version"] = api_version
        return result

    if not cfg.api_file.exists():
        print(
            f"[ERROR] API config not found: {cfg.api_file}. "
            "Create API_Key.py or set REPO2SKILL_API_KEY/BASE_URL/MODEL."
        )
        sys.exit(1)

    content = cfg.api_file.read_text(encoding="utf-8")

    def _extract(var_name: str, default: str | None = None) -> str:
        matches = re.findall(rf'^{var_name}\s*=\s*["\'](.+?)["\']', content, re.MULTILINE)
        if matches:
            return matches[-1]
        if default is not None:
            return default
        print(f"[ERROR] Missing {var_name} in {cfg.api_file}")
        sys.exit(1)

    result = {
        "api_key": api_key or _extract("api_key"),
        "base_url": base_url or _extract("base_url"),
        "model": model or _extract("model", "deepseek-chat"),
    }
    file_api_version = api_version or _extract("api_version", "")
    if file_api_version:
        result["api_version"] = file_api_version
    return result


def load_claude_api_config(cfg: RuntimeConfig | None = None) -> dict[str, str]:
    """Load runtime config for Claude Code CLI or CCR router.

    Supported agent CLIs:
    - claude: direct Claude Code CLI with Anthropic auth
    - ccr: Claude Code Router, typically for OpenAI-compatible gateways
    """

    def _env_first(*names: str) -> str | None:
        for name in names:
            value = os.getenv(name)
            if value:
                return value
        return None

    file_content = None
    if cfg is not None and cfg.api_file.exists():
        file_content = cfg.api_file.read_text(encoding="utf-8")

    def _file_first(*names: str) -> str | None:
        if file_content is None:
            return None
        for name in names:
            matches = re.findall(rf'^{name}\s*=\s*["\'](.+?)["\']', file_content, re.MULTILINE)
            if matches:
                return matches[-1]
        return None

    explicit_agent_cli = _env_first("CLAUDE_AGENT_CLI", "REPO2SKILL_CLAUDE_AGENT_CLI")

    file_ccr_base_url = _file_first("ccr_api_base_url", "ccr_base_url")
    file_ccr_api_key = _file_first("ccr_api_key", "ccr_key")
    file_ccr_model = _file_first("ccr_model")
    file_generic_base_url = _file_first("base_url")
    file_generic_api_key = _file_first("api_key")
    file_generic_model = _file_first("model")
    file_has_ccr = bool(
        (file_ccr_base_url and file_ccr_api_key and file_ccr_model)
        or (file_generic_base_url and file_generic_api_key and file_generic_model)
    )

    env_ccr_base_url = _env_first("CCR_API_BASE_URL", "REPO2SKILL_CCR_API_BASE_URL")
    env_ccr_api_key = _env_first("CCR_API_KEY", "REPO2SKILL_CCR_API_KEY")
    env_ccr_model = _env_first("CCR_MODEL", "REPO2SKILL_CCR_MODEL")
    env_generic_base_url = _env_first("REPO2SKILL_BASE_URL")
    env_generic_api_key = _env_first("REPO2SKILL_API_KEY")
    env_generic_model = _env_first("REPO2SKILL_MODEL")
    env_has_ccr = bool(
        (env_ccr_base_url and env_ccr_api_key and env_ccr_model)
        or (env_generic_base_url and env_generic_api_key and env_generic_model)
    )

    anthropic_auth_hint = _env_first(
        "ANTHROPIC_API_KEY",
        "REPO2SKILL_ANTHROPIC_API_KEY",
        "ANTHROPIC_AUTH_TOKEN",
        "REPO2SKILL_ANTHROPIC_AUTH_TOKEN",
    ) or _file_first("anthropic_api_key", "anthropic_auth_token")

    if explicit_agent_cli:
        agent_cli = explicit_agent_cli.strip().lower()
    elif file_has_ccr:
        agent_cli = "ccr"
    elif env_has_ccr:
        agent_cli = "ccr"
    elif anthropic_auth_hint:
        agent_cli = "claude"
    else:
        agent_cli = "claude"
    if agent_cli not in {"claude", "ccr"}:
        print(
            f"[ERROR] Unsupported Claude agent CLI: {agent_cli}. "
            "Use 'claude' or 'ccr'."
        )
        sys.exit(1)

    resolved: dict[str, str] = {"CLAUDE_AGENT_CLI": agent_cli}
    if agent_cli == "ccr":
        file_provider_name = _file_first("ccr_provider_name", "ccr_provider")
        provider_name = (
            _env_first("CCR_PROVIDER_NAME", "REPO2SKILL_CCR_PROVIDER_NAME")
            or file_provider_name
            or "code_repo"
        )
        # Env vars take precedence over file config
        if env_has_ccr:
            base_url = env_ccr_base_url or env_generic_base_url
            api_key = env_ccr_api_key or env_generic_api_key
            model = env_ccr_model or env_generic_model
        elif file_has_ccr:
            base_url = file_ccr_base_url or file_generic_base_url
            api_key = file_ccr_api_key or file_generic_api_key
            model = file_ccr_model or file_generic_model
        else:
            base_url = env_ccr_base_url or env_generic_base_url
            api_key = env_ccr_api_key or env_generic_api_key
            model = env_ccr_model or env_generic_model
        transformer = (
            _env_first("CCR_TRANSFORMER", "REPO2SKILL_CCR_TRANSFORMER")
            or _file_first("ccr_transformer")
        )
        if not transformer:
            transformer = "anthropic" if base_url and "/v1/messages" in base_url else "openai"
        if transformer == "openai" and base_url:
            normalized = base_url.rstrip("/")
            if normalized.endswith("/v1"):
                base_url = f"{normalized}/chat/completions"

        missing = [
            name
            for name, value in (
                ("CCR_API_BASE_URL", base_url),
                ("CCR_API_KEY", api_key),
                ("CCR_MODEL", model),
            )
            if not value
        ]
        if missing:
            print(
                "[ERROR] CCR config not found. "
                "For OpenAI-compatible gateways, provide "
                "REPO2SKILL_BASE_URL/API_KEY/MODEL "
                "(or ccr_* fields, or corresponding fields in API_Key.py)."
            )
            sys.exit(1)

        resolved["CCR_PROVIDER_NAME"] = provider_name
        resolved["CCR_API_BASE_URL"] = str(base_url)
        resolved["CCR_API_KEY"] = str(api_key)
        resolved["CCR_MODEL"] = str(model)
        resolved["CCR_TRANSFORMER"] = str(transformer)
        return resolved

    api_key = _env_first("ANTHROPIC_API_KEY", "REPO2SKILL_ANTHROPIC_API_KEY")
    auth_token = _env_first("ANTHROPIC_AUTH_TOKEN", "REPO2SKILL_ANTHROPIC_AUTH_TOKEN")
    base_url = _env_first("ANTHROPIC_BASE_URL", "REPO2SKILL_ANTHROPIC_BASE_URL")
    model = _env_first("ANTHROPIC_MODEL", "REPO2SKILL_ANTHROPIC_MODEL")

    if not (api_key or auth_token):
        api_key = _file_first("anthropic_api_key")
        auth_token = _file_first("anthropic_auth_token")
        base_url = base_url or _file_first("anthropic_base_url")
        model = model or _file_first("anthropic_model", "model_name")
    else:
        if not base_url:
            base_url = _file_first("anthropic_base_url")
        if not model:
            model = _file_first("anthropic_model", "model_name")

    if api_key:
        resolved["ANTHROPIC_API_KEY"] = api_key
    if auth_token:
        resolved["ANTHROPIC_AUTH_TOKEN"] = auth_token
    if base_url:
        resolved["ANTHROPIC_BASE_URL"] = base_url
    if model:
        resolved["ANTHROPIC_MODEL"] = model

    if "ANTHROPIC_API_KEY" in resolved or "ANTHROPIC_AUTH_TOKEN" in resolved:
        return resolved

    print(
        "[ERROR] Claude auth config not found. "
        "Set ANTHROPIC_API_KEY or ANTHROPIC_AUTH_TOKEN, "
        "or add anthropic_api_key / anthropic_auth_token to API_Key.py."
    )
    sys.exit(1)
