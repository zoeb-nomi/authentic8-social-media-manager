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
    r = requests.get(url, allow_redirects=False, timeout=30)
    return r.headers.get("location") or url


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


out = []
if "links" in DO:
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
print(json.dumps(out, indent=1))
