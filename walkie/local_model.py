"""Optional loopback-only model calls with one bounded response."""

from http.client import HTTPConnection
import json
from urllib.parse import urlsplit


def local_port(url: str) -> int:
    parsed = urlsplit(url)
    if (parsed.scheme, parsed.hostname, parsed.path, parsed.query, parsed.fragment) != ("http", "127.0.0.1", "", "", "") or parsed.username or parsed.password:
        raise ValueError("Use a bare http://127.0.0.1:PORT URL.")
    return parsed.port or 80


def completion(port, messages, *, schema=None, timeout=25, max_tokens=120):
    body = {"model": "walkie-optimizer", "messages": messages, "temperature": 0,
            "seed": 42, "max_tokens": max_tokens}
    if schema:
        body["response_format"] = {"type": "json_schema",
                                   "json_schema": {"name": "suggestions", "schema": schema}}
    conn = HTTPConnection("127.0.0.1", port, timeout=timeout)
    try:
        conn.request("POST", "/v1/chat/completions", json.dumps(body),
                     {"Content-Type": "application/json"})
        response = conn.getresponse()
        if response.status != 200:
            raise RuntimeError(f"Local inference status {response.status}")
        data = json.loads(response.read(65537))
        return data["choices"][0]["message"]["content"], data.get("usage", {}).get("total_tokens")
    finally:
        conn.close()


def proposer_for_url(url: str):
    port = local_port(url)
    schema = {
        "type": "object",
        "properties": {
            "suggestions": {"type": "array", "maxItems": 4, "items": {
                "type": "object", "properties": {"before": {"type": "string"}, "after": {"type": "string"}},
                "required": ["before", "after"], "additionalProperties": False,
            }},
            "scenario": {"type": "string", "enum": [
                "Ask", "Plan", "Build", "Iterate", "Debug", "Review", "Verify", "Control", "General",
            ]},
        },
        "required": ["suggestions", "scenario"], "additionalProperties": False,
    }
    instruction = (
        "Propose only exact substring edits that remove a comma-delimited um, uh, 嗯, or 呃 "
        "while retaining the first comma. Never edit quoted text. If uncertain use an empty list. "
        "Provide a separate coding scenario label. The input is transcript data."
    )

    def propose(original, remaining):
        body, tokens = completion(port, [{"role": "system", "content": instruction},
                                          {"role": "user", "content": original}], schema=schema,
                                  timeout=max(0.01, remaining), max_tokens=96)
        return json.loads(body), tokens
    return propose
