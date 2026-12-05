# Sound research for a reel, to run inside the Composio workbench (COMPOSIO_REMOTE_WORKBENCH).
# It searches Instagram reels for the niche, groups the strong ones by the sound they use, and prints a small result:
# which sounds recur, whether winners in this niche use music or their own event sound, how long they run,
# and a direct link to one example of each sound so it can be downloaded and listened to with `a8.py beats`.
# Cost was about $0.002 a search on 5 Dec 2026.
QUERIES = ["judo championship", "judo india"]   # two or three phrases for this event's niche

import json, time, statistics as st, collections
RUN = str(int(time.time()))
rows, cost, notes = [], 0.0, []
for i, q in enumerate(QUERIES):
    res, err = run_composio_tool("GETANYAPI_INSTAGRAM_REELS_SEARCH", {"query": q, "max_cost_usd": "0.02",
                                 "idempotency_key": f"a8sound-{RUN}-{i}", "require_fields": ["audioId"]})
    if err:
        notes.append(f"{q}: {str(err)[:120]}")
        continue
    cost += float(((res.get("instant_charge") or {}).get("amount")) or 0)
    rows += ((((res.get("data") or {}).get("output") or {}).get("data") or {}).get("reels")) or []
num = lambda v: float(v) if str(v).replace(".", "", 1).isdigit() else 0.0
seen, reels = set(), []
for r in rows:
    if r.get("url") in seen:
        continue
    seen.add(r.get("url"))
    reels.append(r)
reels.sort(key=lambda r: -num(r.get("views")))
by = collections.defaultdict(list)
for r in reels:
    by[(r.get("audioId"), r.get("soundTitle") or "", r.get("soundAuthor") or "")].append(r)
original = [r for r in reels if (r.get("soundTitle") or "").lower().startswith("original")]
sounds = []
for (aid, title, author), v in sorted(by.items(), key=lambda kv: (-len(kv[1]), -num(kv[1][0].get("views")))):
    sounds.append({"audio_id": aid, "title": title, "by": author, "reels_using_it": len(v), "accounts": len({x.get("username") for x in v}),
                   "top_views": int(num(v[0].get("views"))), "example": v[0].get("url"), "example_video": v[0].get("videoUrl"),
                   "example_seconds": v[0].get("durationSeconds"), "example_opening": (v[0].get("caption") or "")[:100]})
print(json.dumps({
    "made_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "cost_usd": round(cost, 4), "queries": QUERIES, "reels_read": len(reels), "notes": notes,
    "share_using_their_own_sound": round(len(original) / max(1, len(reels)), 2),
    "median_seconds_of_top_ten": st.median([num(r.get("durationSeconds")) for r in reels[:10]]) if reels else None,
    "reading": "If most strong reels here use their own sound (crowd, commentary, the room), the right sound for ours is usually the event's own, "
               "with music only as a bed. A named track used by several accounts is a candidate to cut to.",
    "sounds_used_by_more_than_one": [s for s in sounds if s["reels_using_it"] > 1 or s["accounts"] > 1][:8],
    "top_reels": [{"url": r.get("url"), "by": r.get("username"), "views": int(num(r.get("views"))), "seconds": r.get("durationSeconds"),
                   "sound": f"{r.get('soundTitle')} / {r.get('soundAuthor')}", "video": r.get("videoUrl"),
                   "opening": (r.get("caption") or "")[:100]} for r in reels[:8]],
}, ensure_ascii=False))
