# claude-groups-recovery

Recover **custom sidebar groups** (and their chat assignments) in the **Claude Desktop app** after an app update wiped them — using a file backup of the app's local data.

> ⚠️ **Unofficial community tool.** Not affiliated with or endorsed by Anthropic. Use at your own risk. It only writes *your own* sidebar group settings back to *your own* account via the same request the app itself makes when you drag a chat into a group. It does **not** touch chat contents.

## The problem

On some Claude Desktop updates, user-created **sidebar groups** lose their **chat→group assignments** (and sometimes the groups themselves). The group state is:

- **not** re-derivable in the app (no undo / re-import),
- stored under the app's local data **and** synced to your account server-side,
- easy to miss in backups, because on Windows the app is an MSIX package and its data lives under
  `%LOCALAPPDATA%\Packages\Claude_pzs8sxrjxfjjc\LocalCache\Roaming\Claude\` — **not** the visible `Roaming\Claude`.

## Why this works

When you assign a chat to a group, the app sends:

```
PUT /api/claude_code/organizations/<ORG_ID>/user_settings
Content-Type: application/json

{"entries":{"ccd/dframe-store":"{\"state\":{ ... customGroups, customGroupAssignments, customGroupOrder ... },\"version\":1,\"updatedAt\":<ms>}"}}
```

So the groups are **server-authoritative**. Writing the local files directly does **not** stick (the app reconciles against the server on load). But replaying that `PUT` from the app's own DevTools console **does** — it goes through the real server, exactly like a manual drag-and-drop.

This tool:
1. **Extracts** your old groups + assignments from a **backup** of the app's `Local Storage/leveldb` (pure-Python LevelDB + Snappy reader, no native deps).
2. **Generates** a one-shot JavaScript snippet.
3. You **paste** it into the app's DevTools console → one `PUT` → reload → groups restored.

## Requirements

- Python 3.8+
- A **backup** of the app's `Local Storage` folder from **before** the update, e.g.:
  - Windows: `…\Packages\Claude_pzs8sxrjxfjjc\LocalCache\Roaming\Claude\Local Storage\leveldb\`
  - (macOS/Linux paths differ — point the extractor at whatever `Local Storage/leveldb` your backup contains.)
- The Claude Desktop app, with **Developer mode** enabled (to open DevTools).

## Steps

### 1. Extract your groups from the backup
```
python extract_groups.py "PATH/TO/backup/Local Storage/leveldb"  -o groups.json
```
This writes `groups.json` = `{ "customGroups": [...], "customGroupAssignments": {...} }`. Open it and sanity-check the group names.

### 2. Get your ORG_ID + confirm the request format
In the running app: enable Developer mode → open **Dev Tools** → **Console** tab → type `allow pasting` + Enter, then paste `console_snippets.md → interceptor`, Enter. Now drag **one** chat into a group. Then run:
```js
JSON.stringify(window.__caught.filter(c => c.method!=='GET'), null, 2)
```
Note the URL `…/organizations/<ORG_ID>/user_settings` and confirm the body contains `customGroups` / `customGroupAssignments`.

### 3. Generate the restore snippet
```
python gen_put_snippet.py --org <ORG_ID> --data groups.json -o restore_snippet.js
```

### 4. Run it
Copy the **entire** contents of `restore_snippet.js`, paste into the DevTools **Console**, Enter. Expect `PUT status: 200`. The app reloads and your groups reappear.

### 5. Verify
Fully close and reopen the app — the groups should persist (they're now server-side).

## Notes & safety

- **Back up first.** Before running the restore, capture your *current* server state (see `console_snippets.md → backup-current`) so you can roll back.
- Group **IDs** from the backup are reused; that's fine (the server stores whatever `customGroups` you send).
- Assignments to chats that no longer exist are harmless (they just don't render).
- This replaces the whole `customGroups`/assignments blob — if you created groups manually *after* the loss, merge them into `groups.json` first or they'll be replaced.

## Please help improve the app

If this happened to you, please also file it with Anthropic (in-app **Help/Feedback**, or the Claude Code GitHub issues). A short report template is in [`BUG_REPORT.md`](BUG_REPORT.md). The real fix is: updates must migrate custom groups instead of dropping them, plus a supported export/import.

## License

MIT — see [`LICENSE`](LICENSE).
