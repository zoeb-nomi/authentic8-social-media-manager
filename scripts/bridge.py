"""Moves files between the chat's own computer and the team's apps. Paste into the Composio workbench and set DO.

The chat renders files on its own computer; the connector's tools only see files in the connector's storage.
This script hands out one-hour upload links (the chat sends each file with `a8.py push`), then places the
uploaded files in Google Drive, and in the other direction turns Drive files into links `a8.py pull` can fetch.
A storage key from step 1 is also what the posting tools take as image_file / video_file.

DO = {"links": 3}
     -> [{"key", "put_url"}]                      then on the chat's computer: a8.py push <file> "<put_url>"
DO = {"to_drive": [{"key", "name", "mimetype", "folder_id", "replace_file_id": optional}]}
     -> [{"name", "id"}]
DO = {"from_drive": ["<file id>", ...]}
     -> [{"id", "name", "get_url"}]               then: a8.py pull "<get_url>" <where to save>
DO = {"get": ["<key>", ...]}
     -> [{"key", "get_url"}]                      a direct one-hour link to something already uploaded
DO = {"inbox": "<id of the 02_Inbox folder in Drive>"}
     -> [{"folder", "folder_id", "files": [{"id", "name", "mb"}]}]   what people have dropped in and is waiting (the _done folder is skipped)
DO = {"fetch": ["<web address of a video or picture>", ...]}
     -> [{"url", "key", "get_url", "mb"}]         brings a file from the web (an example reel for its sound) to where `a8.py pull` can reach it
DO = {"done": {"folder_id": "<event folder>", "inbox_id": "<02_Inbox id>"}}
     -> moves a taken-in event folder into 02_Inbox/_done so nobody takes it in twice

Many files at once (the closing of a session), without copying a link per file:
DO = {"links": ["outbox.zip", "workspace.zip"]}
     -> {"links_url"}                             then: a8.py pushall "<links_url>" outbox.zip=<path> workspace.zip=<path>
DO = {"close": {"posts_id": "<04_Posts id>", "sheet_id": "<calendar sheet id>", "workspace_file_id": "<workspace.zip id>",
                "done": [{"folder_id", "inbox_id"}]}}        (any part may be left out)
     -> unpacks outbox.zip here, puts each post's files in its folder under 04_Posts (replacing files of the same name),
        writes the calendar rows to the first tab and the log rows to the "Log" tab, replaces workspace.zip,
        and only then moves the taken-in inbox folders to _done.
The workbench forgets variables between runs; the link names are kept in /mnt/files/a8_links.json. Always paste the whole script.
"""
import json, os, requests

DO = {"links": 1}

B = os.environ.get("BACKEND_URL", "https://backend.composio.dev")
H = {"Content-Type": "application/json"}


def _presign(payload):
    r = requests.post(B + "/api/v3/tool_router/internal/presigned_url", json=payload, headers=H, timeout=30)
    r.raise_for_status()
    return r.json()


def _direct(url):
    """Short links redirect to storage; the chat's computer can reach the storage host but not the short link."""
    if "cloudflarestorage.com" in url:
        return url          # already direct; fetching it here would pull the whole file into memory
    r = requests.get(url, allow_redirects=False, timeout=30, stream=True)
    loc = r.headers.get("location")
    r.close()
    return loc or url


def _find(obj, names):
    if isinstance(obj, dict):
        for k, v in obj.items():
            if k in names and isinstance(v, str) and v:
                return v
        for v in obj.values():
            f = _find(v, names)
            if f:
                return f
    if isinstance(obj, list):
        for v in obj:
            f = _find(v, names)
            if f:
                return f
    return None


LINKS_FILE = "/mnt/files/a8_links.json"
out = []
if "links" in DO and isinstance(DO["links"], list):
    made = {name: _presign({"operation": "upload"}) for name in DO["links"]}
    json.dump({n: j["key"] for n, j in made.items()}, open(LINKS_FILE, "w"))
    j = _presign({"operation": "upload"})
    requests.put(j["upload_url"], data=json.dumps({n: m["upload_url"] for n, m in made.items()}),
                 headers={"Content-Type": "application/json"}, timeout=60)
    out.append({"links_url": _direct(_presign({"operation": "download", "key": j["key"]})["download_url"]), "names": list(made)})
elif "links" in DO:
    for _ in range(int(DO["links"])):
        j = _presign({"operation": "upload"})
        out.append({"key": j["key"], "put_url": j["upload_url"]})
