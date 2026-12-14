---
name: mwnet-lua-sol2-api
description: Develop, audit, and test MWNet server Lua bindings (sol2), CoreScripts compatibility, fail-closed *Intent validation callbacks, and atomic Lua persistence APIs. Use when editing server Lua C++ bindings, CoreScripts, or Lua API compatibility tests.
license: MIT
---

# MWNet Lua / sol2 Server API

Follow [LUA_API_COMPATIBILITY.md](LUA_API_COMPATIBILITY.md) and [THREAT_MODEL.md](THREAT_MODEL.md) whenever changing server Lua bindings (`sol2`), CoreScripts (`files/mwnet/core-scripts`), or Lua API tests.

## 1. Compatibility Contract & Global Namespace

- **Single global table:** MWNet exposes its server API strictly as `mwnet` — never reintroduce the legacy `tes3mp` global alias.
- **833-name inventory:** Upstream 0.8.1 function and callback names are checked against `CI/fixtures/lua-api-0.8.1.txt`. Preserve existing signatures unless intentionally narrowing legality for security; retain 0.8.1 deprecated aliases with one-time deprecation warnings.
- **Removed discovery setters:** `SetGameMode`, `SetHostname`, `SetRuleString`, and `SetRuleValue` are compatibility no-ops with one-time deprecation warnings.

## 2. Session Lifecycle & Fail-Closed `*Intent` Boundaries

Enforce the exact protocol 13 callback order:
1. `OnTransportConnect(pid)` — pre-auth observation only; mutating player/world APIs must raise a Lua error.
2. Encrypted transport + content verification + account authentication.
3. `OnPlayerAuthenticated(pid, accountName, isNewAccount)` — secure auth boundary.
4. `OnPlayerConnect(pid)` — runs only after native account authentication.
5. Initial state delivery → `OnPlayerFinishLogin(pid)`.

Rules for native `*Intent` / `*IntentRejected` callbacks (`OnPlayerInventoryIntent`, `OnPlayerItemUseIntent`, `OnPlayerBountyIntent`, `OnContainerIntent`, `OnObjectPlaceIntent`, `OnObjectMutationIntent`, `OnPlayerAttackIntent`, `OnActorAttackIntent`, `OnPlayerCastIntent`, `OnActorCastIntent`, `OnActorListIntent`, `OnActorAIIntent`, `OnPlayerSpellsActiveIntent`, `OnActorSpellsActiveIntent`):
- **Fail-closed:** Returning `false` denies the intent; `true` or `nil` permits native canonical validation. A script error must never grant authority or commit a rejected intent.
- **Restricted API surface during intent callbacks:** Allow packet inspection, read-only APIs, logging, notifying/disconnecting the sender, and explicitly supported intent modifiers (`SetBounty`, `SetPlayerAttackStrength`, `SetActorAttackStrength`, inventory modifiers scoped to the initiating player/actor). All other setters, packet sends, store-copy ops, persistence writes, and timer/public-function registrations must raise a descriptive Lua error until the intent callback returns.
- **Post-commit legacy callbacks:** Legacy 0.8.1 callbacks (`OnPlayerInventory`, `OnContainer`, `OnObjectPlace`, `OnPlayerItemUse`, etc.) run only after canonical server commit.

## 3. Native `sol2` Boundary Safety

- **No false `noexcept`:** Never mark Lua-exposed C++ functions `noexcept` if they can throw (`sol::error`, `std::bad_alloc`, conversion, filesystem, or bounds errors).
- **Contain every exception:** Catch C++, `sol2`, conversion, and filesystem exceptions at the native boundary and convert them into descriptive Lua errors so a script or malformed argument never terminates the server process.
- **Validate ownership & bounds first:** Verify authenticated `pid`, actor/cell authority lease, and size limits before mutating native state.

## 4. Persistence & Restart Seeding

- Use `WriteFileAtomically(path, contents)`, `QueueFileWrite(path, contents)`, and `FlushPersistence()` for server-data writes; paths must remain confined beneath the configured server data directory.
- CoreScripts must call `SeedContainerInventory()` and idempotent `SeedObjectState()` when restoring persisted cells/placements on restart so canonical identity is established before accepting any client delta.

## 5. Verification

Wrap all build and test commands in `bash CI/with_disk_tmp.sh <command...>`:
- Run the Lua API inventory and native Lua boundary test suites after any `sol2` or CoreScripts edit.
- Verify both happy-path post-commit callbacks and fail-closed rejection paths (`false` return, Lua error thrown inside `*Intent`, disallowed setter called inside `*Intent`).
