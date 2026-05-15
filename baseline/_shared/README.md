# Claude Agent SDK + Anthropic Proxy Architecture

## Overview

skill-creator v1/v1.5/v2 use the **claude-agent-sdk** to run a full Claude Code agent session programmatically. Since claude-agent-sdk only speaks the Anthropic API format, a lightweight **Anthropic-to-OpenAI proxy** translates requests so any OpenAI-compatible model (e.g. gpt-5.2) can serve as the backend.

```
generate_skill.py
    │
    └─► sdk_runner.run_skill_creator_agent()
            │
            ├─► ensure_proxy_running()     # starts anthropic_proxy.py on port 4000
            │
            ├─► create temp workspace:
            │     .claude/skills/skill-creator/   ← skill guide (v1, v1.5, or v2)
            │     instruction.md                  ← task description
            │     context.md                      ← reference documentation
            │     output/                         ← agent writes final output here
            │     iterations/                     ← v2: intermediate drafts + eval results
            │
            └─► claude_agent_sdk.query()
                    │
                    ├─► Claude CLI binary (subprocess)
                    │       ANTHROPIC_BASE_URL=http://127.0.0.1:4000
                    │       │
                    │       ├─► loads .claude/skills/skill-creator/SKILL.md
                    │       ├─► uses tools: Skill, Read, Write, Bash
                    │       └─► sends Anthropic API requests to proxy
                    │
                    └─► anthropic_proxy.py (port 4000)
                            │
                            ├─► Anthropic /v1/messages → OpenAI /v1/chat/completions
                            ├─► stream=False (forced)
                            ├─► _clean_tool_args() removes empty params
                            └─► forwards to BACKEND_URL (e.g. gpt-5.2 endpoint)
```

## Components

### 1. `sdk_runner.py` — Agent Orchestrator

**Core function:** `run_skill_creator_agent()`

- Creates an isolated temp workspace for each task
- Copies the skill-creator guide (SKILL.md + references/ + scripts/) into `.claude/skills/`
- Writes instruction.md and context.md
- Launches Claude Code agent via `claude_agent_sdk.query()`
- Collects all files from `output/` directory after agent finishes

**Version-specific behavior:**
- v1/v1.5: Single-shot prompt (`_build_default_prompt`), 20 turns max
- v2: Eval-refine loop prompt (`_build_v2_eval_loop_prompt`), 45 turns max. Agent iterates: draft → self-evaluate → refine → repeat (up to 3 iterations)

**Workspace symlinks (v2):**
For v2, `scripts/`, `references/`, `agents/`, and `eval-viewer/` are symlinked from `.claude/skills/skill-creator/` into the workspace root. This allows the agent to run `python -m scripts.run_loop` or `python -m scripts.package_skill` directly from cwd, matching the commands documented in the SKILL.md guide.

**Key parameters passed to claude-agent-sdk:**
```python
ClaudeAgentOptions(
    cwd=workspace_path,
    cli_path="claude",                           # Claude CLI binary
    setting_sources=["project"],                  # only load project-level skills
    allowed_tools=["Skill", "Read", "Write", "Bash"],
    permission_mode="acceptEdits",               # auto-accept file operations
    max_turns=20,                                # 45 for v2
    env={
        "ANTHROPIC_BASE_URL": "http://127.0.0.1:4000",
        "ANTHROPIC_API_KEY": "dummy-for-proxy",
    },
)
```

### 2. `anthropic_proxy.py` — API Format Translator

A minimal HTTP server on port 4000. No external dependencies — uses only Python stdlib.

**Request flow:**
1. Claude CLI sends POST to `http://127.0.0.1:4000/v1/messages` (Anthropic format)
2. Proxy converts to OpenAI `/v1/chat/completions` format
3. Forwards to `BACKEND_URL` with `BACKEND_KEY` auth
4. Converts OpenAI response back to Anthropic format
5. Returns to Claude CLI

**Key translations:**

| Anthropic | OpenAI |
|-----------|--------|
| `system` (str or list) | `messages[0].role="system"` |
| `content[].type="tool_use"` | `message.tool_calls[].function` |
| `content[].type="tool_result"` | `messages[].role="tool"` |
| `tools[].input_schema` | `tools[].function.parameters` |
| `stop_reason="tool_use"` | `finish_reason="tool_calls"` |
| `stop_reason="end_turn"` | `finish_reason="stop"` |

**Compatibility fixes:**
- `stream=False` forced — claude-agent-sdk defaults to streaming which the proxy doesn't support
- `_clean_tool_args()` strips empty string and None values from tool arguments (gpt-5.2 sends `pages: ""` which Claude Code's Read tool rejects)
- `?beta=true` query parameter stripped (Claude CLI appends this)

### 3. API Configuration

Priority order (higher wins):
1. Environment variables: `REPO2SKILL_API_KEY`, `REPO2SKILL_BASE_URL`, `REPO2SKILL_MODEL`
2. `API_Key.py` at repo root (copy from `API_Key.py.example`)

These configure what model the proxy forwards to. Default: `deepseek-v3.1`.

## Three Versions Compared

| | v1 | v1.5 | v2 |
|--|----|----|-----|
| Skill guide | 356 lines | 357 lines | 485 lines |
| Prompt strategy | Single-shot | Single-shot | Eval-refine loop (3 iterations) |
| max_turns | 20 | 20 | 45 |
| Unique feature | Basic skill creation | +compatibility field | +agents/, +eval scripts, +iterative refinement |

## Running

```bash
# Generate skills for all 36 CLBench tasks
python baseline/skill-creator-v1/generate_skill.py --source domain_knowledge_doc --all --config config/runtime.yaml

# Generate for a specific task
python baseline/skill-creator-v2/generate_skill.py --source domain_knowledge_doc --task-id lockdate_compliance_gate_001

# Dry run
python baseline/skill-creator-v1.5/generate_skill.py --source domain_knowledge_doc --all --dry-run
```

## Known Limitations

1. **No streaming**: Proxy forces `stream=False`. Each tool call round-trip is synchronous.
2. **Single-thread proxy**: `HTTPServer` handles one request at a time. Not an issue since each agent session is sequential.
3. **Tool argument cleaning**: `_clean_tool_args` removes all empty strings, which could theoretically strip intentional empty values (not observed in practice).
4. **No retry on API errors**: A transient network failure fails the entire task.
5. **gpt-5.2 path guessing**: The model sometimes invents file paths. Prompt includes absolute paths to mitigate.

## Abandoned Alternatives

| Approach | Why abandoned |
|----------|--------------|
| **Claude Code Router (CCR)** | Hardcoded `codewhisperer-primary` provider in `dist/cli.js`, couldn't override via config |
| **LiteLLM proxy** | `/v1/messages` endpoint returned 404 despite model being loaded (`/chat/completions` worked but not Anthropic format) |
| **Direct OpenAI SDK** | claude-agent-sdk requires Anthropic API format; can't bypass |