if "to_drive" in DO:
    for it in DO["to_drive"]:
        f = {"name": it["name"], "mimetype": it.get("mimetype", "application/octet-stream"), "s3key": it["key"]}
        if it.get("replace_file_id"):
            res, err = run_composio_tool("GOOGLEDRIVE_UPLOAD_UPDATE_FILE", {"fileId": it["replace_file_id"], "file_to_upload": f})
        else:
            res, err = run_composio_tool("GOOGLEDRIVE_RESUMABLE_UPLOAD", {"file_to_upload": f, "folder_to_upload_to": it.get("folder_id")})
        out.append({"name": it["name"], "id": _find(res, ("id", "fileId", "file_id")), "error": str(err)[:200] if err else ""})
if "from_drive" in DO:
    for fid in DO["from_drive"]:
        res, err = run_composio_tool("GOOGLEDRIVE_DOWNLOAD_FILE", {"fileId": fid})
        url = _find(res, ("s3url", "s3_url", "downloaded_file_content", "url", "download_url"))
        if isinstance(url, str) and url.startswith("http"):
            url = _direct(url)
        out.append({"id": fid, "name": _find(res, ("name", "file_name")), "get_url": url, "error": str(err)[:200] if err else ""})
if "get" in DO:
    for key in DO["get"]:
        out.append({"key": key, "get_url": _direct(_presign({"operation": "download", "key": key})["download_url"])})
def _ls(folder_id):
    res, err = run_composio_tool("GOOGLEDRIVE_LIST_FILES", {"q": f"'{folder_id}' in parents and trashed=false", "pageSize": 200,
                                 "fields": "files(id,name,mimeType,size,modifiedTime)"})
    return ((res or {}).get("data") or {}).get("files") or []


FOLDER = "application/vnd.google-apps.folder"
if "inbox" in DO:
    top = _ls(DO["inbox"])
    loose = [f for f in top if f.get("mimeType") != FOLDER]
    if loose:
        out.append({"folder": "(loose files, not in an event folder)", "folder_id": DO["inbox"],
                    "files": [{"id": f["id"], "name": f["name"], "mb": round(int(f.get("size") or 0) / 1e6, 1)} for f in loose]})
    for d in top:
        if d.get("mimeType") == FOLDER and not d["name"].startswith("_"):
            out.append({"folder": d["name"], "folder_id": d["id"],
                        "files": [{"id": f["id"], "name": f["name"], "mb": round(int(f.get("size") or 0) / 1e6, 1)} for f in _ls(d["id"]) if f.get("mimeType") != FOLDER]})
if "fetch" in DO:
    for u in DO["fetch"]:
        r = requests.get(u, timeout=120)
        j = _presign({"operation": "upload"})
        requests.put(j["upload_url"], data=r.content, headers={"Content-Type": r.headers.get("content-type", "application/octet-stream")}, timeout=300)
        out.append({"url": u[:80], "key": j["key"], "mb": round(len(r.content) / 1e6, 1),
                    "get_url": _direct(_presign({"operation": "download", "key": j["key"]})["download_url"])})
if "done" in DO:
    inbox = DO["done"]["inbox_id"]
    done = next((f["id"] for f in _ls(inbox) if f["name"] == "_done"), None)
    if not done:
        res, err = run_composio_tool("GOOGLEDRIVE_CREATE_FOLDER", {"name": "_done", "parent_id": inbox})
        done = _find(res, ("id",))
    res, err = run_composio_tool("GOOGLEDRIVE_MOVE_FILE", {"file_id": DO["done"]["folder_id"], "add_parents": done})
    out.append({"moved": DO["done"]["folder_id"], "to": done, "error": str(err)[:200] if err else ""})
