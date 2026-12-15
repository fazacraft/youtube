"""Upload the stairs Shorts to YouTube with the YouTube Data API v3 (OAuth, installed app).

Run with:
  uv run --python 3.12 --with google-api-python-client --with google-auth-oauthlib \
      tools/youtube_upload.py COMMAND ...

Commands:
  auth                     open the browser once and grant upload access (saves the token)
  whoami                   show which channel the token uploads to
  upload FILE --title T [--description D] [--tags a,b] [--privacy private|unlisted|public]
         [--publish-at 2026-12-01T18:00:00+05:00] [--force]
  status VIDEO_ID          upload/processing/privacy status of a video
  schedule                 upload everything queued in schedule.json, each set to publish on its date

Files (keep private, never commit or share):
  secrets/client_secret.json   OAuth client of type "Desktop app", downloaded from Google Cloud
  secrets/token.json           created by `auth`; holds the refresh token
uploads.json                   log of what was uploaded, so a file is not uploaded twice

Note: until the Google Cloud project passes the YouTube API audit, YouTube keeps videos
uploaded through it private, whatever --privacy says.
"""
import argparse
import json
import os
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
from googleapiclient.http import MediaFileUpload

HERE = Path(__file__).resolve().parent.parent
SECRETS = HERE / "secrets"
CLIENT = SECRETS / "client_secret.json"
TOKEN = SECRETS / "token.json"
LOG = HERE / "uploads.json"
SCOPES = [
    "https://www.googleapis.com/auth/youtube.upload",
    "https://www.googleapis.com/auth/youtube.readonly",
]
MUSIC_CATEGORY = "10"


def credentials(interactive=False):
    creds = Credentials.from_authorized_user_file(str(TOKEN), SCOPES) if TOKEN.exists() else None
    if creds and creds.valid:
        return creds
    if creds and creds.expired and creds.refresh_token:
        try:
            creds.refresh(Request())
        except Exception as exc:  # refresh token revoked or expired (7 days in "Testing" mode)
            if not interactive:
                sys.exit(f"token could not be refreshed ({exc}); run `auth` again")
            creds = None
    if not creds or not creds.valid:
        if not interactive:
            sys.exit("not authorised yet; run `auth` first")
        if not CLIENT.exists():
            sys.exit(f"missing {CLIENT}: download the Desktop-app OAuth client JSON from Google Cloud")
        flow = InstalledAppFlow.from_client_secrets_file(str(CLIENT), SCOPES)
        creds = flow.run_local_server(port=0, prompt="consent", access_type="offline")
    SECRETS.mkdir(mode=0o700, exist_ok=True)
    TOKEN.write_text(creds.to_json())
    os.chmod(TOKEN, 0o600)
    return creds


def youtube(interactive=False):
    return build("youtube", "v3", credentials=credentials(interactive), cache_discovery=False)


def cmd_auth(_):
    yt = youtube(interactive=True)
    cmd_whoami(None, yt)


def cmd_whoami(_, yt=None):
    yt = yt or youtube()
    items = yt.channels().list(part="snippet,statistics", mine=True).execute().get("items", [])
    if not items:
        sys.exit("this Google account has no YouTube channel")
    ch = items[0]
    print(f"channel: {ch['snippet']['title']}  (id {ch['id']}, {ch['statistics'].get('videoCount', '?')} videos)")


def load_log():
    return json.loads(LOG.read_text()) if LOG.exists() else []


