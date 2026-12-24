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
    install = activity.find("connectingClient.setSocket(")
    factory = activity.find("LegacyTlsSocketFactory.createSocket(", install)
    connect = activity.find("connectingClient.connect()", factory)
    if min(install, factory, connect) < 0 or not install < factory < connect:
        fail("WSS socket must be installed before WebSocketClient.connect()")

    if "TLSv1.3" not in tls or "TLSv1.2" not in tls or "TLSv1" not in tls:
        fail("Expected version-specific TLS protocol selection is missing")

    print("VirtualPhone WSS TLS regression checks passed.")

if __name__ == "__main__":
    try:
        main()
    except (AssertionError, OSError) as exc:
        print("TLS SECURITY REGRESSION: " + str(exc), file=sys.stderr)
        sys.exit(1)
