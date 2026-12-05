# Sound research for a reel, to run inside the Composio workbench (COMPOSIO_REMOTE_WORKBENCH).
# Authentic8 is a brand that works at events, so the comparison set is brand and event-company reels about events,
# award moments and winners, in any sport or field. It is NOT the sport's own fan reels: what judo fans post says
# nothing about what an events brand should sound like.
# It searches Instagram reels for those phrases, groups the strong ones by the sound they use, and prints a small result:
# which named tracks recur and how strong the reels on them are, how long they run, and a direct link to one example
# of each sound so it can be downloaded and listened to with `a8.py beats`.
# Cost was about $0.002 a search on 5 Dec 2026.
QUERIES = ["event aftermovie", "award ceremony highlights", "winners moment", "event recap india"]   # three or four phrases from the comparison set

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
    "share_on_a_named_track": round(1 - len(original) / max(1, len(reels)), 2),
    "median_views_named_track": int(st.median([num(r.get("views")) for r in reels if r not in original])) if len(reels) > len(original) else None,
    "median_views_own_sound": int(st.median([num(r.get("views")) for r in original])) if original else None,
    "median_seconds_of_top_ten": st.median([num(r.get("durationSeconds")) for r in reels[:10]]) if reels else None,
    "reading": "Read who posted each reel before trusting a number: a brand or event company is a comparison, a fan page or athlete is not. "
               "Candidates are named tracks used by more than one such account, and the tracks under their strongest reels. "
               "Bring two or three, ranked, with where to start each.",
    "sounds_used_by_more_than_one": [s for s in sounds if (s["reels_using_it"] > 1 or s["accounts"] > 1) and not s["title"].lower().startswith("original")][:8],
    "named_tracks_under_the_strongest_reels": [s for s in sorted(sounds, key=lambda s: -s["top_views"]) if not s["title"].lower().startswith("original")][:8],
    "top_reels": [{"url": r.get("url"), "by": r.get("username"), "views": int(num(r.get("views"))), "seconds": r.get("durationSeconds"),
                   "sound": f"{r.get('soundTitle')} / {r.get('soundAuthor')}", "video": r.get("videoUrl"),
                   "opening": (r.get("caption") or "")[:100]} for r in reels[:8]],
}, ensure_ascii=False))
