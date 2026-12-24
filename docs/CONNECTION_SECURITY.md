# Connection and backend security notes

## Client connection handling

- Server URLs are parsed and validated before a connection is started. Supported schemes are `http`, `https`, `ws`, and `wss`; they are normalized to one `/ws` endpoint.
- URLs containing embedded credentials, a query string, or a fragment are rejected.
- For `wss://`, VirtualPhone uses the platform trust store, completes TLS and verifies the hostname before the WebSocket HTTP Upgrade is sent.
- A connection is not shown as online until the server accepts the account and sends its `ready` message.
- Callbacks from replaced connections are ignored, and failed TLS socket creation closes the underlying socket.
- Plain `ws://` has no transport encryption. Use it only on a trusted development LAN; use `wss://` for connections across untrusted networks.

## WebSocket backend safeguards

The Node backend currently applies a 64 KiB WebSocket frame limit, disables per-message compression, limits text control traffic to 100 messages per 10 seconds and 16 KiB per text message, closes unauthenticated idle sockets after 10 seconds, sends 30-second ping heartbeats, and relays binary audio only after a call becomes active.

## Important prototype limitations

These safeguards are not a complete account-security system. Account IDs are currently also used as WebSocket authentication credentials; there is no separate password or revocable session token. Some legacy REST endpoints, including message-history access, do not require an authenticated session. The backend persists user and message data in a local JSON file without application-level encryption.

**Do not use this prototype for sensitive conversations or expose the backend as a production public messaging service.** A future security milestone must add separate authentication/session tokens, authorization checks on every REST endpoint, and protected data storage before production use.
