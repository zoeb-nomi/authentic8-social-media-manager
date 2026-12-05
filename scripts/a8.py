#!/usr/bin/env python3
"""Authentic8 Social Media Manager: workspace tools (v0.7).

Every command reads and writes plain files inside the workspace, so any step can be rerun on its own.

  init      <ws>                                   create the folder structure
  unpack    <file> <ws>                            open a workspace file (or an audit bundle) from an earlier chat
  pack      <ws> <out.zip> [--full]                the workspace as one small file for the next chat
  summary   <ws> [--month YYYY-MM]                 what exists, what is open and why
  window    <ws> --from YYYY-MM-DD --to YYYY-MM-DD slots, posts, drafts and unused material in a date range
  intake    <ws> <files-dir> [--event SLUG] [--by NAME] [--note TEXT]
  sheets    <ws> <event> <batch>                   rebuild the contact sheets
  tag       <ws> <event> <batch> <tags.json>       apply what Claude saw in the photos
  event     <ws> <event> --name .. --date .. [--kit a8|v60] [--rename NEW] ...
  fact      <ws> <event> --text ".." --source "photo:ID | person | kit | web:URL"
  finish    <ws> <event> <batch> [--force]         clean, crop, build the library
  cropsheet <ws> <event> [--all]                   the crops on one sheet
  show      <ws> --post P [--sizes ..] | --unused EVENT | --photo EVENT/ID [--box x,y,w,h] | --clip EVENT/ID
  slot      <ws> --when "YYYY-MM-DD HH:MM" ...     add a calendar slot
  newpost   <ws> --slug .. [--when ".."] [--event ..] [--test]
  setdate   <ws> <post> --when ".." [--slot ID]    give a post its posting time (moves the folder)
  fields    <kit> [template]                       the fields a template takes
  fill      <ws> <post> <patch.json>               write tiles, caption, reel and notes into a post
  render    <ws> <post> [--sizes portrait,square,story] [--pdf]
  reel      <ws> <post>                            render the post's reel section to video
  stories   <ws> <post>                            render the post's stories frames, preview and posting plan
  beats     <audio-or-video file>                  tempo, beat times and cut pace of a sound, to plan a reel on it
  calendar  <ws>                                   the live calendar as a table (for the shared Google Sheet)
  publish   <ws> <post> [--done CHANNEL --url ..]  the posting sheet per channel, then record what was posted
  check     <ws> <post>                            mechanical faults only
  status    <ws> <post> <status> [--reason ..] [--by ..]
  feedback  <ws> <post> --text ".." --by NAME      record a change request
  learn     <ws> --text ".." --by NAME             keep a standing rule for every later post
  outliers  <ws> <posts.json> [--topic ..]         rank posts against each account's own normal (offline twin of peer_research.py)
  bundle    <ws> <out.zip> [--extra paths]         audit bundle for the builder

The workspace mirrors the Google Drive structure one to one:
  00_Config  01_Calendar  02_Inbox  03_Library  04_Posts  05_Research  99_Log
"""
import argparse, time, datetime as dt, hashlib, json, pathlib, re, shutil, subprocess, sys, urllib.parse, zipfile

import numpy as np
from PIL import Image, ImageOps, ImageFilter, ImageDraw

try:
    import pillow_heif
    pillow_heif.register_heif_opener()
except Exception:
    pass
try:
    import cv2
except Exception:
    cv2 = None

VERSION = "0.8"
SKILL = pathlib.Path(__file__).resolve().parent.parent
DIRS = ["00_Config", "01_Calendar", "02_Inbox", "03_Library", "04_Posts", "05_Research", "99_Log"]
SIZES = {"portrait": (1080, 1350), "square": (1080, 1080), "story": (1080, 1920), "og": (1200, 630)}
PHOTO = {".jpg", ".jpeg", ".png", ".webp", ".heic", ".heif"}
VIDEO = {".mp4", ".mov", ".m4v", ".webm"}
STATUSES = ["planned", "draft", "in_review", "changes_requested", "approved", "scheduled", "posted"]
IMG_EXT = (".jpg", ".jpeg", ".png", ".webp", ".svg")


IST = dt.timezone(dt.timedelta(hours=5, minutes=30))   # the team works in India time, whatever clock the machine has


def now():
    return dt.datetime.now(IST).isoformat(timespec="seconds")


def today():
    return dt.datetime.now(IST).date()


def jread(p, default=None):
    p = pathlib.Path(p)
    return json.loads(p.read_text()) if p.exists() else default


def jwrite(p, obj):
    p = pathlib.Path(p)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(obj, indent=2, ensure_ascii=False))


def log(ws, **row):
    p = pathlib.Path(ws) / "99_Log" / "runs.jsonl"
    p.parent.mkdir(parents=True, exist_ok=True)
    with p.open("a") as f:
        f.write(json.dumps({"at": now(), "v": VERSION, **row}, ensure_ascii=False) + "\n")


def kit_dir(ws, kit):
    """A kit lives in the workspace (00_Config/kits, added by designers) or ships with the skill."""
    for base in (pathlib.Path(ws) / "00_Config" / "kits", SKILL / "kits"):
        if (base / kit / "templates").exists():
            return base / kit
    sys.exit(f"kit '{kit}' not found. Kits here: " + ", ".join(sorted(p.name for p in (SKILL / 'kits').iterdir())))


def post_dir(ws, post):
    for p in (pathlib.Path(ws) / "04_Posts" / post, pathlib.Path(ws) / "04_Posts" / "_drafts" / post):
        if (p / "post.json").exists():
            return p
    hits = [p for p in (pathlib.Path(ws) / "04_Posts").glob(f"*_{post}") if (p / "post.json").exists()]
    if len(hits) == 1:
        return hits[0]
    sys.exit(f"post '{post}' not found")


# ---------------------------------------------------------------- init / summary
def cmd_init(a):
    ws = pathlib.Path(a.workspace)
    for d in DIRS:
        (ws / d).mkdir(parents=True, exist_ok=True)
    for f in (SKILL / "config").glob("*"):
        if not (ws / "00_Config" / f.name).exists():
            shutil.copy(f, ws / "00_Config" / f.name)
    if not (ws / "01_Calendar" / "calendar.json").exists():
        jwrite(ws / "01_Calendar" / "calendar.json", {"slots": []})
    print("workspace ready:", ws, "| skill version", VERSION)


def all_posts(ws):
    out = []
    for p in sorted((pathlib.Path(ws) / "04_Posts").glob("**/post.json")):
        d = jread(p)
        d["_folder"] = p.parent.name
        out.append(d)
    return out


def cmd_summary(a):
    ws = pathlib.Path(a.workspace)
    month = a.month or today().strftime("%Y-%m")
    posts = all_posts(ws)
    real = [p for p in posts if not p.get("test") and (p.get("post_at") or "").startswith(month)]
    slots = [s for s in jread(ws / "01_Calendar" / "calendar.json", {"slots": []})["slots"] if s["post_at"].startswith(month)]
    made = {p.get("slot_id") for p in real}
    counts = {s: sum(1 for p in real if p["status"] == s) for s in STATUSES}
    brief = lambda p: {"folder": p["_folder"], "post_at": p.get("post_at"), "status": p["status"], "format": p.get("format"),
                       "channels": p.get("channels"), "open_reason": p.get("open_reason", "")}
    res = {
        "month": month,
        "counts": {k: v for k, v in counts.items() if v},
        "posts": [brief(p) for p in real],
        "open_slots": [{**s, "open_reason": s.get("open_reason") or "nothing made yet"} for s in slots if s["id"] not in made],
        "undated_drafts": [brief(p) for p in posts if not p.get("post_at") and not p.get("test")],
        "calendar": "no slots exist for this month yet: the calendar is unplanned, not full" if not slots else f"{len(slots)} slots this month",
        "test_posts_not_counted": len([p for p in posts if p.get("test")]),
        "posts_with_missing_files": [p["_folder"] for p in posts if any(
            not (post_dir(ws, p["_folder"]) / m["file"]).exists() for m in p.get("media", []))],
        "inbox_waiting": [str(p.parent.relative_to(ws)) for p in (ws / "02_Inbox").glob("*/*/intake.json")
                          if not jread(p).get("finished")],
        "events": [jread(p).get("name") or p.parent.name for p in (ws / "03_Library").glob("*/event.json")],
    }
    print(json.dumps(res, indent=2, ensure_ascii=False))


# ---------------------------------------------------------------- intake
def sharpness(g):
    g = g.astype(np.float32)
    lap = -4 * g[1:-1, 1:-1] + g[:-2, 1:-1] + g[2:, 1:-1] + g[1:-1, :-2] + g[1:-1, 2:]
    return float(lap.var())


def dhash(im):
    g = np.asarray(im.convert("L").resize((9, 8), Image.LANCZOS), dtype=np.int16)
    return "".join("1" if b else "0" for b in (g[:, 1:] > g[:, :-1]).flatten())


def faces(im):
    """Face boxes as fractions of the image, largest first. A first guess only: Claude corrects it."""
    if cv2 is None or not hasattr(cv2, "CascadeClassifier"):
        return []
    small = im.convert("L")
    small.thumbnail((1100, 1100))
    arr = np.asarray(small)
    out = []
    for name in ("haarcascade_frontalface_default.xml", "haarcascade_profileface.xml"):
        casc = cv2.CascadeClassifier(cv2.data.haarcascades + name)
        for (x, y, w, h) in casc.detectMultiScale(arr, scaleFactor=1.08, minNeighbors=6, minSize=(30, 30)):
            out.append([round(x / arr.shape[1], 4), round(y / arr.shape[0], 4), round(w / arr.shape[1], 4), round(h / arr.shape[0], 4)])
        if out:
            break
    return sorted(out, key=lambda b: -b[2] * b[3])[:20]


def guess_focus(im, fs):
    if fs:
        w = np.array([f[2] * f[3] for f in fs])
        return [round(float(sum((f[0] + f[2] / 2) * wi for f, wi in zip(fs, w)) / w.sum()), 3),
                round(float(sum((f[1] + f[3] / 2) * wi for f, wi in zip(fs, w)) / w.sum()), 3)], "faces"
    g = np.asarray(im.convert("L").resize((64, 64)).filter(ImageFilter.FIND_EDGES), dtype=np.float32) + 1e-3
    ys, xs = np.mgrid[0:64, 0:64]
    return [round(float((xs * g).sum() / g.sum() / 63), 3), round(float((ys * g).sum() / g.sum() / 63), 3)], "detail"


def probe_video(p):
    try:
        r = subprocess.run(["ffprobe", "-v", "error", "-print_format", "json", "-show_format", "-show_streams", str(p)],
                           capture_output=True, text=True, timeout=60)
        j = json.loads(r.stdout)
        v = next(s for s in j["streams"] if s["codec_type"] == "video")
        return {"w": v["width"], "h": v["height"], "seconds": round(float(j["format"]["duration"]), 1),
                "has_audio": any(s["codec_type"] == "audio" for s in j["streams"])}
    except Exception as e:
        return {"probe_error": str(e)[:120]}


