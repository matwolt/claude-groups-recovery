# Bug + feature request: app update wipes user-created sidebar groups (custom groups)

## Summary
After a Claude Desktop update (the bundled Claude Code component updated to a new
version), **user-created custom sidebar groups lost their chat→group assignments**
(and in some cases the groups themselves). There is no in-app undo, re-derive, or
import, so the only remedy is re-assigning every chat by hand.

## Environment
- Claude Desktop, Windows (MSIX package `Claude_pzs8sxrjxfjjc`)
- Affected chats are local Claude Code sessions (`code:local_<uuid>`)

## Impact
- All custom-group assignments emptied in a single update.
- The state is **not** covered by typical file backups: on Windows the real data
  lives under `AppData\Local\Packages\Claude_pzs8sxrjxfjjc\LocalCache\Roaming\Claude\`,
  not the visible `AppData\Roaming\Claude`.

## Where the data lives
- Local (Chromium Local Storage LevelDB): key `dframe-store`, field
  `state.customGroups` / `customGroupAssignments` / `customGroupOrder`.
- Server (authoritative): `PUT /api/claude_code/organizations/<org>/user_settings`
  with `{"entries":{"ccd/dframe-store":"…"}}`.

## What we observed
1. The pre-update state was fully intact in a filesystem backup of the leveldb folder.
2. Restoring the old leveldb (app closed) did **not** stick: on next launch the app
   reconciled against the server and re-saved an empty state.
3. Only replaying the server `PUT` (the same request a manual drag-and-drop makes)
   restored the groups durably.

## Requests
1. **Fix the migration regression:** updates must migrate custom groups instead of
   dropping their assignments.
2. **Add a supported restore/import** (or sync groups reliably) so users don't have to
   reverse-engineer the API.
3. **Backup-friendliness / discoverability:** document that the app data lives under
   `…\LocalCache\Roaming\Claude` on MSIX installs.

## Repro
1. Create custom sidebar groups and assign chats.
2. Let the bundled component update.
3. Reopen → group assignments are emptied, with no way to restore from within the app.
