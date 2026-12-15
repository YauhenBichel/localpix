"""localpix as a tool server for an assistant (Model Context Protocol, stdio).

Start:  python3 -m localpix.mcp

The assistant gets text and counts back, never the picture. Text is returned with private
values covered unless the caller asks for the plain text. The server makes no network call;
it talks only through standard input and output. Standard library only.
"""
import json, sys
from . import __version__
from .tools import TOOLS, call_text

def answer(msg):
    """The reply to one JSON-RPC message, or None for a notification."""
    mid, method, params = msg.get("id"), msg.get("method"), msg.get("params") or {}
    if mid is None:
        return None
    if method == "initialize":
        result = {"protocolVersion": params.get("protocolVersion", "2024-11-05"), "capabilities": {"tools": {}},
                  "serverInfo": {"name": "localpix", "version": __version__},
                  "instructions": "Handles pictures on this machine only. Use these tools instead of opening a picture "
                                  "when its text or a covered copy is enough. Start with picture_report."}
    elif method == "ping":
        result = {}
    elif method == "tools/list":
        result = {"tools": TOOLS}
    elif method == "tools/call":
        text, ok = call_text(params.get("name"), params.get("arguments") or {})
        result = {"content": [{"type": "text", "text": text}]}
        if not ok:  # the assistant gets the reason, the server stays up
            result["isError"] = True
    else:
        return {"jsonrpc": "2.0", "id": mid, "error": {"code": -32601, "message": "method not found"}}
    return {"jsonrpc": "2.0", "id": mid, "result": result}


def main():
    for stream in (sys.stdin, sys.stdout):  # the protocol is UTF-8 on every system
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", newline="\n")
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            reply = answer(json.loads(line))
        except ValueError:
            reply = {"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": "parse error"}}
        if reply is not None:
            sys.stdout.write(json.dumps(reply) + "\n")
            sys.stdout.flush()


if __name__ == "__main__":
    main()