def cmd_intake(a):
    ws, src = pathlib.Path(a.workspace), pathlib.Path(a.files)
    stamp = dt.datetime.now(IST).strftime("%Y-%m-%d_%H%M")
    event = a.event or f"unsorted-{stamp[5:10].replace('-', '')}"  # name it after looking: `event --rename`
    batch = ws / "02_Inbox" / event / stamp
    (batch / "raw").mkdir(parents=True, exist_ok=True)
    files, seen = [], {}
    n = 0
    for f in sorted(p for p in src.rglob("*") if p.is_file() and not p.name.startswith(".") and "__MACOSX" not in p.parts):
        ext = f.suffix.lower()
        if ext not in PHOTO | VIDEO:
            continue
        n += 1
        fid = f"{n:03d}"
        dest = batch / "raw" / f"{fid}{ext}"
        shutil.copy(f, dest)
        row = {"id": fid, "file": f"raw/{dest.name}", "original_name": f.name, "stem": f.stem.lower(),
               "sha": hashlib.sha256(dest.read_bytes()).hexdigest()[:16],
               "kind": "photo" if ext in PHOTO else "video", "usable": True, "reject_reason": ""}
        if row["kind"] == "video":
            row.update(probe_video(dest))
        else:
            im = ImageOps.exif_transpose(Image.open(dest)).convert("RGB")
            g = np.asarray(im.convert("L").resize((512, max(1, int(512 * im.height / im.width)))))
            fs = faces(im)
            fp, how = guess_focus(im, fs)
            row.update({"w": im.width, "h": im.height, "sharpness": round(sharpness(g), 1),
                        "brightness": round(float(g.mean()) / 255, 3), "faces": fs,
                        "focus": fp, "focus_from": how, "script_focus": fp, "subject_box": None, "dhash": dhash(im)})
            if min(im.size) < 800:
                row.update(usable=False, reject_reason="too small (shorter side under 800 px)")
            elif row["sharpness"] < 25:
                row.update(usable=False, reject_reason="blurred")
            if row["usable"]:
                for other, h in list(seen.items()):
                    dist = sum(c1 != c2 for c1, c2 in zip(h, row["dhash"]))
                    prev = next(x for x in files if x["id"] == other)
                    if dist <= 4:  # the same picture
                        if (row["w"] * row["h"], row["sharpness"]) > (prev["w"] * prev["h"], prev["sharpness"]):
                            prev.update(usable=False, reject_reason=f"same picture as {fid}", duplicate_of=fid)
                            del seen[other]
                            seen[fid] = row["dhash"]
                        else:
                            row.update(usable=False, reject_reason=f"same picture as {other}", duplicate_of=other)
                        break
                    if dist <= 10:  # probably a burst: keep both, let Claude pick the better frame
                        row.setdefault("similar_to", []).append(other)
                else:
                    seen[fid] = row["dhash"]
        row.update({"people": [], "scene": "", "tags": [], "quality_note": "", "best_for": [],
                    "is_document": False})
        files.append(row)
    # Live Photos: a short clip that shares its name with a still is that still's motion half, not separate footage.
    stills = {f["stem"]: f["id"] for f in files if f["kind"] == "photo"}
    for f in files:
        if f["kind"] == "video" and f["stem"] in stills and f.get("seconds", 99) <= 4:
            f.update(usable=False, live_photo_of=stills[f["stem"]], reject_reason=f"Live Photo clip of {stills[f['stem']]}")
    intake = {"batch": stamp, "event": event, "received_at": now(), "uploaded_by": a.by, "note": a.note,
              "finished": False, "files": files}
    jwrite(batch / "intake.json", intake)
    sheets = contact_sheets(batch, files)
    log(ws, step="intake", event=event, batch=stamp, files=len(files), usable=sum(f["usable"] for f in files))
    print(json.dumps({"event": event, "batch": stamp, "files": len(files),
                      "photos_usable": sum(1 for f in files if f["usable"] and f["kind"] == "photo"),
                      "videos_usable": sum(1 for f in files if f["usable"] and f["kind"] == "video"),
                      "set_aside": [(f["id"], f["reject_reason"]) for f in files if not f["usable"]],
                      "look_alikes_to_choose_between": [(f["id"], f["similar_to"]) for f in files if f.get("similar_to")],
                      "contact_sheets": [str(s.relative_to(ws)) for s in sheets]}, indent=2))