if "close" in DO:
    import zipfile, mimetypes, tempfile, io, contextlib
    from concurrent.futures import ThreadPoolExecutor
    c, keys, quiet = DO["close"], json.load(open(LINKS_FILE)), io.StringIO()
    report = {"files": [], "errors": []}

    def _fetch(name):
        path = os.path.join(tempfile.mkdtemp(), name)
        with requests.get(_direct(_presign({"operation": "download", "key": keys[name]})["download_url"]), stream=True, timeout=600) as r:
            r.raise_for_status()
            with open(path, "wb") as f:
                for chunk in r.iter_content(1 << 20):
                    f.write(chunk)
        return path

    if "outbox.zip" in keys and (c.get("posts_id") or c.get("sheet_id")):
        root = tempfile.mkdtemp()
        with zipfile.ZipFile(_fetch("outbox.zip")) as z:
            for n in z.namelist():
                if n.startswith("/") or ".." in n.split("/"):
                    raise SystemExit("unsafe name in outbox.zip: " + n)
            z.extractall(root)
        box = json.load(open(os.path.join(root, "OUTBOX.json")))
        if c.get("posts_id"):
            have = {f["name"]: f["id"] for f in _ls(c["posts_id"]) if f.get("mimeType") == FOLDER}
            jobs = []
            for folder, files in box["posts"].items():
                fid = have.get(folder)
                if not fid:
                    with contextlib.redirect_stdout(quiet):
                        res, err = run_composio_tool("GOOGLEDRIVE_CREATE_FOLDER", {"name": folder, "parent_id": c["posts_id"]})
                    fid = _find(res, ("id",))
                old = {f["name"]: f["id"] for f in _ls(fid)}
                jobs += [(folder, fn, fid, old.get(fn)) for fn in files]

            def _place(job):
                folder, fn, fid, old_id = job
                with contextlib.redirect_stdout(quiet):
                    up, err = upload_local_file(os.path.join(root, "posts", folder, fn))
                    key = _find(up, ("s3key", "key"))
                    f = {"name": fn, "mimetype": mimetypes.guess_type(fn)[0] or "application/octet-stream", "s3key": key}
                    if not err and old_id:
                        res, err = run_composio_tool("GOOGLEDRIVE_UPLOAD_UPDATE_FILE", {"fileId": old_id, "file_to_upload": f})
                    elif not err:
                        res, err = run_composio_tool("GOOGLEDRIVE_RESUMABLE_UPLOAD", {"file_to_upload": f, "folder_to_upload_to": fid})
                return f"{folder}/{fn}", str(err)[:160] if err else ""

            with ThreadPoolExecutor(6) as ex:
                for name, err in ex.map(_place, jobs):
                    (report["errors"] if err else report["files"]).append(name + (": " + err if err else ""))
        if c.get("sheet_id"):
            for fn, tab in (("calendar-rows.json", c.get("calendar_tab", "Sheet1")), ("log-rows.json", "Log")):
                rows = json.load(open(os.path.join(root, fn)))
                width = max(len(r) for r in rows)
                rows = [list(r) + [""] * (width - len(r)) for r in rows] + [[""] * width] * 40      # blank rows clear what was there
                with contextlib.redirect_stdout(quiet):
                    res, err = run_composio_tool("GOOGLESHEETS_VALUES_UPDATE", {"spreadsheet_id": c["sheet_id"], "value_input_option": "RAW",
                                                 "range": f"{tab}!A1:{chr(64 + width)}{len(rows)}", "values": rows})
                report[fn] = str(err)[:160] if err else f"{len(rows) - 41} rows"
    if "workspace.zip" in keys and c.get("workspace_file_id"):
        with contextlib.redirect_stdout(quiet):
            res, err = run_composio_tool("GOOGLEDRIVE_UPLOAD_UPDATE_FILE", {"fileId": c["workspace_file_id"],
                                         "file_to_upload": {"name": "workspace.zip", "mimetype": "application/zip", "s3key": keys["workspace.zip"]}})
        report["workspace.zip"] = str(err)[:160] if err else "replaced"
    if not report["errors"] and report.get("workspace.zip", "replaced") == "replaced":
        for d in c.get("done") or []:
            done = next((f["id"] for f in _ls(d["inbox_id"]) if f["name"] == "_done"), None)
            if not done:
                with contextlib.redirect_stdout(quiet):
                    res, err = run_composio_tool("GOOGLEDRIVE_CREATE_FOLDER", {"name": "_done", "parent_id": d["inbox_id"]})
                done = _find(res, ("id",))
            with contextlib.redirect_stdout(quiet):
                res, err = run_composio_tool("GOOGLEDRIVE_MOVE_FILE", {"file_id": d["folder_id"], "add_parents": done})
            report.setdefault("moved_to_done", []).append(d["folder_id"] + (": " + str(err)[:120] if err else ""))
    elif c.get("done"):
        report["moved_to_done"] = "not moved: fix the errors above first"
    report["files"] = len(report["files"])
    out.append(report)
print(json.dumps(out, indent=1))
