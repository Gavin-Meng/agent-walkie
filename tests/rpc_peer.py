"""Subprocess fixture for failures and ordering at the NDJSON boundary."""
import json
import sys


def emit(value):
    print(json.dumps(value), flush=True)


behavior = sys.argv[1]
thread_id = "persisted-thread-a"
row = {"id": thread_id, "cwd": "/project", "updatedAt": 10, "name": "Parser", "status": {"type": "notLoaded"}}
turn = {"id": "turn-a", "status": "inProgress"}
initialized = False
for line in sys.stdin:
    message = json.loads(line)
    method = message.get("method")
    params = message.get("params", {})
    if method == "initialized":
        initialized = True
        continue
    if method == "initialize":
        result = {"userAgent": "fixture/0"}
    else:
        assert initialized
        if method == "thread/list":
            assert params["cwd"] == "/project"
            if behavior == "disconnect":
                break
            if params.get("cursor") == "next":
                result = {"data": [dict(row, id="persisted-thread-b")], "nextCursor": None}
            else:
                result = {"data": [row], "nextCursor": "next"}
        elif method == "thread/read":
            result = {"thread": dict(row, updatedAt=11) if behavior == "changed" else row}
        elif method == "thread/resume":
            assert params == {"threadId": thread_id, "excludeTurns": True}
            result = {"thread": dict(row, status={"type": "idle"})}
        elif method == "turn/start":
            assert behavior != "changed"
            assert set(params) == {"threadId", "input", "clientUserMessageId"}
            emit({"method": "turn/started", "params": {"turn": turn, "threadId": thread_id}})
            if behavior == "lost_ack":
                break
            finished = {"method": "turn/completed", "params": {"turn": dict(turn, status="completed"), "threadId": thread_id}}
            if behavior == "approval":
                emit({"id": "approval-27", "method": "item/commandExecution/requestApproval",
                      "params": {"threadId": thread_id, "turnId": turn["id"]}})
            else:
                emit(finished)
                emit(finished)
            result = {"turn": turn}
        else:
            raise RuntimeError(f"unexpected RPC {method}")
    emit({"id": message["id"], "result": result})
