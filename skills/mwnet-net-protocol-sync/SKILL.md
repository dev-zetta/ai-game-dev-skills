---
name: mwnet-net-protocol-sync
description: Implement, debug, and review MWNet protocol 13 networking, GameNetworkingSockets encrypted transport, server authority/sync (movement, combat, actors, objects, cells), and public discovery API v1. Use when editing packet codecs, auth/handshake, sync logic, or debugging client/server desyncs.
license: MIT
---

# MWNet Protocol 13, Transport & Sync

Follow [THREAT_MODEL.md](THREAT_MODEL.md), [RELEASE_GATES.md](RELEASE_GATES.md), and `docs/public-discovery.md` whenever modifying transport, packet codecs, authentication, authority/sync, or discovery code.

## 1. Protocol 13 & Transport Invariants

- **Strict protocol version:** Reject any gameplay envelope whose version is not `13`.
- **Sticky fail-closed decoder:** Use fixed-width fields and explicit length/count caps. On any truncated, malformed, or oversized input, latch failure immediately, leave destination state unmodified, and never invoke C++ handlers, Lua callbacks, or relays with partially decoded data.
- **Encrypted transport & TOFU identity:** All gameplay traffic runs over encrypted `GameNetworkingSockets` with signed ephemeral handshakes and trust-on-first-use (TOFU) server fingerprint pinning. A fingerprint mismatch is a hard failure — never fall back to an unauthenticated session.
- **Connection-bound identity:** Derive sender identity solely from the authenticated transport connection; ignore client-supplied sender GUIDs.
- **Auth & DoS controls:** Enforce pre-KDF rate limits, per-connection byte/message/chat buckets, account+IP lockout (without reserving failure-tracking capacity for rejected pre-KDF attempts), Argon2id password hashing (128-byte cap, protected temporary buffers), and redacted logging (never pass secrets or player strings as format strings).

## 2. Server Authority & Sync Boundaries

- **Clients submit intents, never outcomes:** Authenticated clients remain untrusted for gameplay outcomes. Canonical server models own movement bounds, expiring actor authority leases, combat hit/damage/death/respawn, inventory/equipment, containers, dynamic objects, active effects, bounty/jail sentences, and persistence.
- **Hit/animation != canonical damage:** A client-side hit sound or attack animation does not prove server acceptance; verify canonical health/state updates on the server and remote peers.
- **Client-side script variables:** Only explicitly opted-in script variables are synchronized to avoid packet floods.
- **Persistence durability:** Native account data and CoreScripts JSON/SQLite persistence use bounded coalescing workers, sibling temp files, flush, atomic rename, and recoverable backups so interrupted writes leave either the old or new complete record intact.

## 3. Public Discovery API v1 Guardrails

- Direct connect must remain functional during directory outages; directory metadata never grants trust or overwrites a saved TOFU fingerprint.
- Production reachability checks accept numeric global-unicast addresses only (no DNS names in announcements, preventing DNS rebinding/stalls); private addresses require explicit `--local-test`.
- Enforce bounded listings, single-use challenges bound to origin/op/key/source, rate buckets, SQLite growth caps, and the 4,096-unit JSON structural parse budget before allocation.

## 4. Local Reproduction & Debugging Workflow

1. **Isolate with local client/server:**
   ```bash
   ./run-mwnet-local.sh
   # or server-only:
   ./run-mwnet-server.sh
   ```
   Uses `127.0.0.1:25565` and `.mwnet-test` state. Confirm identical vanilla content list and load order on both client and server before testing mods.
2. **Separate engine vs. multiplayer bugs:** Check whether the issue reproduces in stock OpenMW 0.52 single-player before attributing it to MWNet sync.
3. **Validate trust-boundary changes:** Run native unit/integration tests, `CI/test_mwnet_*.py` control tests, and sanitizer/fuzz checks via `bash CI/with_disk_tmp.sh <command...>` (and Docker rendered/recovery/overnight gates per `mwnet-release-validation` when qualifying a candidate).
