# Peer research, to run inside the Composio workbench (COMPOSIO_REMOTE_WORKBENCH), not in the chat sandbox.
# It reads recent posts for each handle, ranks every post against its own account's normal, and prints one
# small JSON result. Save that result, exactly as printed, to 05_Research/<date>_outliers_<topic>.json.
# Nothing is typed by hand, so the numbers stay exact.
#
# Before running: set HANDLES and PAGES. Cost was $0.0005 a page (12 posts) on 5 Dec 2026.
HANDLES = ["indian.judo", "procamintl"]   # 5 to 8 peers that fit this event
PAGES = 2
DAYS = 180

import json, re, time, statistics as st, datetime as dt, collections
from concurrent.futures import ThreadPoolExecutor

JQ = '.data.posts |= map({username, url, productType, carouselCount, likes, comments, views, createdUtc, caption: ((.caption // "") | .[:400])})'
RUN = str(int(time.time()))

def read(h):
    out, cost, cur, note = [], 0.0, None, ""
    for page in range(1, PAGES + 1):
        args = {"handle": h, "max_cost_usd": "0.01", "idempotency_key": f"a8-{RUN}-{h}-{page}", "jq": JQ}
        if cur:
            args["cursor"] = cur
        res, err = run_composio_tool("GETANYAPI_INSTAGRAM_USER_POSTS", args)
        o = ((res or {}).get("data") or {}).get("output") or {}
        if err or not o.get("found"):
            note = (err or "nothing found")[:120]
            break
        cost += float(((res.get("instant_charge") or {}).get("amount")) or 0)
        out += (o.get("data") or {}).get("posts") or []
        cur = (o.get("data") or {}).get("nextCursor")
        if not cur:
            break
    return h, out, cost, note

rows, cost, notes = [], 0.0, {}
with ThreadPoolExecutor(6) as ex:
    for h, posts, c, note in ex.map(read, HANDLES):
        cost += c
        if note:
            notes[h] = note
        for p in posts:
            typ = "reel" if p.get("productType") in ("clips", "reel", "reels") else ("carousel" if p.get("productType") == "carousel_container" or (p.get("carouselCount") or 0) > 1 else "image")
            at = dt.datetime.fromtimestamp(int(p["createdUtc"]), dt.timezone.utc).strftime("%Y-%m-%d") if p.get("createdUtc") else ""
            rows.append({"account": h, "with": p.get("username"), "collab": (p.get("username") or h).lower() != h.lower(), "url": p.get("url"), "type": typ,
                         "at": at, "likes": p.get("likes") or 0, "comments": p.get("comments") or 0, "views": p.get("views"),
                         "caption": p.get("caption") or "", "tags": [t.lower() for t in re.findall(r"#(\w+)", p.get("caption") or "")]})

cutoff = (dt.date.today() - dt.timedelta(days=DAYS)).isoformat()
recent = [r for r in rows if r["at"] >= cutoff]
by = collections.defaultdict(list)
for r in recent:
    r["eng"] = r["likes"] + r["comments"]
    by[r["account"]].append(r)
accounts, ranked = [], []
for h in HANDLES:
    ps = by.get(h, [])
    own = [p for p in ps if not p["collab"]]
    med = st.median([p["eng"] for p in own]) if own else 0
    accounts.append({"account": h, "recent_posts": len(ps), "own": len(own), "collab": len(ps) - len(own), "median_engagement": med,
                     "taught_us_something": len(own) >= 6 and med > 0, "note": notes.get(h, "")})
    if len(own) >= 6 and med > 0:
        for p in ps:
            p["multiple"] = round(p["eng"] / med, 2)
            ranked.append(p)
ranked.sort(key=lambda p: -p["multiple"])
own = [p for p in ranked if not p["collab"]]
med = lambda xs: round(st.median(xs), 2) if xs else None
fmt = collections.defaultdict(list)
for p in own:
    fmt[p["type"]].append(p["multiple"])
tag_acc, tag_mult = collections.defaultdict(set), collections.defaultdict(list)
for p in own:
    for t in set(p["tags"]):
        tag_acc[t].add(p["account"]); tag_mult[t].append(p["multiple"])
show = lambda p: {"account": p["account"], "with": p["with"] if p["collab"] else None, "url": p["url"], "type": p["type"], "at": p["at"],
                  "multiple": p["multiple"], "likes": p["likes"], "comments": p["comments"], "views": p["views"],
                  "opening_line": p["caption"].strip().split("\n")[0][:160], "caption_words": len(p["caption"].split())}
result = {
    "made_at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"), "cost_usd": round(cost, 4), "window_days": DAYS,
    "posts_read": len(rows), "posts_ranked": len(ranked), "accounts": accounts,
    "how_to_read": "multiple = likes plus comments divided by the median of that account's own non-collab posts. 1.0 is a normal post.",
    "by_format": {k: {"posts": len(v), "median_multiple": med(v)} for k, v in fmt.items()},
    "collabs": {"posts": sum(1 for p in ranked if p["collab"]), "median_multiple": med([p["multiple"] for p in ranked if p["collab"]])},
    "hashtags": {"with": {"posts": sum(1 for p in own if p["tags"]), "median_multiple": med([p["multiple"] for p in own if p["tags"]])},
                 "without": {"posts": sum(1 for p in own if not p["tags"]), "median_multiple": med([p["multiple"] for p in own if not p["tags"]])},
                 "shared_by_two_or_more_peers": [{"tag": t, "posts": len(tag_mult[t]), "median_multiple": med(tag_mult[t])} for t, a in tag_acc.items() if len(a) >= 2]},
    "outliers": [show(p) for p in own if p["multiple"] >= 2][:15],
    "collab_outliers": [show(p) for p in ranked if p["collab"] and p["multiple"] >= 2][:5],
    "weak_evidence": len(own) < 40 or len({p["account"] for p in own}) < 3,
}
print(json.dumps(result, ensure_ascii=False))