def contact_sheets(batch, files, cell=640, cols=3, per_sheet=6):
    """Large sheets, six photos each, so sharpness and small text can be judged. Face boxes drawn in red."""
    ph = [f for f in files if f["kind"] == "photo"]
    out = []
    for s in range(0, len(ph), per_sheet):
        chunk = ph[s:s + per_sheet]
        rows = -(-len(chunk) // cols)
        sheet = Image.new("RGB", (cols * cell, rows * (cell + 40)), "white")
        d = ImageDraw.Draw(sheet)
        for i, f in enumerate(chunk):
            im = ImageOps.exif_transpose(Image.open(batch / f["file"])).convert("RGB")
            im.thumbnail((cell - 10, cell - 10))
            x = (i % cols) * cell + (cell - im.width) // 2
            y = (i // cols) * (cell + 40) + (cell - im.height) // 2
            sheet.paste(im, (x, y))
            for fx, fy, fw, fh in f.get("faces", []):
                d.rectangle([x + fx * im.width, y + fy * im.height, x + (fx + fw) * im.width, y + (fy + fh) * im.height], outline="red", width=2)
            label = f"{f['id']}  {f['w']}x{f['h']}" + ("" if f["usable"] else "  SET ASIDE: " + f["reject_reason"][:34])
            d.text(((i % cols) * cell + 8, (i // cols) * (cell + 40) + cell + 10), label, fill="black" if f["usable"] else "red")
        p = batch / f"contact-sheet-{s // per_sheet + 1}.jpg"
        sheet.save(p, quality=84)
        out.append(p)
    return out


def cmd_sheets(a):
    batch = pathlib.Path(a.workspace) / "02_Inbox" / a.event / a.batch
    print([p.name for p in contact_sheets(batch, jread(batch / "intake.json")["files"])])


# ---------------------------------------------------------------- event record and facts
def event_path(ws, event):
    return pathlib.Path(ws) / "03_Library" / event / "event.json"


def cmd_event(a):
    ws = pathlib.Path(a.workspace)
    if a.rename and a.rename != a.event:
        for top in ("02_Inbox", "03_Library"):
            if (ws / top / a.event).exists():
                (ws / top / a.event).rename(ws / top / a.rename)
        for p in (ws / "02_Inbox" / a.rename).glob("*/intake.json"):
            d = jread(p)
            d["event"] = a.rename
            jwrite(p, d)
        m = ws / "03_Library" / a.rename / "manifest.json"
        if m.exists():
            d = jread(m)
            d["event"] = a.rename
            jwrite(m, d)
        a.event = a.rename
    p = event_path(ws, a.event)
    ev = jread(p, {"slug": a.event, "name": "", "date": "", "city": "", "venue": "", "organiser": "", "kit": "a8",
                   "authentic8_role": "", "partners": [], "results": [], "facts": []})
    for k in ("name", "date", "city", "venue", "organiser", "kit", "authentic8_role"):
        if getattr(a, k):
            ev[k] = getattr(a, k)
    ev["slug"] = a.event
    jwrite(p, ev)
    print(json.dumps(ev, indent=2, ensure_ascii=False))


def cmd_fact(a):
    p = event_path(a.workspace, a.event)
    ev = jread(p) or sys.exit("run `event` first")
    if not re.match(r"^(photo:\S+|person|kit|web:\S+)$", a.source):
        sys.exit("source must be photo:<id>, person, kit or web:<url>")
    ev["facts"].append({"n": len(ev["facts"]) + 1, "text": a.text, "source": a.source})
    jwrite(p, ev)
    print("fact", len(ev["facts"]), "saved")


# ---------------------------------------------------------------- finish (photo editing)
def auto_tone(im, strength=0.6):
    """Gentle, consistent clean-up: white balance, exposure, contrast, light sharpen. Never a filter look."""
    a = np.asarray(im, dtype=np.float32)
    lum = a.mean(axis=2)
    hi = a[lum >= np.percentile(lum, 95)]
    if len(hi):
        gain = hi.mean() / np.maximum(hi.mean(axis=0), 1)
        a *= 1 + (np.clip(gain, 0.85, 1.18) - 1) * 0.5
    lo, hi_ = np.percentile(a, 0.5), np.percentile(a, 99.5)
    if hi_ - lo > 40:
        a = a * (1 - strength) + ((a - lo) * 255.0 / (hi_ - lo)) * strength
    mid = np.clip(a, 0, 255).mean() / 255
    gamma = float(np.clip(np.log(0.46) / np.log(max(mid, 1e-3)), 0.8, 1.25))
    a = 255 * (np.clip(a, 0, 255) / 255) ** gamma
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).filter(ImageFilter.UnsharpMask(radius=1.6, percent=60, threshold=3))


def crop_box(W, H, ratio, focus, box=None):
    """Crop of the given ratio centred on the focus. With a subject box the crop zooms in as far as the box
    allows (plus 12% air each side), never below 45% of the largest possible crop. Returns x, y, w, h in pixels."""
    cw, ch = (W, W / ratio) if W / H < ratio else (H * ratio, H)
    if box:
        need = max(box[2] * W * 1.24 / cw, box[3] * H * 1.24 / ch, 0.45)
        if need < 1:
            cw, ch = cw * need, ch * need
        focus = [box[0] + box[2] / 2, box[1] + box[3] / 2]
    x = min(max(focus[0] * W - cw / 2, 0), W - cw)
    y = min(max(focus[1] * H - ch / 2, 0), H - ch)
    return int(x), int(y), int(cw), int(ch)


def cut_faces(fs, W, H, x, y, cw, ch, box=None):
    """How many detected faces a crop cuts THROUGH. Faces wholly outside the crop are a choice, not a fault.
    When Claude has marked a subject box, only faces whose centre is inside it count (the rest are bystanders
    or false detections)."""
    n = 0
    for fx, fy, fw, fh in fs:
        if box and not (box[0] <= fx + fw / 2 <= box[0] + box[2] and box[1] <= fy + fh / 2 <= box[1] + box[3]):
            continue
        x0, y0, x1, y1 = fx * W, fy * H, (fx + fw) * W, (fy + fh) * H
        inside = x0 >= x and y0 >= y and x1 <= x + cw and y1 <= y + ch
        outside = x1 <= x or x0 >= x + cw or y1 <= y or y0 >= y + ch
        n += not inside and not outside
    return n


def cmd_finish(a):
    ws = pathlib.Path(a.workspace)
    batch = ws / "02_Inbox" / a.event / a.batch
    intake = jread(batch / "intake.json") or sys.exit("no such batch")
    lib = ws / "03_Library" / a.event
    (lib / "clean").mkdir(parents=True, exist_ok=True)
    manifest = jread(lib / "manifest.json", {"event": a.event, "assets": []})
    old = {x["id"]: x for x in manifest["assets"]}
    done, warnings = 0, []
    for f in intake["files"]:
        if not f["usable"] and not (f["kind"] == "video" and f.get("live_photo_of")):
            old.pop(f["id"], None)
            continue  # a Live Photo's short clip stays: it is real motion for reels
        if f["id"] in old and not a.force:
            continue
        keep = {k: f.get(k) for k in ("id", "kind", "original_name", "w", "h", "people", "scene", "tags", "quality_note",
                                      "best_for", "is_document")}
        used = old.get(f["id"], {}).get("used_in", [])
        if f["kind"] == "video":
            (lib / "video").mkdir(exist_ok=True)
            name = pathlib.Path(f["file"]).name
            shutil.copy(batch / f["file"], lib / "video" / name)
            old[f["id"]] = keep | {"seconds": f.get("seconds"), "has_audio": f.get("has_audio"), "batch": a.batch,
                                   "file": f"video/{name}", "used_in": used,
                                   "live_photo_of": f.get("live_photo_of"), "role": "motion for reels" if f.get("live_photo_of") else "footage"}
            done += 1
            continue
        im = ImageOps.exif_transpose(Image.open(batch / f["file"])).convert("RGB")
        clean = auto_tone(im)
        if max(clean.size) > 3000:
            clean.thumbnail((3000, 3000), Image.LANCZOS)
        clean.save(lib / "clean" / f"{f['id']}.jpg", quality=93)
        crops, warn = {}, {}
        if not f.get("is_document"):  # documents and screens are never cropped
            for s in ("portrait", "square", "story"):
                w, h = SIZES[s]
                x, y, cw, ch = crop_box(clean.width, clean.height, w / h, f["focus"], f.get("subject_box"))
                cut = cut_faces(f.get("faces", []), clean.width, clean.height, x, y, cw, ch, f.get("subject_box"))
                if cut:
                    warn[s] = f"{cut} face(s) inside your subject box are cut by the edge of this crop"
                (lib / s).mkdir(exist_ok=True)
                clean.crop((x, y, x + cw, y + ch)).resize((w, h), Image.LANCZOS).save(lib / s / f"{f['id']}.jpg", quality=92)
                crops[s] = f"{s}/{f['id']}.jpg"
        if warn:
            warnings.append((f["id"], warn))
        old[f["id"]] = keep | {"sharpness": f["sharpness"], "focus": f["focus"], "focus_from": f["focus_from"], "script_focus": f.get("script_focus"),
                               "subject_box": f.get("subject_box"), "faces": f["faces"], "batch": a.batch,
                               "clean": f"clean/{f['id']}.jpg", "crops": crops, "crop_warnings": warn, "used_in": used}
        done += 1
    manifest["assets"] = sorted(old.values(), key=lambda x: x["id"])
    intake["finished"] = True
    jwrite(batch / "intake.json", intake)
    jwrite(lib / "manifest.json", manifest)
    log(ws, step="finish", event=a.event, batch=a.batch, assets=done, crop_warnings=len(warnings))
    print(json.dumps({"library": str(lib.relative_to(ws)), "assets_finished": done, "crop_warnings": warnings}, indent=1))


# ---------------------------------------------------------------- calendar and posts
def cmd_slot(a):
    ws = pathlib.Path(a.workspace)
    p = ws / "01_Calendar" / "calendar.json"
    cal = jread(p, {"slots": []})
    when = dt.datetime.strptime(a.when, "%Y-%m-%d %H:%M")
    slot = {"id": f"{when:%Y%m%d-%H%M}-{a.kind}", "post_at": f"{when:%Y-%m-%dT%H:%M}", "event": a.event, "kind": a.kind,
            "channels": a.channels.split(","), "note": a.note, "open_reason": ""}
    cal["slots"] = sorted([x for x in cal["slots"] if x["id"] != slot["id"]] + [slot], key=lambda x: x["post_at"])
    jwrite(p, cal)
    print("slot", slot["id"])


def cmd_newpost(a):
    ws = pathlib.Path(a.workspace)
    ev = jread(event_path(ws, a.event), {}) if a.event else {}
    if a.when:
        when = dt.datetime.strptime(a.when, "%Y-%m-%d %H:%M")
        folder, post_at = ws / "04_Posts" / f"{when:%Y-%m-%d_%H%M}_{a.slug}", f"{when:%Y-%m-%dT%H:%M}"
    else:
        folder, post_at = ws / "04_Posts" / "_drafts" / a.slug, None
    folder.mkdir(parents=True, exist_ok=True)
    post = {"id": folder.name, "slot_id": a.slot, "event": a.event, "post_at": post_at, "timezone": "Asia/Kolkata",
            "test": bool(a.test), "channels": a.channels.split(","), "format": a.format, "kit": a.kit or ev.get("kit", "a8"),
            "status": "draft", "open_reason": "", "why": "", "research_refs": [], "hook": "", "hooks_drafted": [],
            "caption": "", "hashtags": [], "hashtags_basis": "", "alt_text": [], "tiles": [], "claims": [],
            "review_notes": "", "media": [], "check": {}, "history": [{"at": now(), "status": "draft", "by": "agent"}]}
    if not (folder / "post.json").exists():
        jwrite(folder / "post.json", post)
    print(folder.name)


def template_fields(html):
    """Top-level field names a kit template takes, read from its sample data block."""
    m = re.search(r"KIT\.render\(\{(.*?)\n\}", html.read_text(), re.S)
    return re.findall(r"^  (\w+):", m.group(1), re.M) if m else []


def cmd_fields(a):
    kit = kit_dir(a.workspace or ".", a.kit)
    if a.template:
        print(template_fields(kit / "templates" / f"{a.template}.html"), "| optional on any photo field: <field>Pos, <field>Zoom")
    else:
        print(json.dumps({p.stem: template_fields(p) for p in sorted((kit / "templates").glob("*.html"))}, indent=1))


def chrome_shot(html, size, data, out, theme=""):
    w, h = SIZES[size]
    url = f"{html.as_uri()}?size={size}{'&theme=' + theme if theme else ''}&data={urllib.parse.quote(json.dumps(data))}"
    out.parent.mkdir(parents=True, exist_ok=True)
    png = out.with_suffix(".tmp.png")
    r = subprocess.run(["google-chrome", "--headless=new", "--no-sandbox", "--disable-gpu", "--hide-scrollbars",
                        "--allow-file-access-from-files", "--force-device-scale-factor=1",
                        f"--window-size={w},{h}", "--virtual-time-budget=8000", f"--screenshot={png}", url],
                       capture_output=True, text=True, timeout=120)
    if not png.exists():
        sys.exit("render failed: " + r.stderr[-400:])
    im = Image.open(png).convert("RGB").crop((0, 0, w, h))
    im.save(out, quality=92)
    png.unlink()
    return im


def _reopen(post):
    if post.get("status") in ("approved", "scheduled"):
        post["status"] = "in_review"
        post["history"].append({"at": now(), "status": "in_review", "by": "agent", "note": "changed after approval: needs a fresh yes"})


def _captions(folder, post):
    """caption.txt holds the main caption; captions-by-channel.md holds each channel's own wording when the post has them."""
    tags = ("\n\n" + " ".join(post["hashtags"])) if post.get("hashtags") else ""
    (folder / "caption.txt").write_text(post.get("caption", "") + tags)
    per = post.get("captions") or {}
    if per:
        (folder / "captions-by-channel.md").write_text("\n\n".join(f"## {ch}\n\n{txt}" for ch, txt in per.items()) + "\n")


def cmd_render(a):
    """post.json tiles: [{template, data, out, theme?, sizes?}]. Image paths in data are workspace- or kit-relative."""
    ws = pathlib.Path(a.workspace)
    folder = post_dir(ws, a.post)
    post = jread(folder / "post.json")
    kit = kit_dir(ws, post["kit"])
    used = set()

    def fix(v):
        if isinstance(v, dict):
            return {k: fix(x) for k, x in v.items()}
        if isinstance(v, list):
            return [fix(x) for x in v]
        if isinstance(v, str) and v.lower().endswith(IMG_EXT) and "://" not in v:
            for base in (ws, kit):
                if (base / v).exists():
                    m = re.match(r"03_Library/([^/]+)/[^/]+/([^/.]+)\.", v)
                    if m:
                        used.add(m.groups())
                    return (base / v).resolve().as_uri()
            sys.exit(f"image not found: {v}")
        return v

    missing = {}
    for t in post["tiles"]:
        gaps = [k for k in template_fields(kit / "templates" / f"{t['template']}.html") if k not in t.get("data", {})]
        if gaps:
            missing[t["out"]] = gaps
    post["missing_fields"] = missing
    if missing and not a.allow_sample:
        jwrite(folder / "post.json", post)
        sys.exit("NOT RENDERED. Fields left out would show the kit's sample text. Give each a value, or \"\" to leave it blank: " + json.dumps(missing))
    sizes = a.sizes.split(",")
    for t in post["tiles"]:
        if not pathlib.Path(t["out"]).suffix:
            t["out"] += ".jpg"
        if t.get("data", {}).get("photoPos"):
            t["data"]["position"] = t["data"]["photoPos"]
    media, pdf_pages = [], []
    for t in post["tiles"]:
        for s in t.get("sizes") or sizes:
            data = {**t.get("data", {}), **(t.get("by_size", {}).get(s, {}))}
            if t.get("by_size", {}).get(s, {}).get("photoPos"):
                data["position"] = data["photoPos"]
            im = chrome_shot(kit / "templates" / f"{t['template']}.html", s, fix(data), folder / s / t["out"], t.get("theme", ""))
            media.append({"file": f"{s}/{t['out']}", "size": s, "w": im.width, "h": im.height})
            if s == a.pdf_size:
                pdf_pages.append(im)
    if a.pdf and len(pdf_pages) > 1:
        pdf_pages[0].save(folder / "linkedin-carousel.pdf", save_all=True, append_images=pdf_pages[1:], resolution=144)
        media.append({"file": "linkedin-carousel.pdf", "size": "pdf", "pages": len(pdf_pages)})
    post["media"] = media
    post["check"] = {}  # a new render must be checked again
    _reopen(post)
    post["history"].append({"at": now(), "event": "rendered", "tiles": len(post["tiles"]), "sizes": sizes, "by": "agent"})
    jwrite(folder / "post.json", post)
    _captions(folder, post)
    for ev, aid in used:
        m = ws / "03_Library" / ev / "manifest.json"
        man = jread(m)
        for x in man["assets"]:
            if x["id"] == aid and post["id"] not in x["used_in"]:
                x["used_in"].append(post["id"])
        jwrite(m, man)
    log(ws, step="render", post=post["id"], files=len(media))
    print(json.dumps({"post": post["id"], "files": [m["file"] for m in media]}))


def tile_strings(v):
    if isinstance(v, dict):
        for k, x in v.items():
            if not k.endswith(("Pos", "Zoom", "Key")) and k not in ("position", "theme"):
                yield from tile_strings(x)
    elif isinstance(v, list):
        for x in v:
            yield from tile_strings(x)
    elif isinstance(v, str) and v.strip() and not v.lower().endswith(IMG_EXT):
        yield v.strip()


def cmd_check(a):
    """Mechanical faults only: missing files, sample text, placeholders, sources that do not exist.
    Whether a line is true, kind and worth posting is Claude's judgement, written in `claims` and `review_notes`."""
    ws = pathlib.Path(a.workspace)
    folder = post_dir(ws, a.post)
    post = jread(folder / "post.json")
    ev = jread(event_path(ws, post["event"]), {}) if post.get("event") else {}
    facts = {f["n"] for f in ev.get("facts", [])}
    problems, notes = [], []
    if post.get("missing_fields"):
        problems.append("tiles still have fields that show sample text")
    if not post.get("media"):
        problems.append("nothing rendered")
    for m in post.get("media", []):
        if not (folder / m["file"]).exists():
            problems.append(f"missing file {m['file']}")
    for c in post.get("claims", []):
        for src in re.findall(r"fact:(\d+)", str(c.get("source", ""))):
            if int(src) not in facts:
                problems.append(f"claim cites fact:{src}, which is not in the event record: {str(c.get('line'))[:70]}")
    if not post.get("claims"):
        notes.append("no claims listed: say what each factual line rests on, or that the post makes none")
    text = post.get("caption", "") + " " + " ".join(s for t in post["tiles"] for s in tile_strings(t.get("data", {})))
    placeholders = sorted(set(re.findall(r"\[[^\]]+\]", text)))
    if placeholders:
        notes.append(f"placeholders to fill before approval: {placeholders}")
    outs = {t["out"] for t in post["tiles"]}
    if outs and len(post.get("alt_text", [])) != len(outs):
        notes.append(f"{len(outs)} tiles but {len(post.get('alt_text', []))} alt texts")
    caps = post.get("captions") or {}
    for ch, limit in (("instagram", 2200), ("linkedin", 3000), ("youtube_title", 100), ("youtube_description", 5000), ("facebook", 5000)):
        text = caps.get(ch) or (post.get("caption", "") if ch in post.get("channels", []) else "")
        if len(text) > limit:
            problems.append(f"{ch} text is {len(text)} characters, the limit is {limit}")
    for m in post.get("media", []):
        if m.get("size") == "reel":
            if m.get("seconds", 0) > 90:
                notes.append(f"reel runs {m['seconds']} s: over 90 s it stops being recommended on Instagram, and a Short must stay under 60 s if it has music")
            f = folder / m["file"]
            if f.exists() and f.stat().st_size > 100 * 2 ** 20:
                problems.append(f"reel file is {f.stat().st_size // 2 ** 20} MB, keep it under 100 MB")
    post["check"] = {"at": now(), "ok": not problems, "problems": problems, "notes": notes, "blocks_approval": [n for n in notes if n.startswith("placeholders")]}
    jwrite(folder / "post.json", post)
    log(ws, step="check", post=post["id"], ok=not problems, problems=len(problems), notes=len(notes))
    print(json.dumps(post["check"], indent=1, ensure_ascii=False))
    if problems:
        sys.exit(1)


def cmd_status(a):
    ws = pathlib.Path(a.workspace)
    folder = post_dir(ws, a.post)
    post = jread(folder / "post.json")
    if a.status not in STATUSES:
        sys.exit("status must be one of " + ", ".join(STATUSES))
    if a.status in ("in_review", "approved", "scheduled", "posted") and not post.get("check", {}).get("ok"):
        sys.exit("run `check` first: this post has not passed it since its last render")
    if a.status in ("approved", "scheduled", "posted"):
        if post["check"].get("blocks_approval"):
            sys.exit("cannot approve yet: " + "; ".join(post["check"]["blocks_approval"]))
        if not post.get("post_at"):
            sys.exit("cannot approve an undated draft: it needs a posting date first")
        if a.status == "approved" and a.by in ("", "agent"):
            sys.exit("approval is a person's yes: pass --by with the name of the person who said it")
    post["status"], post["open_reason"] = a.status, a.reason
    post["history"].append({"at": now(), "status": a.status, "by": a.by, "note": a.reason})
    jwrite(folder / "post.json", post)
    log(ws, step="status", post=post["id"], status=a.status, by=a.by)
    print(post["id"], "->", a.status)


# ---------------------------------------------------------------- helpers for Claude's own writing
def cmd_tag(a):
    """Merge Claude's look into intake.json. tags.json: {"<id>": {field: value, ...}, ...}."""
    p = pathlib.Path(a.workspace) / "02_Inbox" / a.event / a.batch / "intake.json"
    d, tags = jread(p), jread(a.tags)
    for f in d["files"]:
        if f["id"] in tags:
            t = tags[f["id"]]
            if t.get("subject_box") and "focus" not in t:
                b = t["subject_box"]
                t["focus"] = [round(b[0] + b[2] / 2, 3), round(b[1] + b[3] / 2, 3)]
            if "focus" in t or "subject_box" in t:
                t.setdefault("focus_from", "claude")
            f.update(t)
    jwrite(p, d)
    print("tagged", len([f for f in d["files"] if f["id"] in tags]), "files")


def cmd_fill(a):
    """Merge a JSON file into a post's post.json (tiles, caption, hooks, why, alt_text, claims, ...)."""
    folder = post_dir(a.workspace, a.post)
    post = jread(folder / "post.json")
    patch = jread(a.patch)
    if any(post.get(k) != v for k, v in patch.items()):
        _reopen(post)
        post["check"] = {}
    post.update(patch)
    jwrite(folder / "post.json", post)
    print("filled", sorted(jread(a.patch).keys()))


def cmd_cropsheet(a):
    """One sheet showing the portrait, square and story crop of each photo (all, or only those with warnings)."""
    lib = pathlib.Path(a.workspace) / "03_Library" / a.event
    assets = [x for x in jread(lib / "manifest.json")["assets"] if x.get("crops") and (a.all or x.get("crop_warnings"))]
    if not assets:
        print("no crops to show")
        return
    sheet = Image.new("RGB", (len(assets) * 800, 520), "white")
    d = ImageDraw.Draw(sheet)
    for i, x in enumerate(assets):
        ox = i * 800
        for s, w in (("portrait", 384), ("square", 240), ("story", 135)):
            im = Image.open(lib / x["crops"][s])
            im.thumbnail((w, 480))
            sheet.paste(im, (ox + 8, 8))
            ox += w + 8
        d.text((i * 800 + 8, 496), f"{x['id']}  {json.dumps(x.get('crop_warnings') or {})[:110]}", fill="black")
    out = lib / "crop-sheet.jpg"
    sheet.save(out, quality=84)
    print(out)


# ---------------------------------------------------------------- audit bundle
def cmd_bundle(a):
    """Everything the builder needs to audit a run, without raw photos, full-size edits or the extra sizes."""
    ws = pathlib.Path(a.workspace)
    n = 0
    with zipfile.ZipFile(a.out, "w", zipfile.ZIP_DEFLATED) as z:
        for p in sorted(x for x in ws.rglob("*") if x.is_file()):
            parts = p.relative_to(ws).parts
            if parts[0] in ("02_Inbox", "03_Library") and any(d in parts for d in ("raw", "clean", "video", "square", "story")):
                continue
            if parts[0] == "04_Posts" and any(d in parts for d in ("square", "story")):
                continue
            z.write(p, "workspace/" + "/".join(parts))
            n += 1
        for extra in a.extra or []:
            e = pathlib.Path(extra)
            for p in ([e] if e.is_file() else sorted(x for x in e.rglob("*") if x.is_file())):
                z.write(p, "session/" + (p.name if e.is_file() else str(p.relative_to(e.parent))))
                n += 1
        z.writestr("VERSION.txt", f"skill version {VERSION}\nbundled {now()}\n")
    print(a.out, n, "files")

# ---------------------------------------------------------------- milestone 2: plan, research, feedback, carry-over
def cmd_window(a):
    """Everything needed to plan a date range: slots, what is made, and unused material per event."""
    ws = pathlib.Path(a.workspace)
    lo, hi = a.date_from, a.date_to + "T99"
    posts = [p for p in all_posts(ws) if not p.get("test")]
    inwin = [p for p in posts if p.get("post_at") and lo <= p["post_at"] <= hi]
    slots = [s for s in jread(ws / "01_Calendar" / "calendar.json", {"slots": []})["slots"] if lo <= s["post_at"] <= hi]
    made = {p.get("slot_id") for p in inwin}
    events = []
    for m in sorted((ws / "03_Library").glob("*/manifest.json")):
        ev = jread(m.parent / "event.json", {})
        assets = [x for x in jread(m)["assets"] if x.get("usable", True) and x.get("kind", "photo") == "photo"]
        live_used = {x.get("live_photo_of") for x in jread(m)["assets"] if x.get("kind") == "video" and x.get("used_in")}
        unused = [x for x in assets if not x.get("used_in") and x["id"] not in live_used]
        events.append({"event": m.parent.name, "name": ev.get("name"), "date": ev.get("date"), "kit": ev.get("kit"),
                       "facts": len(ev.get("facts", [])), "photos": len(assets),
                       "unused_photos": [{"id": x["id"], "scene": x.get("scene", ""), "best_for": x.get("best_for", [])} for x in unused],
                       "videos": [{"id": x["id"], "seconds": x.get("seconds"), "scene": x.get("scene", "")} for x in jread(m)["assets"] if x.get("kind") == "video"]})
    days = {}
    for p in inwin:
        days.setdefault(p["post_at"][:10], []).append(p["_folder"])
    res = {"from": a.date_from, "to": a.date_to,
           "slots": [{**s, "post": next((p["_folder"] for p in inwin if p.get("slot_id") == s["id"]), None)} for s in slots],
           "open_slots": [s["id"] for s in slots if s["id"] not in made],
           "posts_in_window": [{"folder": p["_folder"], "post_at": p["post_at"], "status": p["status"], "slot_id": p.get("slot_id"),
                                "hook": p.get("hook", "")} for p in inwin],
           "days_with_more_than_one_post": {d: f for d, f in days.items() if len(f) > 1},
           "undated_drafts": [{"folder": p["_folder"], "status": p["status"], "event": p.get("event"), "hook": p.get("hook", "")}
                              for p in posts if not p.get("post_at")],
           "material": events,
           "standing_rules": (ws / "00_Config" / "learned.md").read_text() if (ws / "00_Config" / "learned.md").exists() else ""}
    print(json.dumps(res, indent=2, ensure_ascii=False))


def cmd_outliers(a):
    """posts.json: [{account, url, type (image|carousel|reel), caption, likes, comments, views?, at}].
    A post's score is its engagement divided by the median of the same account, so small and large accounts compare fairly."""
    ws = pathlib.Path(a.workspace)
    posts = jread(a.posts)
    num = lambda v: float(v) if isinstance(v, (int, float)) else (float(v) if isinstance(v, str) and v.replace(".", "", 1).isdigit() else 0.0)
    if isinstance(posts, dict) and "posts" not in posts:
        # raw connector shape: {handle: [post as the Instagram posts tool returns it]}
        flat = []
        for h, ps in posts.items():
            for r in ps:
                m = r.get("media") or []
                typ = "reel" if r.get("productType") in ("clips", "reel", "reels") or (m and m[0].get("type") == "video") else (
                    "carousel" if len(m) > 1 or r.get("productType") == "carousel_container" or (r.get("carouselCount") or 0) > 1 else "image")
                at = r.get("createdUtc")
                flat.append({"account": h, "posted_by": r.get("username"), "url": r.get("url"), "type": typ, "caption": r.get("caption") or "",
                             "likes": r.get("likes"), "comments": r.get("comments"), "views": r.get("views") or r.get("plays"),
                             "at": dt.datetime.fromtimestamp(int(at), dt.timezone.utc).strftime("%Y-%m-%d") if at else None})
        posts = flat
    posts = posts.get("posts", posts) if isinstance(posts, dict) else posts
    cutoff = (today() - dt.timedelta(days=a.days)).isoformat()
    newest, old = {}, 0
    for p in posts:
        newest[p.get("account", "?")] = max(newest.get(p.get("account", "?"), ""), p.get("at") or "")
    inactive = sorted(acc for acc, d in newest.items() if d and d < cutoff)
    old = sum(1 for p in posts if p.get("at") and p["at"] < cutoff)
    all_posts_read = len(posts)
    posts = [p for p in posts if not p.get("at") or p["at"] >= cutoff]
    by = {}
    for p in posts:
        p["collab"] = bool(p.get("collab")) or (p.get("posted_by") or p.get("account", "")).lower() != p.get("account", "").lower()
        p["engagement"] = num(p.get("likes")) + num(p.get("comments"))
        p["tags"] = [t.lower() for t in re.findall(r"#(\w+)", p.get("caption") or "")]
        by.setdefault(p.get("account", "?"), []).append(p)
    ranked, accounts = [], []
    for acc, ps in by.items():
        own = [p for p in ps if not p["collab"]]
        eng = float(np.median([p["engagement"] for p in own])) if own else 0.0
        vs = [num(p.get("views")) for p in own if num(p.get("views")) > 0]
        vmed = float(np.median(vs)) if vs else 0
        accounts.append({"account": acc, "posts": len(ps), "own_posts": len(own), "collab_posts": len(ps) - len(own),
                         "median_engagement": eng, "median_views": vmed, "enough_posts": len(own) >= a.min_posts})
        if len(own) < a.min_posts or eng <= 0:
            continue
        for p in ps:
            p["multiple"] = round(p["engagement"] / eng, 2)
            if vmed and num(p.get("views")) > 0:
                p["views_multiple"] = round(num(p["views"]) / vmed, 2)
            ranked.append(p)
    ranked.sort(key=lambda p: -p["multiple"])
    top = [p for p in ranked if p["multiple"] >= a.threshold and not p["collab"]][: a.top]
    top_collab = [p for p in ranked if p["multiple"] >= a.threshold and p["collab"]][:5]
    fmt = {}
    for p in ranked:
        fmt.setdefault(p.get("type") or "unknown", []).append(p["multiple"])
    tagstat = {}
    for p in ranked:
        for t in set(p["tags"]):
            tagstat.setdefault(t, []).append(p["multiple"])
    none = [p["multiple"] for p in ranked if not p["tags"]]
    first = lambda c: (c or "").strip().split("\n")[0][:160]
    res = {"made_at": now(), "topic": a.topic, "posts_read": all_posts_read, "window_days": a.days, "older_posts_ignored": old,
           "inactive_accounts": inactive, "posts_ranked": len(ranked), "accounts": accounts,
           "how_to_read": "multiple = likes plus comments divided by the median of that account's own (non-collab) posts. 1.0 is a normal post. "
                          "A collab post is shared with another account, so its numbers borrow that account's audience: read it as 'collabs work', not as 'this hook works'.",
           "collabs": {"posts": sum(1 for p in ranked if p["collab"]),
                       "median_multiple": round(float(np.median([p["multiple"] for p in ranked if p["collab"]])), 2) if any(p["collab"] for p in ranked) else None,
                       "own_posts_median_multiple": 1.0},
           "by_format": {k: {"posts": len(v), "median_multiple": round(float(np.median(v)), 2),
                             "share_of_outliers": round(sum(1 for p in top if (p.get("type") or "unknown") == k) / max(1, len(top)), 2)}
                         for k, v in fmt.items()},
           "hashtags": {"posts_without_any": {"posts": len(none), "median_multiple": round(float(np.median(none)), 2) if none else None},
                        "posts_with_some": {"posts": len(ranked) - len(none),
                                            "median_multiple": round(float(np.median([p["multiple"] for p in ranked if p["tags"]])), 2) if len(ranked) > len(none) else None},
                        "used_by_two_or_more_accounts": sorted(
                            [{"tag": t, "posts": len(v), "accounts": len({p["account"] for p in ranked if t in p["tags"]}),
                              "median_multiple": round(float(np.median(v)), 2)} for t, v in tagstat.items()
                             if len({p["account"] for p in ranked if t in p["tags"]}) >= 2], key=lambda x: -x["posts"])[:25]},
           "collab_outliers": [{"account": p.get("account"), "with": p.get("posted_by"), "url": p.get("url"), "multiple": p["multiple"]} for p in top_collab],
           "outliers": [{"account": p.get("account"), "url": p.get("url"), "type": p.get("type"), "at": p.get("at"),
                         "multiple": p["multiple"], "views_multiple": p.get("views_multiple"), "likes": p.get("likes"),
                         "comments": p.get("comments"), "views": p.get("views"), "opening_line": first(p.get("caption")),
                         "caption_words": len((p.get("caption") or "").split()), "tags": p["tags"]} for p in top],
           "weak_evidence": len(ranked) < 40 or len(top) < 5 or len({p["account"] for p in ranked}) < 3}
    out = ws / "05_Research" / f"{today():%Y-%m-%d}_outliers{('_' + a.topic) if a.topic else ''}.json"
    jwrite(out, res)
    log(ws, step="outliers", read=len(posts), ranked=len(ranked), top=len(top))
    print(json.dumps({**res, "saved": str(out.relative_to(ws))}, indent=2, ensure_ascii=False))


def cmd_feedback(a):
    ws = pathlib.Path(a.workspace)
    folder = post_dir(ws, a.post)
    post = jread(folder / "post.json")
    post.setdefault("feedback", []).append({"at": now(), "by": a.by, "text": a.text, "round": len(post.get("feedback", [])) + 1, "done": ""})
    post["status"], post["open_reason"] = "changes_requested", a.text
    post["check"] = {}
    post["history"].append({"at": now(), "status": "changes_requested", "by": a.by, "note": a.text})
    jwrite(folder / "post.json", post)
    log(ws, step="feedback", post=post["id"], by=a.by)
    print(post["id"], "feedback round", len(post["feedback"]))


def cmd_learn(a):
    ws = pathlib.Path(a.workspace)
    p = ws / "00_Config" / "learned.md"
    if not p.exists():
        p.write_text("# Standing rules the team has given (read before planning or writing anything)\n")
    with p.open("a") as f:
        f.write(f"- [{today()}] ({a.scope or 'all posts'}) {a.text} (from {a.by})\n")
    log(ws, step="learn", by=a.by)
    print(p.read_text())


def cmd_setdate(a):
    ws = pathlib.Path(a.workspace)
    folder = post_dir(ws, a.post)
    post = jread(folder / "post.json")
    when = dt.datetime.strptime(a.when, "%Y-%m-%d %H:%M")
    slug = re.sub(r"^\d{4}-\d{2}-\d{2}_\d{4}_", "", folder.name)
    new = ws / "04_Posts" / f"{when:%Y-%m-%d_%H%M}_{slug}"
    if new.exists() and new != folder:
        sys.exit(f"a post already sits at {new.name}")
    old_id = post["id"]
    post.update(id=new.name, post_at=f"{when:%Y-%m-%dT%H:%M}", slot_id=a.slot or post.get("slot_id"))
    post["history"].append({"at": now(), "event": "dated", "post_at": post["post_at"], "by": a.by})
    jwrite(folder / "post.json", post)
    if new != folder:
        shutil.move(str(folder), str(new))
    for m in (ws / "03_Library").glob("*/manifest.json"):
        man = jread(m)
        for x in man["assets"]:
            x["used_in"] = [new.name if u == old_id else u for u in x.get("used_in", [])]
        jwrite(m, man)
    log(ws, step="setdate", post=new.name)
    print(new.name)


def cmd_pack(a):
    """The workspace as one small file for the next chat: originals left out, library photos resized to what tiles need."""
    import io
    ws = pathlib.Path(a.workspace)
    n = 0
    with zipfile.ZipFile(a.out, "w", zipfile.ZIP_DEFLATED) as z:
        for p in sorted(x for x in ws.rglob("*") if x.is_file()):
            parts = p.relative_to(ws).parts
            if parts[0] == "02_Inbox" and ("raw" in parts or p.suffix.lower() == ".jpg") and not a.full:
                continue
            if parts[0] == "03_Library" and not a.full:
                if p.name == "crop-sheet.jpg":
                    continue
                if p.suffix.lower() in (".jpg", ".jpeg", ".png"):
                    im = Image.open(p)
                    im.thumbnail((a.max_side, a.max_side))
                    buf = io.BytesIO()
                    im.convert("RGB").save(buf, "JPEG", quality=86)
                    z.writestr("/".join(parts), buf.getvalue())
                    n += 1
                    continue
                if "video" in parts and p.stat().st_size > a.max_video_mb * 1e6:
                    continue
            z.write(p, "/".join(parts))
            n += 1
        z.writestr("PACKED.json", json.dumps({"skill_version": VERSION, "packed_at": now(), "files": n, "full": bool(a.full)}))
    log(ws, step="pack", files=n)
    print(a.out, n, "files", f"{pathlib.Path(a.out).stat().st_size / 1e6:.1f} MB")


def cmd_unpack(a):
    """Opens a packed workspace. Also opens an audit bundle (posts and records, without photos) and says what is missing."""
    ws = pathlib.Path(a.workspace)
    if ws.exists() and any((ws / "04_Posts").glob("**/post.json")) and not a.force:
        sys.exit("that workspace already has posts in it. Use another folder, or --force to merge over it.")
    with zipfile.ZipFile(a.zip) as z:
        names = z.namelist()
        prefix = "" if "PACKED.json" in names else ("workspace/" if any(n.startswith("workspace/01_Calendar/") for n in names) else None)
        if prefix is None:
            sys.exit("this file is neither a packed workspace nor an audit bundle")
        root = ws.resolve()
        for n in names:
            if not n.startswith(prefix) or n.endswith("/") or n == "PACKED.json":
                continue
            dest = (root / n[len(prefix):]).resolve()
            if not str(dest).startswith(str(root)):
                sys.exit("unsafe path in zip: " + n)
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(z.read(n))
        info = json.loads(z.read("PACKED.json")) if not prefix else {"from": "audit bundle"}
    for d in DIRS:
        (ws / d).mkdir(parents=True, exist_ok=True)
    for f in (SKILL / "config").glob("*"):  # config files added by a newer skill version
        if not (ws / "00_Config" / f.name).exists():
            shutil.copy(f, ws / "00_Config" / f.name)
    photos = len(list((ws / "03_Library").glob("*/clean/*")))
    log(ws, step="unpack", **{k: v for k, v in info.items() if k != "files"})
    print(json.dumps({"workspace": str(ws), **info, "library_photos": photos,
                      "note": "" if photos else "no photos came with this file: posts can be read and re-captioned, but new tiles need the photos uploaded again"}))


# ---------------------------------------------------------------- things to look at
def _sheet(items, out, cell=540, cols=4):
    """items: [(label, path)]. One labelled sheet, for Claude's eyes."""
    items = [(l, p) for l, p in items if pathlib.Path(p).exists()]
    if not items:
        sys.exit("nothing to show")
    rows = -(-len(items) // cols)
    thumbs = []
    for l, p in items:
        im = ImageOps.exif_transpose(Image.open(p)).convert("RGB")
        im.thumbnail((cell, cell))
        thumbs.append((l, im))
    ch = max(t.height for _, t in thumbs) + 34
    sheet = Image.new("RGB", (cols * (cell + 12) + 12, rows * (ch + 12) + 12), "white")
    d = ImageDraw.Draw(sheet)
    for i, (l, im) in enumerate(thumbs):
        x, y = 12 + (i % cols) * (cell + 12), 12 + (i // cols) * (ch + 12)
        sheet.paste(im, (x, y + 30))
        d.text((x, y + 6), l, fill="black")
    pathlib.Path(out).parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out, quality=88)
    print(out)


def cmd_show(a):
    """show <ws> --post P [--sizes ..]   every tile of a post on one sheet
       show <ws> --unused EVENT          the photos of an event not yet used in any post
       show <ws> --photo EVENT/ID [--box x,y,w,h]   one photo large, or a zoomed part of it, to read small text"""
    ws = pathlib.Path(a.workspace)
    out = ws / "99_Log" / "look"
    if a.post:
        folder = post_dir(ws, a.post)
        post = jread(folder / "post.json")
        sizes = a.sizes.split(",")
        _sheet([(m["file"], folder / m["file"]) for s in sizes for m in post.get("media", []) if m["size"] == s],
               out / f"{folder.name}_{'-'.join(sizes)}.jpg", cols=max(2, min(5, len({t['out'] for t in post['tiles']}))))
    elif a.unused:
        man = jread(ws / "03_Library" / a.unused / "manifest.json")
        _sheet([(f"{x['id']}  {x.get('scene', '')[:60]}", ws / "03_Library" / a.unused / x["clean"]) for x in man["assets"]
                if x.get("clean") and x.get("usable", True) and not x.get("used_in")], out / f"{a.unused}_unused.jpg", cols=3, cell=720)
    elif a.photo:
        ev, aid = a.photo.split("/")
        man = jread(ws / "03_Library" / ev / "manifest.json")
        x = next(x for x in man["assets"] if x["id"] == aid)
        im = ImageOps.exif_transpose(Image.open(ws / "03_Library" / ev / x["clean"])).convert("RGB")
        if a.box:
            bx, by, bw, bh = [float(v) for v in a.box.split(",")]
            im = im.crop((int(bx * im.width), int(by * im.height), int((bx + bw) * im.width), int((by + bh) * im.height)))
        im.thumbnail((2000, 2000))
        out.mkdir(parents=True, exist_ok=True)
        im.save(out / f"{ev}_{aid}{'_part' if a.box else ''}.jpg", quality=92)
        print(out / f"{ev}_{aid}{'_part' if a.box else ''}.jpg")
    elif a.clip:
        ev, aid = a.clip.split("/")
        man = jread(ws / "03_Library" / ev / "manifest.json", {"assets": []})
        x = next((x for x in man["assets"] if x["id"] == aid), None)
        src = ws / "03_Library" / ev / x["file"] if x else next(iter((ws / "02_Inbox" / ev).glob(f"*/raw/{aid}.*")), None)
        if not src:
            sys.exit(f"no clip {aid} in {ev}")
        secs = float(probe_video(src).get("seconds") or 1)
        n = int(min(24, max(6, secs / max(0.25, a.every)))) if a.every else 12
        tmp = out / f"_{aid}"
        tmp.mkdir(parents=True, exist_ok=True)
        shots = []
        for i in range(n):
            t = secs * (i + 0.5) / n
            f = tmp / f"{i:02d}.jpg"
            _ff(["-ss", f"{t:.2f}", "-i", str(src), "-frames:v", "1", "-vf", "scale=-2:640", str(f)])
            shots.append((f"{t:.1f}s", f))
        _sheet(shots, out / f"{ev}_{aid}_clip.jpg", cell=360, cols=6)
        shutil.rmtree(tmp, ignore_errors=True)
    else:
        sys.exit("give --post, --unused, --photo or --clip")

# ---------------------------------------------------------------- milestone 3: reels
def _ff(args):
    r = subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *args], capture_output=True, text=True)
    if r.returncode:
        sys.exit("ffmpeg failed: " + r.stderr[-600:])


def _font(kit, size, weight=500):
    from PIL import ImageFont
    for f in (kit / "fonts" / f"Satoshi-{weight}.otf", *sorted((kit / "fonts").glob(f"*-{weight}.ttf")), *sorted((kit / "fonts").glob("*.otf")),
              *sorted((kit / "fonts").glob("*.ttf")), SKILL / "kits" / "a8" / "fonts" / "Satoshi-500.otf"):
        if f.exists():
            return ImageFont.truetype(str(f), size)
    return ImageFont.load_default(size)


def _text_layer(kit, W, H, sc, accent):
    """Transparent PNG with the scene's words: a small kicker, a headline, optional accent word in the brand colour."""
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    text, kicker = sc.get("text", ""), sc.get("kicker", "")
    if not (text or kicker):
        return im
    d = ImageDraw.Draw(im)
    big, small = _font(kit, int(sc.get("text_size", 96))), _font(kit, 36, 400)
    margin, maxw = 72, W - 144
    lines, cur = [], ""
    for word in text.split():
        t = (cur + " " + word).strip()
        if d.textlength(t, font=big) <= maxw:
            cur = t
        else:
            lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    lh = int(big.size * 1.12)
    block = len(lines) * lh + (56 if kicker else 0)
    place = sc.get("text_at", "bottom")
    y0 = {"top": 260, "middle": (H - block) // 2, "bottom": H - 420 - block}[place]
    grad = Image.new("L", (1, H), 0)
    for y in range(H):
        dist = abs(y - (y0 + block / 2)) / (block / 2 + 260)
        grad.putpixel((0, y), int(150 * max(0, 1 - dist)))
    shade = Image.new("RGBA", (W, H), (0, 0, 0, 255))
    shade.putalpha(grad.resize((W, H)))
    im = Image.alpha_composite(im, shade)
    d = ImageDraw.Draw(im)
    y = y0
    if kicker:
        d.rectangle((margin, y + 12, margin + 14, y + 26), fill=accent)
        d.text((margin + 28, y), kicker, font=small, fill="white")
        y += 56
    # the accent is an exact phrase, set in white on a plate of the brand colour so it reads on any footage
    acc = str(sc.get("accent", "")).split()
    flat = [w for ln in lines for w in ln.split()]
    norm = lambda w: w.strip(".,!?").lower()
    start = next((i for i in range(len(flat) - len(acc) + 1) if acc and [norm(w) for w in flat[i:i + len(acc)]] == [norm(w) for w in acc]), None)
    hot = set(range(start, start + len(acc))) if start is not None else set()
    i = 0
    for ln in lines:
        x = margin
        words = ln.split()
        for j, word in enumerate(words):
            wlen = d.textlength(word, font=big)
            if i in hot:
                more = j + 1 < len(words) and (i + 1) in hot
                d.rectangle((x - 10, y + int(big.size * 0.12), x + wlen + (d.textlength(" ", font=big) if more else 10), y + int(big.size * 1.14)), fill=accent)
            d.text((x, y), word, font=big, fill="white")
            x += d.textlength(word + " ", font=big)
            i += 1
        y += lh + 6
    return im


def cmd_reel(a):
    """post.json `reel`: {scenes: [...], fade: 0.35, keep_audio: false}. Each scene is one of
      {photo: "03_Library/..jpg", seconds, move: in|out|left|right|up|down|still, focus: "50% 40%", kicker, text, accent, text_at}
      {clip:  "03_Library/../video/x.mp4", start, seconds, focus, speed, kicker, text, accent, text_at}
      {card:  {template, data}, seconds}        a kit tile in story size, held still (title or end card)
    Output: reel.mp4 (1080x1920, 30 fps), reel-cover.jpg and reel-frames.jpg, a strip of frames to look at."""
    ws = pathlib.Path(a.workspace)
    folder = post_dir(ws, a.post)
    post = jread(folder / "post.json")
    kit = kit_dir(ws, post["kit"])
    spec = post.get("reel") or sys.exit("post.json has no `reel` section")
    W, H, FPS = 1080, 1920, 30
    tok = jread(kit / "tokens.json", {})
    accent = spec.get("accent_colour") or next((v for k, v in _walk(tok) if isinstance(v, str) and re.fullmatch(r"#[0-9A-Fa-f]{6}", v) and "red" in k.lower()), "#E5352B")
    tmp = folder / "_reel"
    shutil.rmtree(tmp, ignore_errors=True)
    tmp.mkdir(parents=True)
    grade = "eq=contrast=1.06:saturation=1.10:gamma=1.02,unsharp=5:5:0.5"
    # words fade in and rise once, 450 ms, no bounce (the kit's motion rule)
    words_in = "[1:v]format=rgba,fade=t=in:st=0.15:d=0.45:alpha=1[tx];[v][tx]overlay=x=0:y='36*pow(1-min(1\\,max(0\\,(t-0.15)/0.45))\\,3)':eval=frame,format=yuv420p"
    segs, durs = [], []
    for i, sc in enumerate(spec["scenes"]):
        dur = float(sc.get("seconds", 2.5))
        seg, n = tmp / f"s{i:02d}.mp4", int(round(dur * FPS))
        fx, fy = [float(v.strip("% ")) / 100 for v in (sc.get("focus") or "50% 45%").split()]
        if "card" in sc:
            png = tmp / f"s{i:02d}.jpg"
            data = dict(sc["card"].get("data", {}))
            for k, v in list(data.items()):
                if isinstance(v, str) and v.lower().endswith(IMG_EXT) and "://" not in v:
                    data[k] = next(((b / v).resolve().as_uri() for b in (ws, kit) if (b / v).exists()), v)
            chrome_shot(kit / "templates" / f"{sc['card']['template']}.html", "story", data, png, sc["card"].get("theme", ""))
            _ff(["-loop", "1", "-t", f"{dur}", "-i", str(png), "-vf", f"scale={W}:{H},format=yuv420p", "-r", str(FPS), "-c:v", "libx264", "-crf", "18", str(seg)])
        else:
            overlay = tmp / f"s{i:02d}.png"
            _text_layer(kit, W, H, sc, accent).save(overlay)
            if "photo" in sc:
                src = ws / sc["photo"]
                im = ImageOps.exif_transpose(Image.open(src)).convert("RGB")
                # cut a 9:16 window around the focus, a little larger than needed so the move has room
                r = W / H
                cw, ch = (im.width, im.width / r) if im.width / im.height < r else (im.height * r, im.height)
                x = min(max(fx * im.width - cw / 2, 0), im.width - cw)
                y = min(max(fy * im.height - ch / 2, 0), im.height - ch)
                base = im.crop((int(x), int(y), int(x + cw), int(y + ch))).resize((W * 2, H * 2), Image.LANCZOS)
                still = tmp / f"s{i:02d}_src.jpg"
                base.save(still, quality=95)
                mv, z = sc.get("move", "in"), 0.10
                cx, cy = "iw/2-(iw/zoom/2)", "ih/2-(ih/zoom/2)"
                pan = f"(iw-iw/zoom)*on/{n}"
                zp = {"in": f"z='1+{z}*on/{n}':x='{cx}':y='{cy}'", "out": f"z='{1 + z}-{z}*on/{n}':x='{cx}':y='{cy}'",
                      "left": f"z='{1 + z}':x='(iw-iw/zoom)-{pan}':y='{cy}'", "right": f"z='{1 + z}':x='{pan}':y='{cy}'",
                      "up": f"z='{1 + z}':x='{cx}':y='(ih-ih/zoom)-(ih-ih/zoom)*on/{n}'", "down": f"z='{1 + z}':x='{cx}':y='(ih-ih/zoom)*on/{n}'",
                      "still": f"z='1':x='0':y='0'"}[mv]
                _ff(["-loop", "1", "-i", str(still), "-loop", "1", "-i", str(overlay), "-filter_complex",
                     f"[0:v]zoompan={zp}:d={n}:s={W}x{H}:fps={FPS},{grade}[v];{words_in}",
                     "-frames:v", str(n), "-c:v", "libx264", "-crf", "18", str(seg)])
            else:
                src, sp = ws / sc["clip"], float(sc.get("speed", 1))
                _ff(["-ss", str(sc.get("start", 0)), "-t", f"{dur * sp}", "-i", str(src), "-loop", "1", "-i", str(overlay), "-filter_complex",
                     f"[0:v]setpts=PTS/{sp},fps={FPS},scale={W}:{H}:force_original_aspect_ratio=increase,"
                     f"crop={W}:{H}:(iw-{W})*{fx}:(ih-{H})*{fy},{grade}[v];{words_in}",
                     "-an", "-t", f"{dur}", "-c:v", "libx264", "-crf", "18", str(seg)])
        segs.append(seg)
        durs.append(float(probe_video(seg).get("seconds") or dur))
    fade = float(spec.get("fade", 0.35))
    out = folder / "reel.mp4"
    starts = [0.0]
    if len(segs) == 1:
        shutil.copy(segs[0], tmp / "joined.mp4")
    else:
        inputs, chain, last, t = [], [], "[0:v]", 0.0
        for seg in segs:
            inputs += ["-i", str(seg)]
        for i in range(1, len(segs)):
            t += durs[i - 1] - fade
            kind = spec["scenes"][i].get("cut", "fade")
            if kind == "hard":
                t += fade - 0.04
                chain.append(f"{last}[{i}:v]xfade=transition=fade:duration=0.04:offset={t:.3f}[x{i}]")
            else:
                chain.append(f"{last}[{i}:v]xfade=transition={kind}:duration={fade}:offset={t:.3f}[x{i}]")
            starts.append(t)
            last = f"[x{i}]"
        _ff([*inputs, "-filter_complex", ";".join(chain), "-map", last, "-c:v", "libx264", "-crf", "19", "-pix_fmt", "yuv420p", str(tmp / "joined.mp4")])
    total = float(probe_video(tmp / "joined.mp4").get("seconds") or sum(durs))
    # the event's own sound: clip scenes with "sound": true (or reel keep_audio) keep what the camera heard, placed where the scene plays
    own = None
    if any(("clip" in sc) and (sc.get("sound") or spec.get("keep_audio")) for sc in spec["scenes"]):
        parts = []
        for i, sc in enumerate(spec["scenes"]):
            seglen = max(0.05, (starts[i + 1] if i + 1 < len(starts) else total) - starts[i])
            w = tmp / f"a{i:02d}.wav"
            src = ws / sc["clip"] if "clip" in sc else None
            if src and (sc.get("sound") or spec.get("keep_audio")) and probe_video(src).get("has_audio"):
                sp = float(sc.get("speed", 1))
                tempo = f"atempo={min(2.0, max(0.5, sp))}," if sp != 1 else ""
                vol = float(sc.get("volume", 1))
                _ff(["-ss", str(sc.get("start", 0)), "-t", f"{seglen * sp + 0.2}", "-i", str(src), "-vn", "-af",
                     f"{tempo}volume={vol},afade=t=in:d=0.06,apad", "-t", f"{seglen:.3f}", "-ar", "44100", "-ac", "2", str(w)])
            else:
                _ff(["-f", "lavfi", "-i", "anullsrc=r=44100:cl=stereo", "-t", f"{seglen:.3f}", str(w)])
            parts.append(w)
        (tmp / "a.txt").write_text("".join(f"file '{w}'\n" for w in parts))
        own = tmp / "own.wav"
        _ff(["-f", "concat", "-safe", "0", "-i", str(tmp / "a.txt"), "-af", "loudnorm=I=-16:TP=-1.5", "-ar", "44100", str(own)])
    music = spec.get("music")
    if own and not music:
        _ff(["-i", str(tmp / "joined.mp4"), "-i", str(own), "-map", "0:v", "-map", "1:a", "-t", f"{total}", "-c:v", "copy",
             "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", str(out)])
    elif music and (ws / music).exists():
        _ff(["-i", str(tmp / "joined.mp4"), "-stream_loop", "-1", "-i", str(ws / music), "-map", "0:v", "-map", "1:a",
             "-af", f"loudnorm=I=-16,afade=t=in:d=0.3,afade=t=out:st={max(0, total - 0.8):.2f}:d=0.8", "-t", f"{total}",
             "-c:v", "copy", "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", str(out)])
    else:
        _ff(["-i", str(tmp / "joined.mp4"), "-f", "lavfi", "-i", "anullsrc=r=44100:cl=stereo", "-shortest", "-c:v", "copy",
             "-c:a", "aac", "-b:a", "96k", "-movflags", "+faststart", str(out)])
    review = None
    sound = spec.get("sound") or {}
    if not music and sound.get("file") and (ws / sound["file"]).exists():
        review = folder / "reel-review-with-sound.mp4"
        _ff(["-i", str(tmp / "joined.mp4"), "-ss", str(sound.get("start", 0)), "-i", str(ws / sound["file"]), "-map", "0:v", "-map", "1:a",
             "-af", f"afade=t=out:st={max(0, total - 0.6):.2f}:d=0.6", "-t", f"{total}", "-c:v", "copy", "-c:a", "aac", "-b:a", "160k", str(review)])
    elif not music and spec.get("review_music", True):
        try:
            bpm = float(spec.get("bpm", 110))
            wav = tmp / "bed.wav"
            subprocess.run([sys.executable, str(SKILL / "scripts" / "music_bed.py"), str(wav), "--bpm", str(bpm), "--seconds", f"{total + 0.5:.1f}",
                            "--style", spec.get("bed", "warm")], check=True, capture_output=True, timeout=120)
            review = folder / "reel-review-with-music.mp4"
            _ff(["-i", str(tmp / "joined.mp4"), "-i", str(wav), "-map", "0:v", "-map", "1:a", "-shortest", "-c:v", "copy", "-c:a", "aac", "-b:a", "160k", str(review)])
        except Exception as e:
            review = None
            print("no review copy with music:", str(e)[:120], file=sys.stderr)
    # frames to look at: start, middle and end of every scene
    shots = []
    for i in range(len(durs)):
        t0 = starts[i] + (fade if i else 0)
        t1 = starts[i + 1] if i + 1 < len(starts) else total
        for frac, tag in ((0.1, "start"), (0.5, "middle"), (0.9, "end")):
            f = tmp / f"f{i:02d}{tag}.jpg"
            _ff(["-ss", f"{min(total - 0.05, t0 + (t1 - t0) * frac):.2f}", "-i", str(out), "-frames:v", "1", "-vf", "scale=360:-1", str(f)])
            shots.append((f"scene {i + 1} {tag} {t0 + (t1 - t0) * frac:.1f}s", f))
    # the cover: a designed one when the director wrote `cover` (a card, or a photo or frame with a few words), else a frame
    cov, cover_file = spec.get("cover") or {}, folder / "reel-cover.jpg"
    if "card" in cov:
        data = dict(cov["card"].get("data", {}))
        for k, v in list(data.items()):
            if isinstance(v, str) and v.lower().endswith(IMG_EXT) and "://" not in v:
                data[k] = next(((b / v).resolve().as_uri() for b in (ws, kit) if (b / v).exists()), v)
        chrome_shot(kit / "templates" / f"{cov['card']['template']}.html", "story", data, cover_file, cov["card"].get("theme", ""))
    else:
        if "photo" in cov:
            im = ImageOps.exif_transpose(Image.open(ws / cov["photo"])).convert("RGB")
            cfx, cfy = [float(v.strip("% ")) / 100 for v in (cov.get("focus") or "50% 45%").split()]
            r = W / H
            cw, ch = (im.width, im.width / r) if im.width / im.height < r else (im.height * r, im.height)
            x = min(max(cfx * im.width - cw / 2, 0), im.width - cw)
            y = min(max(cfy * im.height - ch / 2, 0), im.height - ch)
            im.crop((int(x), int(y), int(x + cw), int(y + ch))).resize((W, H), Image.LANCZOS).save(cover_file, quality=93)
        else:
            cover_t = float(cov.get("at", spec.get("cover_at", min(1.0, total / 2))))
            _ff(["-ss", f"{cover_t}", "-i", str(tmp / "joined.mp4"), "-frames:v", "1", "-q:v", "2", str(cover_file)])
        if cov.get("text") or cov.get("kicker"):
            base = Image.open(cover_file).convert("RGBA").resize((W, H))
            layer = _text_layer(kit, W, H, {"text_at": "middle", **cov}, accent)
            Image.alpha_composite(base, layer.convert("RGBA")).convert("RGB").save(cover_file, quality=93)
    # what the profile grid shows of it: the middle 3:4
    Image.open(cover_file).convert("RGB").resize((W, H)).crop((0, 240, W, 1680)).save(folder / "reel-cover-grid.jpg", quality=90)
    _sheet(shots, folder / "reel-frames.jpg", cell=360, cols=6)
    shutil.rmtree(tmp, ignore_errors=True)
    post["media"] = [m for m in post.get("media", []) if not m["file"].startswith("reel")] + [
        {"file": "reel.mp4", "size": "reel", "w": W, "h": H, "seconds": round(total, 2), "has_music": bool(music), "has_event_sound": bool(own)},
        {"file": "reel-cover.jpg", "size": "reel-cover", "w": W, "h": H}] + (
        [{"file": review.name, "size": "reel-review", "note": "placeholder track, for judging the edit only: never post this copy"}] if review else [])
    post["format"] = "reel"
    post["check"] = {}
    _reopen(post)
    post["history"].append({"at": now(), "event": "reel rendered", "scenes": len(segs), "seconds": round(total, 2), "by": "agent"})
    jwrite(folder / "post.json", post)
    _captions(folder, post)
    for sc in spec["scenes"]:
        m = re.match(r"03_Library/([^/]+)/[^/]+/([^/.]+)\.", sc.get("photo") or sc.get("clip") or "")
        if m:
            mp = ws / "03_Library" / m.group(1) / "manifest.json"
            man = jread(mp)
            for x in man["assets"]:
                if (x["id"] == m.group(2) or pathlib.Path(x.get("file", "")).stem == m.group(2)) and post["id"] not in x.setdefault("used_in", []):
                    x["used_in"].append(post["id"])
            jwrite(mp, man)
    log(ws, step="reel", post=post["id"], seconds=round(total, 2))
    print(json.dumps({"post": post["id"], "reel": "reel.mp4", "seconds": round(total, 2), "look_at": "reel-frames.jpg"}))


def cmd_stories(a):
    """post.json `stories`: {frames: [...]}. Each frame is a photo, a clip or a kit card, as in a reel scene, plus an optional
    `sticker`: {type: poll|quiz|question|slider|link|countdown|mention|location|add-yours, question, options[], place: upper|middle|lower, value}.
    Instagram only lets a person add stickers and music, in the app. So this makes the frames with that space left clear,
    a preview that shows where each sticker goes, and stories-plan.md: the exact taps for whoever posts."""
    ws = pathlib.Path(a.workspace)
    folder = post_dir(ws, a.post)
    post = jread(folder / "post.json")
    kit = kit_dir(ws, post["kit"])
    spec = post.get("stories") or sys.exit("post.json has no `stories` section")
    W, H = 1080, 1920
    tok = jread(kit / "tokens.json", {})
    accent = next((v for k, v in _walk(tok) if isinstance(v, str) and re.fullmatch(r"#[0-9A-Fa-f]{6}", v) and "red" in k.lower()), "#E5352B")
    out = folder / "stories"
    shutil.rmtree(out, ignore_errors=True)
    out.mkdir(parents=True)
    zone = {"upper": (140, 420, 940, 760), "middle": (140, 760, 940, 1100), "lower": (140, 1100, 940, 1440)}
    media, plan, previews = [], [f"# Stories plan: {post['id']}", "",
                                 "Post the frames in this order from the Instagram app. Add each sticker where the preview shows the dashed box.", ""], []
    for i, fr in enumerate(spec["frames"], 1):
        st = fr.get("sticker") or {}
        place = st.get("place", "middle")
        if st and "text_at" not in fr:
            fr = {**fr, "text_at": "top" if place != "upper" else "bottom"}
        fx, fy = [float(v.strip("% ")) / 100 for v in (fr.get("focus") or "50% 45%").split()]
        name = f"{i:02d}"
        if "card" in fr:
            data = dict(fr["card"].get("data", {}))
            for k, v in list(data.items()):
                if isinstance(v, str) and v.lower().endswith(IMG_EXT) and "://" not in v:
                    data[k] = next(((b / v).resolve().as_uri() for b in (ws, kit) if (b / v).exists()), v)
            im = chrome_shot(kit / "templates" / f"{fr['card']['template']}.html", "story", data, out / f"{name}.jpg", fr["card"].get("theme", ""))
            f = f"{name}.jpg"
        elif "photo" in fr:
            src = ImageOps.exif_transpose(Image.open(ws / fr["photo"])).convert("RGB")
            src = auto_tone(src, 0.3) if fr.get("tone", True) else src
            r = W / H
            cw, ch = (src.width, src.width / r) if src.width / src.height < r else (src.height * r, src.height)
            x = min(max(fx * src.width - cw / 2, 0), src.width - cw)
            y = min(max(fy * src.height - ch / 2, 0), src.height - ch)
            im = src.crop((int(x), int(y), int(x + cw), int(y + ch))).resize((W, H), Image.LANCZOS).convert("RGBA")
            im = Image.alpha_composite(im, _text_layer(kit, W, H, fr, accent)).convert("RGB")
            im.save(out / f"{name}.jpg", quality=92)
            f = f"{name}.jpg"
        else:
            overlay = out / f"_{name}.png"
            _text_layer(kit, W, H, fr, accent).save(overlay)
            dur, sp = float(fr.get("seconds", 5)), float(fr.get("speed", 1))
            _ff(["-ss", str(fr.get("start", 0)), "-t", f"{dur * sp}", "-i", str(ws / fr["clip"]), "-loop", "1", "-i", str(overlay), "-filter_complex",
                 f"[0:v]setpts=PTS/{sp},fps=30,scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H}:(iw-{W})*{fx}:(ih-{H})*{fy}[v];"
                 f"[v][1:v]overlay=0:0,format=yuv420p", "-t", f"{dur}", "-c:v", "libx264", "-crf", "19",
                 *(["-c:a", "aac"] if sp == 1 and fr.get("keep_sound", True) else ["-an"]), "-movflags", "+faststart", str(out / f"{name}.mp4")])
            overlay.unlink()
            _ff(["-ss", f"{dur / 2:.2f}", "-i", str(out / f"{name}.mp4"), "-frames:v", "1", str(out / f"_{name}_mid.jpg")])
            im = Image.open(out / f"_{name}_mid.jpg").convert("RGB")
            (out / f"_{name}_mid.jpg").unlink()
            f = f"{name}.mp4"
        media.append({"file": f"stories/{f}", "size": "story-frame", "sticker": st.get("type", "")})
        pv = im.copy()
        if st:
            d = ImageDraw.Draw(pv)
            x0, y0, x1, y1 = zone[place]
            for k in range(x0, x1, 36):
                d.line((k, y0, k + 18, y0), fill="white", width=5)
                d.line((k, y1, k + 18, y1), fill="white", width=5)
            for k in range(y0, y1, 36):
                d.line((x0, k, x0, k + 18), fill="white", width=5)
                d.line((x1, k, x1, k + 18), fill="white", width=5)
            d.text((x0 + 24, y0 + 24), f"{st.get('type', 'sticker').upper()} sticker here", font=_font(kit, 44), fill="white")
        pv.thumbnail((360, 640))
        pvp = out / f"_pv{name}.jpg"
        pv.save(pvp)
        previews.append((f"frame {i}" + (f": {st['type']}" if st else ""), pvp))
        plan.append(f"## Frame {i}: `{f}`")
        if fr.get("note"):
            plan.append(fr["note"])
        if st:
            line = f"- Add a **{st.get('type')}** sticker in the {place} part of the frame."
            if st.get("question"):
                line += f" Text: \"{st['question']}\""
            if st.get("options"):
                line += " Options: " + " / ".join(f"\"{o}\"" for o in st["options"])
            if st.get("value"):
                line += f" Value: {st['value']}"
            plan.append(line)
            if st.get("why"):
                plan.append(f"- Why: {st['why']}")
        else:
            plan.append("- No sticker.")
        if fr.get("audio"):
            plan.append(f"- Sound: {fr['audio']}")
        plan.append("")
    if spec.get("audio"):
        plan += ["## Sound for the whole set", spec["audio"], ""]
    (folder / "stories-plan.md").write_text("\n".join(plan))
    _sheet(previews, folder / "stories-preview.jpg", cell=360, cols=min(6, len(previews)))
    for _, pvp in previews:
        pvp.unlink()
    post["media"] = [m for m in post.get("media", []) if not m["file"].startswith("stories")] + media + [
        {"file": "stories-plan.md", "size": "stories-plan"}, {"file": "stories-preview.jpg", "size": "stories-preview"}]
    post["format"] = post.get("format") if post.get("format") in ("reel", "carousel") else "stories"
    post["check"] = {}
    _reopen(post)
    post["history"].append({"at": now(), "event": "stories rendered", "frames": len(media), "by": "agent"})
    jwrite(folder / "post.json", post)
    _captions(folder, post)
    for fr in spec["frames"]:
        m = re.match(r"03_Library/([^/]+)/[^/]+/([^/.]+)\.", fr.get("photo") or fr.get("clip") or "")
        if m:
            mp = ws / "03_Library" / m.group(1) / "manifest.json"
            man = jread(mp)
            for x in man["assets"]:
                if (x["id"] == m.group(2) or pathlib.Path(x.get("file", "")).stem == m.group(2)) and post["id"] not in x.setdefault("used_in", []):
                    x["used_in"].append(post["id"])
            jwrite(mp, man)
    log(ws, step="stories", post=post["id"], frames=len(media))
    print(json.dumps({"post": post["id"], "frames": [m["file"] for m in media], "look_at": "stories-preview.jpg", "plan": "stories-plan.md"}))


def _walk(o, k=""):
    if isinstance(o, dict):
        for kk, v in o.items():
            yield from _walk(v, f"{k}.{kk}")
    elif isinstance(o, list):
        for v in o:
            yield from _walk(v, k)
    else:
        yield k, o


# ---------------------------------------------------------------- sound first, calendar, publishing
def cmd_beats(a):
    """Listen to a sound (an audio file, or a video whose sound we mean to cut to). Prints tempo, beat times and, for a
    video, how fast it is cut, so a reel can be planned on the sound before a single shot is chosen."""
    from scipy.io import wavfile
    from scipy.signal import stft
    src = pathlib.Path(a.file)
    wav = pathlib.Path("/tmp") / f"_beats_{src.stem}.wav"
    _ff(["-i", str(src), "-vn", "-ac", "1", "-ar", "22050", "-t", "90", str(wav)])
    sr, x = wavfile.read(wav)
    x = x.astype(np.float32) / 32768
    hop = 512
    _, _, Z = stft(x, sr, nperseg=1024, noverlap=1024 - hop)
    mag = np.log1p(np.abs(Z))
    flux = np.maximum(0, np.diff(mag, axis=1)).sum(0)
    flux = flux - np.convolve(flux, np.ones(43) / 43, "same")
    flux = np.maximum(0, flux)
    fps = sr / hop
    ac = np.correlate(flux, flux, "full")[len(flux) - 1:]
    lo, hi = int(fps * 60 / 180), int(fps * 60 / 70)
    lag = lo + int(np.argmax(ac[lo:hi]))
    bpm = 60 * fps / lag
    phase = max(range(lag), key=lambda ph: flux[ph::lag].sum())
    beats = [round((phase + k * lag) / fps, 3) for k in range(int((len(flux) - phase) / lag))]
    strength = float(ac[lag] / (ac[0] + 1e-9))
    energy = np.sqrt(np.convolve(x ** 2, np.ones(sr) / sr, "same"))[::sr]
    res = {"file": src.name, "seconds": round(len(x) / sr, 1), "bpm": round(bpm, 1), "beat_seconds": round(60 / bpm, 3),
           "beat_confidence": round(strength, 2),
           "reading": "a clear beat: cut on it" if strength > 0.25 else "no steady beat (speech, crowd or ambient sound): cut on the action instead, and let the sound run",
           "first_beats": beats[:16], "bar_starts": beats[::4][:12],
           "loudness_by_second": [round(float(v), 3) for v in energy[:40]],
           "loudest_second": int(np.argmax(energy)),
           "how_to_use": "With cuts every N beats, give each scene seconds = N * beat_seconds + fade, and set fade to at most half a beat. "
                         "Start the sound at a bar start; put the strongest picture on the loudest second."}
    if src.suffix.lower() in VIDEO:
        r = subprocess.run(["ffmpeg", "-i", str(src), "-t", "90", "-vf", "select='gt(scene,0.3)',showinfo", "-f", "null", "-"], capture_output=True, text=True)
        cuts = [round(float(m), 2) for m in re.findall(r"pts_time:([0-9.]+)", r.stderr)]
        res["cuts_seen"] = cuts[:40]
        res["average_shot_seconds"] = round(res["seconds"] / (len(cuts) + 1), 2)
    wav.unlink(missing_ok=True)
    print(json.dumps(res, indent=1))


def cmd_calendar(a):
    """The live content calendar as one table: every slot and every post, in date order. Writes 01_Calendar/calendar.md and
    calendar-rows.json (header row first), which is what gets written to the shared Google Sheet."""
    ws = pathlib.Path(a.workspace)
    slots = jread(ws / "01_Calendar" / "calendar.json", {"slots": []})["slots"]
    posts = [p for p in all_posts(ws) if not p.get("test")]
    by_slot = {p.get("slot_id"): p for p in posts if p.get("slot_id")}
    rows, seen = [], set()
    def row(when, p, s):
        chans = (p or s).get("channels") or []
        pub = (p or {}).get("published") or {}
        return [when[:10] if when else "", when[11:16] if when else "", (p or {}).get("id") or s.get("note") or s.get("kind", ""),
                (p or {}).get("format") or s.get("kind", ""), ", ".join(chans), (p or {}).get("status") or "open",
                (p or {}).get("event") or (s or {}).get("event") or "", (p or {}).get("hook", ""),
                (p or {}).get("open_reason") or (s or {}).get("open_reason", ""),
                "; ".join(f"{k}: {v.get('url') or v.get('state', '')}" for k, v in pub.items()), (p or {}).get("_folder", "")]
    for s_ in slots:
        p = by_slot.get(s_["id"])
        if p:
            seen.add(p["id"])
        rows.append(row(s_["post_at"], p, s_))
    for p in posts:
        if p["id"] not in seen:
            rows.append(row(p.get("post_at") or "", p, {}))
    rows.sort(key=lambda r: (r[0] or "9999", r[1]))
    head = ["Date", "Time (IST)", "Post", "Format", "Channels", "Status", "Event", "Hook", "Waiting on", "Published", "Folder"]
    jwrite(ws / "01_Calendar" / "calendar-rows.json", [head] + rows)
    lp, lrows = ws / "99_Log" / "runs.jsonl", []
    if lp.exists():
        for line in lp.read_text().splitlines():
            try:
                r = json.loads(line)
            except ValueError:
                continue
            if r.get("step") == "run" and r.get("ok") and r.get("command") not in ("reel", "render", "stories", "intake", "finish", "publish", "check"):
                continue
            what = r.get("text") or " ".join(f"{k}={v}" for k, v in r.items() if k not in ("at", "v", "step", "kind", "post", "by", "text", "command"))
            lrows.append([r.get("at", ""), r.get("kind") or r.get("command") or r.get("step", ""), r.get("post", "") or "", what[:400], r.get("by", "") or "", r.get("v", "")])
    jwrite(ws / "01_Calendar" / "log-rows.json", [["When (IST)", "What happened", "Post", "Detail", "By", "Version"]] + lrows[-2000:])
    md = ["# Content calendar", "", f"Updated {now()}", "", "| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
    md += ["| " + " | ".join(str(c).replace("|", "/") for c in r) + " |" for r in rows]
    (ws / "01_Calendar" / "calendar.md").write_text("\n".join(md) + "\n")
    today_ = today().isoformat()
    due = [r for r in rows if r[5] == "approved" and r[0] and r[0] <= today_]
    print(json.dumps({"rows": len(rows), "file": "01_Calendar/calendar.md", "sheet_rows": "01_Calendar/calendar-rows.json",
                      "approved_and_due_now": [r[2] for r in due],
                      "upcoming": [{"date": r[0], "time": r[1], "post": r[2], "status": r[5]} for r in rows if r[0] >= today_][:12]}, indent=1))


def _mmss(sec):
    sec = float(sec or 0)
    return f"{int(sec // 60)}:{int(sec % 60):02d}"


def cmd_publish(a):
    """Without --done: the posting sheet for an approved post, one entry per channel, with the exact file and words for each.
    With --done CHANNEL [--url ..] [--state posted|scheduled|handed-over]: record what happened on that channel."""
    ws = pathlib.Path(a.workspace)
    folder = post_dir(ws, a.post)
    post = jread(folder / "post.json")
    if a.start:
        was = (post.get("published") or {}).get(a.start)
        if was:
            sys.exit(f"STOP: {a.start} already has '{was.get('state')}' recorded at {was.get('at')}. Do not post it again. Look at the account before anything else.")
        post.setdefault("published", {})[a.start] = {"state": "posting", "at": now(), "by": a.by}
        jwrite(folder / "post.json", post)
        log(ws, step="publish", post=post["id"], channel=a.start, state="posting")
        print(json.dumps({"post": post["id"], "channel": a.start, "state": "posting", "next": "post it, then publish --done"}))
        return
    if a.done:
        post.setdefault("published", {})[a.done] = {"state": a.state, "url": a.url, "at": now(), "by": a.by}
        left = [c for c in post.get("channels", []) if (post["published"].get(c) or {}).get("state") in (None, "posting")]
        if not left:
            post["status"] = "posted" if all(v["state"] != "scheduled" for v in post["published"].values()) else "scheduled"
        post["history"].append({"at": now(), "event": "published", "channel": a.done, "state": a.state, "url": a.url, "by": a.by})
        jwrite(folder / "post.json", post)
        log(ws, step="publish", post=post["id"], channel=a.done, state=a.state)
        print(json.dumps({"post": post["id"], "status": post["status"], "still_to_do": left}))
        return
    if post.get("status") not in ("approved", "scheduled") and not a.preview:
        sys.exit(f"this post is '{post.get('status')}', not approved. Nothing is posted without a yes from a person.")
    caps = post.get("captions") or {}
    tags = (" " + " ".join(post["hashtags"])) if post.get("hashtags") else ""
    files = {m["size"]: [] for m in post.get("media", [])}
    for m in post.get("media", []):
        files[m["size"]].append(str((folder / m["file"]).resolve()))
    reel = files.get("reel", [None])[0]
    sheet = {"post": post["id"], "post_at": post.get("post_at"), "channels": {}}
    for ch in post.get("channels", []):
        cap = caps.get(ch) or post.get("caption", "")
        if ch == "instagram":
            kind = "reel" if reel else ("stories" if files.get("story-frame") and not files.get("portrait") else ("carousel" if len(files.get("portrait", [])) > 1 else "image"))
            sheet["channels"][ch] = {"kind": kind, "files": [reel] if reel else files.get("portrait", []), "cover": files.get("reel-cover", [None])[0],
                                     "caption": cap + tags, "alt_text": post.get("alt_text", []),
                                     "by_hand_after": [x for x in [post.get("sound_note") and "Add the sound: " + post["sound_note"] + ((" Start it at " + _mmss((post.get("reel") or {}).get("sound", {}).get("start", 0)) + ".") if (post.get("reel") or {}).get("sound") else ""),
                                                                   post.get("collab_note") and f"Collab: {post['collab_note']}"] if x]}
            if files.get("story-frame"):
                sheet["channels"]["instagram_stories"] = {"kind": "stories", "files": files["story-frame"],
                                                          "by_hand": "stickers and sound, as written in stories-plan.md", "plan": str(folder / "stories-plan.md")}
        elif ch == "linkedin":
            pdf = files.get("pdf", [None])[0]
            sheet["channels"][ch] = {"kind": "video" if reel else ("document" if pdf else "image"), "files": [reel or pdf] if (reel or pdf) else files.get("square", [])[:1],
                                     "text": cap}
        elif ch == "youtube":
            sheet["channels"][ch] = {"kind": "short", "files": [reel], "title": caps.get("youtube_title", post.get("hook", ""))[:95],
                                     "description": caps.get("youtube_description", cap), "by_hand_after": ["Add a sound from YouTube's library if wanted"]} if reel else {"skip": "no video in this post"}
        elif ch == "facebook":
            sheet["channels"][ch] = {"kind": "reel" if reel else "photo", "files": [reel] if reel else files.get("square", files.get("portrait", [])), "text": caps.get("facebook") or cap}
        elif ch == "whatsapp":
            sheet["channels"][ch] = {"kind": "by hand", "files": [reel] if reel else files.get("square", files.get("portrait", []))[:1],
                                     "text": caps.get("whatsapp") or cap.split("\n")[0], "how": "Posted by a person in the WhatsApp Channel. Hand them the file and this line."}
        else:
            sheet["channels"][ch] = {"kind": "by hand", "text": cap}
        sheet["channels"][ch]["already"] = (post.get("published") or {}).get(ch)
    jwrite(folder / "posting-sheet.json", sheet)
    print(json.dumps(sheet, indent=1, ensure_ascii=False))


def cmd_note(a):
    """The director's own line in the log: kind is request, proposal, decision, sound, brief, check, approval, feedback, posted, problem or learning."""
    log(a.workspace, step="note", kind=a.kind, text=a.text, post=a.post, by=a.by)
    print("noted")


def cmd_push(a):
    """Send one file to an upload link from scripts/bridge.py, so the connector's tools can use it."""
    import mimetypes, urllib.request
    f = pathlib.Path(a.file)
    mt = mimetypes.guess_type(f.name)[0] or "application/octet-stream"
    req = urllib.request.Request(a.put_url, data=f.read_bytes(), method="PUT", headers={"Content-Type": mt})
    with urllib.request.urlopen(req, timeout=600) as r:
        print(json.dumps({"sent": f.name, "bytes": f.stat().st_size, "mimetype": mt, "status": r.status}))


def cmd_pull(a):
    """Fetch one file from a link given by scripts/bridge.py."""
    import urllib.request
    out = pathlib.Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    with urllib.request.urlopen(a.get_url, timeout=600) as r:
        out.write_bytes(r.read())
    print(json.dumps({"saved": str(out), "bytes": out.stat().st_size}))


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)

    def P(name, fn, *args):
        s = sub.add_parser(name)
        for arg in args:
            flags, kw = (arg, {}) if isinstance(arg, str) else arg
            s.add_argument(flags, **kw)
        s.set_defaults(fn=fn)

    O = lambda f, **kw: (f, {"default": "", **kw})
    P("init", cmd_init, "workspace")
    P("push", cmd_push, "file", "put_url")
    P("pull", cmd_pull, "get_url", "out")
    P("summary", cmd_summary, "workspace", O("--month"))
    P("intake", cmd_intake, "workspace", "files", O("--event"), O("--by"), O("--note"))
    P("sheets", cmd_sheets, "workspace", "event", "batch")
    P("event", cmd_event, "workspace", "event", O("--name"), O("--date"), O("--city"), O("--venue"), O("--organiser"),
      O("--kit"), O("--authentic8-role", dest="authentic8_role"), O("--rename"), O("--by"))
    P("fact", cmd_fact, "workspace", "event", ("--text", {"required": True}), ("--source", {"required": True}))
    P("finish", cmd_finish, "workspace", "event", "batch", ("--force", {"action": "store_true"}))
    P("slot", cmd_slot, "workspace", ("--when", {"required": True}), O("--event"), O("--kind", default="passive"),
      O("--channels", default="instagram,linkedin"), O("--note"))
    P("newpost", cmd_newpost, "workspace", ("--slug", {"required": True}), O("--when"), O("--event"), O("--slot"),
      O("--channels", default="instagram,linkedin"), O("--format", default="static"), O("--kit"),
      ("--test", {"action": "store_true"}))
    P("fields", cmd_fields, "kit", ("template", {"nargs": "?", "default": ""}), O("--workspace"))
    P("render", cmd_render, "workspace", "post", O("--sizes", default="portrait,square,story"),
      ("--pdf", {"action": "store_true"}), O("--pdf-size", dest="pdf_size", default="square"), ("--allow-sample", {"action": "store_true"}))
    P("check", cmd_check, "workspace", "post")
    P("status", cmd_status, "workspace", "post", "status", O("--reason"), O("--by", default="agent"))
    P("tag", cmd_tag, "workspace", "event", "batch", "tags")
    P("fill", cmd_fill, "workspace", "post", "patch")
    P("cropsheet", cmd_cropsheet, "workspace", "event", ("--all", {"action": "store_true"}))
    P("bundle", cmd_bundle, "workspace", "out", ("--extra", {"nargs": "*"}))
    P("window", cmd_window, "workspace", ("--from", {"dest": "date_from", "required": True}), ("--to", {"dest": "date_to", "required": True}))
    P("outliers", cmd_outliers, "workspace", "posts", O("--topic"), ("--top", {"type": int, "default": 15}),
      ("--threshold", {"type": float, "default": 2.0}), ("--min-posts", {"dest": "min_posts", "type": int, "default": 6}),
      ("--days", {"type": int, "default": 180}))
    P("feedback", cmd_feedback, "workspace", "post", ("--text", {"required": True}), ("--by", {"required": True}))
    P("learn", cmd_learn, "workspace", ("--text", {"required": True}), ("--by", {"required": True}), O("--scope"))
    P("setdate", cmd_setdate, "workspace", "post", ("--when", {"required": True}), O("--slot"), O("--by", default="agent"))
    P("pack", cmd_pack, "workspace", "out", ("--full", {"action": "store_true"}), ("--max-side", {"dest": "max_side", "type": int, "default": 2400}),
      ("--max-video-mb", {"dest": "max_video_mb", "type": float, "default": 25}))
    P("show", cmd_show, "workspace", O("--post"), O("--unused"), O("--photo"), O("--box"), O("--clip"), ("--every", {"type": float, "default": 0}),
      O("--sizes", default="portrait"))
    P("unpack", cmd_unpack, "zip", "workspace", ("--force", {"action": "store_true"}))
    P("reel", cmd_reel, "workspace", "post")
    P("stories", cmd_stories, "workspace", "post")
    P("beats", cmd_beats, "file")
    P("calendar", cmd_calendar, "workspace")
    P("publish", cmd_publish, "workspace", "post", O("--done"), O("--url"), O("--state", default="posted"), O("--by", default="agent"), O("--start"),
      ("--preview", {"action": "store_true"}))
    P("note", cmd_note, "workspace", "kind", "text", O("--post"), O("--by", default="agent"))
    a = ap.parse_args()
    t0, ok = time.time(), True
    try:
        a.fn(a)
    except SystemExit as e:
        ok = e.code in (None, 0)
        raise
    finally:
        ws = getattr(a, "workspace", "")
        if ws and (pathlib.Path(ws) / "99_Log").exists() and a.cmd not in ("note",):
            log(ws, step="run", command=a.cmd, post=getattr(a, "post", "") or "", ok=ok, seconds=round(time.time() - t0, 1))


if __name__ == "__main__":
    main()
