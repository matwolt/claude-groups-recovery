#!/usr/bin/env python3
"""
Generate a DevTools-console snippet that restores your custom sidebar groups
by replaying the app's own `PUT .../user_settings` request.

Usage:
    python gen_put_snippet.py --org <ORG_ID> --data groups.json -o restore_snippet.js

<ORG_ID> is the value from the URL the app uses:
    PUT /api/claude_code/organizations/<ORG_ID>/user_settings
(see console_snippets.md → interceptor)
"""
import json, argparse

TEMPLATE = r'''(async () => {
  const ORG = %(org)s;
  const url = '/api/claude_code/organizations/' + ORG + '/user_settings';
  const customGroups = %(groups)s;
  const A = %(assignments)s;                       // chatKey -> groupId
  const order = {}; for (const c in A) { (order[A[c]] = order[A[c]] || []).push(c); }
  const state = {
    pinnedOrder: [], homeProjectsPinnedOrder: [],
    groupByByMode: { code: "custom" }, sortByByMode: { code: "recency" },
    homeProjectsSortBy: "activity", homeProjectsFilter: "all",
    recentsTypeFilter: "all", recentsStatusFilter: "active",
    coworkActivityDays: 0, navPinnedIds: null, navPinV: 1,
    customGroups: customGroups,
    customGroupAssignments: A,
    customGroupOrder: order
  };
  const stored = JSON.stringify({ state, version: 1, updatedAt: Date.now() });
  const body = JSON.stringify({ entries: { "ccd/dframe-store": stored } });
  const res = await fetch(url, {
    method: 'PUT', credentials: 'include',
    headers: { 'content-type': 'application/json', 'anthropic-client-platform': 'desktop_app' },
    body
  });
  console.log('PUT status:', res.status, '| groups:', customGroups.length, '| assignments:', Object.keys(A).length);
  console.log('response:', (await res.text()).slice(0, 300));
  if (res.ok) { console.log('OK -> reloading'); setTimeout(() => location.reload(), 1500); }
  return 'status ' + res.status;
})()'''


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--org", required=True, help="Your organization id from the user_settings URL")
    ap.add_argument("--data", default="groups.json", help="groups.json from extract_groups.py")
    ap.add_argument("-o", "--out", default="restore_snippet.js")
    args = ap.parse_args()

    with open(args.data, encoding="utf-8") as fh:
        d = json.load(fh)

    snippet = TEMPLATE % {
        "org": json.dumps(args.org),
        "groups": json.dumps(d["customGroups"], ensure_ascii=False, separators=(",", ":")),
        "assignments": json.dumps(d["customGroupAssignments"], ensure_ascii=False, separators=(",", ":")),
    }
    with open(args.out, "w", encoding="utf-8") as fh:
        fh.write(snippet)

    print(f"Wrote {args.out}  ({len(snippet)} bytes)")
    print(f"groups: {len(d['customGroups'])}  assignments: {len(d['customGroupAssignments'])}")
    print("\nOpen it, copy ALL of it, paste into the app's DevTools Console, press Enter.")


if __name__ == "__main__":
    main()
