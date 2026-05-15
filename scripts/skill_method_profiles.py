#!/usr/bin/env python3
"""Skill method → runtime profile registry.

A ``skill_method`` (e.g. ``noskill``, ``skillsbench_generate``, ``native``)
determines how ``run_eval`` executes each trial:

- ``direct_llm``: host-side LLM call; container only runs ``test.sh``.
  Used by the ``noskill`` baseline.
- ``claude_agent_no_skill``: Claude Code CLI without a pre-staged skill;
  the agent is expected to generate its own skills at runtime.
  Used by ``skillsbench_generate``.
- ``claude_agent_with_skill``: Claude Code CLI with a staged skill package
  mounted at ``/root/.claude/skills``. This is the long-standing default
  used by ``native``, ``evoskill``, ``skill-creator-v1/v1.5/v2``, etc.

Unknown ``skill_method`` names fall back to ``claude_agent_with_skill`` so
that new baselines continue to work without registry changes.
"""

from __future__ import annotations

SKILL_METHOD_PROFILES: dict[str, str] = {
    "noskill": "direct_llm",
    # noskill_claude: Claude Code CLI without pre-staged skill and without
    # SkillsBench "generate skill first" injection. Same runtime harness as
    # skill-assisted methods — used as a fair-comparison baseline.
    "noskill_claude": "claude_agent_no_skill",
    "skillsbench_generate": "claude_agent_no_skill",
}

_DEFAULT_PROFILE = "claude_agent_with_skill"


def get_profile(skill_method: str) -> str:
    """Resolve a ``skill_method`` to its runtime profile name."""
    return SKILL_METHOD_PROFILES.get(skill_method, _DEFAULT_PROFILE)


def runner_for(skill_method: str) -> str:
    """Return the runner backend for a ``skill_method``.

    - ``"noskill"`` → :mod:`noskill_runner`
    - ``"claude"``  → :mod:`claude_runner`
    """
    return "noskill" if get_profile(skill_method) == "direct_llm" else "claude"


def stages_skill(skill_method: str) -> bool:
    """True iff the framework stages a pre-generated skill package."""
    return get_profile(skill_method) == "claude_agent_with_skill"
