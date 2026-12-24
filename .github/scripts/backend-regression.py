#!/usr/bin/env python3
"""Static regression checks for VirtualPhone's Node/WebSocket backend."""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "backend/server.js"

def require(source, fragment, message):
    if fragment not in source:
        raise AssertionError(message)

def main():
    source = SOURCE.read_text(encoding="utf-8")
    checks = [
        ("maxPayload: 64 * 1024", "WebSocket maximum payload limit is missing"),
        ("perMessageDeflate: false", "WebSocket compression is not explicitly disabled"),
        ("setInterval(function ()", "WebSocket heartbeat is missing"),
        ("ws.isAlive === false", "Dead WebSocket clients are not terminated"),
        ("ws.readyState !== WebSocket.OPEN", "Heartbeat does not skip closing sockets"),
        ("}, 30000);", "Heartbeat interval is not bounded to 30 seconds"),
        ("}, 10000);", "Unauthenticated socket timeout is missing"),
        ("ws.textWindowCount > 100", "WebSocket text-message rate limit is missing"),
        ("data.length > 16384", "WebSocket control-message size limit is missing"),
        ("c.state !== 'active'", "Binary audio is not restricted to active calls"),
        ("ws.userId && ws.userId !== m.userId", "Authenticated socket identity can be switched"),
        ("clearTimeout(authTimeout)", "Authentication timeout is not cleared after successful auth"),
        ("ws.on('error'", "WebSocket client errors are not handled"),
    ]
    for fragment, message in checks:
        require(source, fragment, message)
    print("VirtualPhone backend security regression checks passed (" + str(len(checks)) + ").")

if __name__ == "__main__":
    try:
        main()
    except (AssertionError, OSError) as exc:
        print("BACKEND SECURITY REGRESSION: " + str(exc), file=sys.stderr)
        sys.exit(1)
