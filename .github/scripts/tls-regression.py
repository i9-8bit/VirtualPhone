#!/usr/bin/env python3
"""Static regression checks for VirtualPhone's WSS TLS handling."""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
TLS_PATH = Path("android/app/src/main/java/com/virtualphone/LegacyTlsSocketFactory.java")
MAIN_PATH = Path("android/app/src/main/java/com/virtualphone/MainActivity.java")

def fail(message):
    raise AssertionError(message)

def main():
    tls = (ROOT / TLS_PATH).read_text(encoding="utf-8")
    activity = (ROOT / MAIN_PATH).read_text(encoding="utf-8")

    # Use the platform trust manager; do not install an accept-all trust manager.
    if "SSLSocketFactory.getDefault()" not in tls:
        fail("WSS socket no longer uses the platform default trust store")
    if "X509TrustManager" in tls or "checkServerTrusted" in tls:
        fail("Custom trust-manager code appeared in the TLS socket factory")
    if "setDefaultHostnameVerifier" in activity or "setDefaultHostnameVerifier" in tls:
        fail("Global hostname-verifier override appeared")

    # Authenticate the server before the WebSocket HTTP Upgrade starts.
    handshake = tls.find("ssl.startHandshake()")
    verify = tls.find("getDefaultHostnameVerifier()")
    verify_call = tls.find(".verify(host, session)")
    if min(handshake, verify, verify_call) < 0 or not handshake < verify < verify_call:
        fail("TLS handshake and hostname verification must happen before returning the socket")

    # The host name must be supplied to the layered TLS socket for SNI/peer identity.
    if "delegate.createSocket(tcp, host, port, true)" not in tls:
        fail("Host-aware layered TLS socket creation is missing")

    # The custom pre-authenticated socket must be installed before WebSocket connect().
    factory = activity.find("LegacyTlsSocketFactory.createSocket(")
    install = activity.find("connectingClient.setSocket(", factory)
    connect = activity.find("connectingClient.connect()", install)
    if min(install, factory, connect) < 0 or not factory < install < connect:
        fail("Verified WSS socket must be installed before WebSocketClient.connect()")

    if "TLSv1.3" not in tls or "TLSv1.2" not in tls or "TLSv1" not in tls:
        fail("Expected version-specific TLS protocol selection is missing")

    # TLS socket creation must close either the layered TLS socket or raw TCP
    # socket on every failure, including runtime exceptions.
    if "catch (Exception e)" not in tls or "ssl.close()" not in tls:
        fail("Failed TLS socket creation may leak an open socket")
    if "Could not establish a verified TLS connection" not in tls:
        fail("Unexpected TLS setup failures are not wrapped with a useful IOException")
    if "wrapped.initCause(e)" not in tls or 'new IOException("Could not establish a verified TLS connection", e)' in tls:
        fail("TLS exception wrapping must remain compatible with early Android runtimes")

    # Reject malformed or dangerous server URL forms and normalize the
    # accepted HTTP(S)/WS(S) base URL to one /ws endpoint.
    for required in (
        "buildWebSocketEndpoint(String serverUrl)",
        "base.getRawUserInfo() != null",
        "base.getRawQuery() != null",
        "base.getRawFragment() != null",
        "Only http, https, ws, and wss server URLs are supported",
        '"/ws"',
        'return new URI(wsScheme, null, base.getHost(), base.getPort(), "/ws", null, null)'
    ):
        if required not in activity:
            fail("Server URL validation/normalization is missing: " + required)

    # A socket is not online until the server accepts the user ID and sends
    # its protocol-level ready event.
    ready = activity.find('if (t.equals("ready"))')
    connected = activity.find('ui("Connected")', ready)
    premature = activity.find('ui("Connected")', activity.find("void connect()"))
    if ready < 0 or connected < 0:
        fail("Server authentication ready event is not handled")
    on_open = activity.find("public void onOpen(ServerHandshake h)")
    auth = activity.find('auth.put("type", "auth")', on_open)
    auth_status = activity.find('ui("Authenticating…")', auth)
    if min(on_open, auth, auth_status) < 0 or not auth < auth_status:
        fail("Connection UI must show authenticating until server sends ready")
    if "if (ws != this) return;" not in activity:
        fail("Stale WebSocket callbacks are not ignored")
    if "if (ws != connectingClient)" not in activity:
        fail("A superseded TLS connection may replace the active WebSocket")
    if "stopAudio();" not in activity or "callId = null;" not in activity:
        fail("Reconnect does not stop audio and clear the previous call ID")
    if 't.equals("error")' not in activity or 't.equals("call_error")' not in activity:
        fail("Authentication and call errors from the server are not surfaced to the user")

    print("VirtualPhone WSS TLS and connection regression checks passed.")

if __name__ == "__main__":
    try:
        main()
    except (AssertionError, OSError) as exc:
        print("TLS SECURITY REGRESSION: " + str(exc), file=sys.stderr)
        sys.exit(1)
