"""Anthropic API proxy that translates to OpenAI-compatible format.

Accepts requests on /v1/messages (Anthropic format) and translates them to
/v1/chat/completions (OpenAI format), forwarding to the configured backend.

Handles tool_use/tool_result message translation and cleans up tool call
parameters to ensure compatibility (e.g. removing empty string values that
Claude Code tools reject).

Usage:
    BACKEND_URL=http://your-api/v1 BACKEND_KEY=sk-xxx python anthropic_proxy.py
"""

import json
import os
import sys
import time
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.request import Request
from urllib.error import HTTPError

# Bypass system HTTP proxy for outbound API calls — the local proxy (e.g.
# Clash on :17890) drops connections intermittently under concurrent load.
# However, for external endpoints (e.g. OpenRouter) we DO need the proxy.
def _resolve_env(primary: str, *fallbacks: str, default: str = "") -> str:
    val = os.environ.get(primary, "")
    if val:
        return val
    for fb in fallbacks:
        val = os.environ.get(fb, "")
        if val:
            return val
    return default

_BACKEND_URL = _resolve_env("BACKEND_URL", "CCR_API_BASE_URL")
if _BACKEND_URL.endswith("/chat/completions"):
    _BACKEND_URL = _BACKEND_URL.rsplit("/chat/completions", 1)[0]
def _urlopen(req, **kwargs):
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    return opener.open(req, **kwargs)

BACKEND_URL = _resolve_env("BACKEND_URL", "CCR_API_BASE_URL",
                           default="http://public2share.a.pinggy.link/v1")
if BACKEND_URL.endswith("/chat/completions"):
    BACKEND_URL = BACKEND_URL.rsplit("/chat/completions", 1)[0]
BACKEND_KEY = _resolve_env("BACKEND_KEY", "CCR_API_KEY")
BACKEND_MODEL = _resolve_env("BACKEND_MODEL", "CCR_MODEL", default="gpt-5.2")
BACKEND_API_VERSION = os.environ.get("BACKEND_API_VERSION", "")
PORT = int(os.environ.get("PROXY_PORT", "4000"))

RETRYABLE_CODES = {403, 429, 500, 502, 503, 529}
MAX_RETRIES = int(os.environ.get("PROXY_MAX_RETRIES", "5"))


def _clean_tool_args(args: dict) -> dict:
    """Remove empty string and None values from tool call arguments.

    Many OpenAI-compatible models pass empty strings for optional parameters
    (e.g. pages: "") which Claude Code tools reject. This strips them out.
    """
    cleaned = {}
    for k, v in args.items():
        if v is None:
            continue
        if isinstance(v, str) and v.strip() == "":
            continue
        if isinstance(v, dict):
            v = _clean_tool_args(v)
            if not v:
                continue
        cleaned[k] = v
    return cleaned


def _convert_anthropic_message(msg: dict) -> list[dict]:
    """Convert a single Anthropic message to one or more OpenAI messages.

    Handles text, tool_use, and tool_result content blocks.
    """
    role = msg.get("role", "user")
    content = msg.get("content", "")

    if isinstance(content, str):
        return [{"role": role, "content": content}]

    if not isinstance(content, list):
        return [{"role": role, "content": str(content)}]

    text_parts = []
    tool_calls = []
    tool_results = []

    for block in content:
        btype = block.get("type", "")
        if btype == "text":
            text_parts.append(block.get("text", ""))
        elif btype == "tool_use":
            tool_calls.append({
                "id": block.get("id", ""),
                "type": "function",
                "function": {
                    "name": block.get("name", ""),
                    "arguments": json.dumps(block.get("input", {})),
                },
            })
        elif btype == "tool_result":
            result_content = block.get("content", "")
            if isinstance(result_content, list):
                result_content = "\n".join(
                    b.get("text", "") for b in result_content if b.get("type") == "text"
                )
            tool_results.append({
                "role": "tool",
                "tool_call_id": block.get("tool_use_id", ""),
                "content": str(result_content),
            })

    result_msgs = []

    if role == "assistant" and tool_calls:
        m = {"role": "assistant", "tool_calls": tool_calls}
        if text_parts:
            m["content"] = "\n".join(text_parts)
        m["reasoning_content"] = "\n".join(text_parts) if text_parts else " "
        result_msgs.append(m)
    elif tool_results:
        result_msgs.extend(tool_results)
    elif text_parts:
        result_msgs.append({"role": role, "content": "\n".join(text_parts)})
    else:
        result_msgs.append({"role": role, "content": ""})

    return result_msgs