def cmd_upload(args):
    path = Path(args.file).resolve()
    if not path.exists():
        sys.exit(f"no such file: {path}")
    log = load_log()
    if not args.force and any(e["file"] == path.name and not e.get("test") for e in log):
        sys.exit(f"{path.name} was already uploaded (see uploads.json); use --force to upload again")
    status = {"privacyStatus": args.privacy, "selfDeclaredMadeForKids": False, "containsSyntheticMedia": False}
    if args.publish_at:
        status.update(privacyStatus="private", publishAt=args.publish_at)
    body = {
        "snippet": {
            "title": args.title,
            "description": args.description,
            "tags": [t.strip() for t in args.tags.split(",") if t.strip()],
            "categoryId": args.category,
            "defaultLanguage": args.language,
            "defaultAudioLanguage": args.language,
        },
        "status": status,
        "paidProductPlacementDetails": {"hasPaidProductPlacement": args.paid},
    }
    media = MediaFileUpload(str(path), mimetype="video/mp4", chunksize=8 * 1024 * 1024, resumable=True)
    request = youtube().videos().insert(part="snippet,status,paidProductPlacementDetails", body=body, media_body=media)
    response, retries = None, 0
    while response is None:
        try:
            progress, response = request.next_chunk()
            if progress:
                print(f"  uploaded {progress.progress() * 100:.0f}%")
        except HttpError as err:
            if err.resp.status in (500, 502, 503, 504) and retries < 5:
                retries += 1
                time.sleep(2 ** retries)
                continue
            raise
    vid = response["id"]
    log.append({
        "file": path.name, "video_id": vid, "title": args.title,
        "privacy": response["status"]["privacyStatus"], "publish_at": args.publish_at,
        "uploaded_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    })
    LOG.write_text(json.dumps(log, indent=2, ensure_ascii=False))
    print(f"done: https://youtube.com/shorts/{vid}  (privacy {response['status']['privacyStatus']})")


def cmd_schedule(args):
    """Upload every queued video in schedule.json that is not in uploads.json yet, each set to
    go public on its date at the schedule's time."""
    plan = json.loads((HERE / "schedule.json").read_text())
    done = {e["file"] for e in load_log() if not e.get("test")}
    d = plan["defaults"]

    def slot_time(date):
        # weekly publish-time experiment: each date takes its week's slot, else the default
        for slot in plan.get("slots", []):
            if slot["from"] <= date <= slot["to"]:
                return slot["time"]
        return plan["time"]

    for item in plan["queue"]:
        if item["file"] in done:
            print(f"skip {item['file']} (already uploaded)")
            continue
        if not (HERE / item["file"]).exists():
            print(f"wait {item['file']} (not rendered yet)")
            continue
        time_ = item.get("time") or slot_time(item["date"])
        publish_at = f"{item['date']}T{time_}:00{plan['timezone']}"
        print(f"{item['date']} {time_}  {plan['title_prefix']}{item['name']}  <- {item['file']}")
        cmd_upload(argparse.Namespace(
            file=str(HERE / item["file"]), title=plan["title_prefix"] + item["name"],
            description=d["description"], tags=d["tags"], privacy="private", publish_at=publish_at,
            category=d["category"], language=d["language"], paid=d["paid"], force=False))


def cmd_status(args):
    items = youtube().videos().list(part="status,processingDetails,snippet", id=args.video_id).execute()["items"]
    if not items:
        sys.exit("video not found (or not visible to this account)")
    v = items[0]
    print(json.dumps({"title": v["snippet"]["title"], "status": v["status"],
                      "processing": v.get("processingDetails", {}).get("processingStatus")}, indent=2))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("auth")
    sub.add_parser("whoami")
    up = sub.add_parser("upload")
    up.add_argument("file")
    up.add_argument("--title", required=True)
    up.add_argument("--description", default="")
    up.add_argument("--tags", default="")
    up.add_argument("--privacy", choices=["private", "unlisted", "public"], default="private")
    up.add_argument("--publish-at", help="RFC 3339 time; the video goes public then (implies private until)")
    up.add_argument("--category", default="22", help="22 People & Blogs (channel default), 10 Music")
    up.add_argument("--language", default="en")
    up.add_argument("--paid", action="store_true", help="declare 'includes paid promotion'")
    up.add_argument("--force", action="store_true")
    st = sub.add_parser("status")
    st.add_argument("video_id")
    sub.add_parser("schedule")
    args = ap.parse_args()
    {"auth": cmd_auth, "whoami": cmd_whoami, "upload": cmd_upload, "status": cmd_status,
     "schedule": cmd_schedule}[args.cmd](args)


if __name__ == "__main__":
    main()