def anthropic_to_openai(body: dict) -> dict:
    """Convert Anthropic /v1/messages request to OpenAI /chat/completions."""
    messages = []

    system = body.get("system")
    if system:
        if isinstance(system, str):
            messages.append({"role": "system", "content": system})
        elif isinstance(system, list):
            text = " ".join(
                b.get("text", "") for b in system if b.get("type") == "text"
            )
            if text:
                messages.append({"role": "system", "content": text})

    for msg in body.get("messages", []):
        messages.extend(_convert_anthropic_message(msg))

    result: dict = {"model": BACKEND_MODEL, "messages": messages}

    if "temperature" in body:
        result["temperature"] = body["temperature"]

    has_tools = bool(body.get("tools"))
    ofmt = body.get("output_format")
    if not isinstance(ofmt, dict):
        oc = body.get("output_config")
        if isinstance(oc, dict) and isinstance(oc.get("format"), dict):
            ofmt = oc["format"]
    if isinstance(ofmt, dict) and not has_tools:
        otype = ofmt.get("type")
        if otype == "json_schema":
            schema = ofmt.get("schema") or ofmt.get("json_schema", {}).get("schema")
            if schema:
                result["response_format"] = {
                    "type": "json_schema",
                    "json_schema": {
                        "name": ofmt.get("name", "response"),
                        "schema": schema,
                        "strict": False,
                    },
                }
        elif otype == "json_object":
            result["response_format"] = {"type": "json_object"}

    # GPT-5 reasoning models: need reasoning_effort + larger max_tokens
    if "gpt-5" in BACKEND_MODEL or "o1" in BACKEND_MODEL or "o3" in BACKEND_MODEL:
        result["reasoning_effort"] = "low"
        tokens = body.get("max_tokens", 0)
        result["max_completion_tokens"] = max(int(tokens or 0), 16384)
    else:
        if "max_tokens" in body:
            result["max_tokens"] = body["max_tokens"]

    tools = body.get("tools")
    if tools:
        openai_tools = []
        for t in tools:
            openai_tools.append({
                "type": "function",
                "function": {
                    "name": t.get("name", ""),
                    "description": t.get("description", ""),
                    "parameters": t.get("input_schema", {}),
                },
            })
        result["tools"] = openai_tools

    return result


def openai_to_anthropic(body: dict, model: str) -> dict:
    """Convert OpenAI /chat/completions response to Anthropic /v1/messages."""
    choice = body.get("choices", [{}])[0]
    msg = choice.get("message", {})
    content_blocks = []

    text = msg.get("content") or msg.get("reasoning_content") or ""
    if text:
        content_blocks.append({"type": "text", "text": text})

    for tc in msg.get("tool_calls", []) or []:
        fn = tc.get("function", {})
        try:
            args = json.loads(fn.get("arguments", "{}"))
        except json.JSONDecodeError:
            args = {}
        args = _clean_tool_args(args)
        content_blocks.append({
            "type": "tool_use",
            "id": tc.get("id", "toolu_proxy"),
            "name": fn.get("name", ""),
            "input": args,
        })

    fr = choice.get("finish_reason", "stop")
    stop_reason = "end_turn"
    if fr == "tool_calls":
        stop_reason = "tool_use"
    elif fr == "length":
        stop_reason = "max_tokens"

    usage = body.get("usage", {})
    return {
        "id": body.get("id", "msg_proxy"),
        "type": "message",
        "role": "assistant",
        "model": model,
        "content": content_blocks,
        "stop_reason": stop_reason,
        "stop_sequence": None,
        "usage": {
            "input_tokens": usage.get("prompt_tokens", 0),
            "output_tokens": usage.get("completion_tokens", 0),
        },
    }


class ProxyHandler(BaseHTTPRequestHandler):
    def do_HEAD(self):
        self.send_response(200)
        self.end_headers()

    def do_POST(self):
        path = self.path.split("?")[0]
        if path not in ("/v1/messages",):
            self.send_error(404)
            return

        length = int(self.headers.get("Content-Length", 0))
        raw = self.rfile.read(length)
        body = json.loads(raw)
        model_requested = body.get("model", "claude-sonnet-4-20250514")

        body["stream"] = False
        openai_body = anthropic_to_openai(body)
        openai_json = json.dumps(openai_body).encode()

        chat_url = f"{BACKEND_URL}/chat/completions"
        if BACKEND_API_VERSION:
            chat_url += f"?api-version={BACKEND_API_VERSION}"

        resp_body = None
        last_err = None
        for attempt in range(MAX_RETRIES + 1):
            try:
                retry_req = Request(
                    chat_url,
                    data=openai_json,
                    headers={
                        "Content-Type": "application/json",
                        "Authorization": f"Bearer {BACKEND_KEY}",
                    },
                    method="POST",
                )
                with _urlopen(retry_req, timeout=120) as resp:
                    resp_body = json.loads(resp.read())
                break
            except HTTPError as e:
                last_err = (e.code, e.read().decode())
                sys.stderr.write(f"[proxy] backend {e.code} body: {last_err[1][:500]}\n")
                if e.code not in RETRYABLE_CODES or attempt == MAX_RETRIES:
                    break
                wait = min(2 ** attempt * 2, 60)
                sys.stderr.write(f"[proxy] backend {e.code}, retry {attempt+1}/{MAX_RETRIES} in {wait}s | {last_err[1][:120]}\n")
                time.sleep(wait)
            except (OSError, Exception) as e:
                last_err = (502, str(e))
                if attempt == MAX_RETRIES:
                    break
                wait = min(2 ** attempt * 2, 60)
                sys.stderr.write(f"[proxy] connection error: {e}, retry {attempt+1}/{MAX_RETRIES} in {wait}s\n")
                time.sleep(wait)

        if resp_body is None:
            code, err = last_err or (500, "unknown error")
            # Convert 403/429 to 529 so Claude CLI uses its own retry
            # instead of treating 403 as auth failure or double-retrying 429
            if code in (403, 429):
                code = 529
            self.send_response(code)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(
                json.dumps({"error": {"type": "api_error", "message": err}}).encode()
            )
            return

        anthropic_resp = openai_to_anthropic(resp_body, BACKEND_MODEL)

        # Log per-request usage with timestamp for out-of-band consumers
        # (e.g. skillseekers which runs `claude` CLI as subprocess and thus
        # bypasses Python-level interception).
        usage_log = os.environ.get("PROXY_USAGE_LOG")
        if usage_log:
            import time as _time
            u = resp_body.get("usage", {}) or {}
            entry = {
                "ts": _time.time(),
                "prompt_tokens": int(u.get("prompt_tokens", 0) or 0),
                "completion_tokens": int(u.get("completion_tokens", 0) or 0),
                "total_tokens": int(u.get("total_tokens", 0) or 0),
            }
            try:
                with open(usage_log, "a", encoding="utf-8") as _f:
                    _f.write(json.dumps(entry) + "\n")
            except OSError:
                pass

        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(json.dumps(anthropic_resp).encode())

    def do_GET(self):
        path = self.path.split("?")[0]
        if path == "/health":
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(b'{"status":"ok"}')
        elif path in ("/v1/models", "/v1/models/"):
            # Return a fake model list so Claude CLI model validation passes.
            # Always include BACKEND_MODEL so operators using non-claude model
            # names (e.g. "glm-5") don't get rejected by the CLI's model check.
            known = [
                {"id": "claude-sonnet-4-5-20250514", "object": "model", "created": 1700000000},
                {"id": "claude-sonnet-4-6", "object": "model", "created": 1700000000},
                {"id": "claude-haiku-4-5-20251001", "object": "model", "created": 1700000000},
            ]
            if not any(m["id"] == BACKEND_MODEL for m in known):
                known.insert(0, {"id": BACKEND_MODEL, "object": "model", "created": 1700000000})
            models = {"data": known, "object": "list"}
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(json.dumps(models).encode())
        else:
            # For any unknown GET, return 200 to avoid Claude CLI init failures
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(b'{}')

    def log_message(self, fmt, *args):
        sys.stderr.write(f"[proxy] {fmt % args}\n")
        sys.stderr.write(f"[PROXY] {fmt % args}\n")


class _ThreadedHTTPServer(ThreadingHTTPServer):
    """Threaded HTTP server so concurrent agents don't block each other."""
    daemon_threads = True
    request_queue_size = 64
    allow_reuse_address = True


def main():
    server = _ThreadedHTTPServer(("127.0.0.1", PORT), ProxyHandler)
    print(f"Anthropic proxy on http://127.0.0.1:{PORT}")
    print(f"Backend: {BACKEND_URL} model={BACKEND_MODEL}")
    server.serve_forever()


if __name__ == "__main__":
    main()
