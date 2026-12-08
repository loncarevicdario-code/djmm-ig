#!/usr/bin/env python3
"""Objavi današnju objavu iz queue/ na Instagram (Instagram API with Instagram Login).

Tok: queue/<datum>.json + queue/<datum>.jpg  ->  objava  ->  posted/<datum>.json + posted/<datum>.jpg

Okolišne varijable:
  IG_ACCESS_TOKEN  (obavezno, GitHub Secret)
  IG_USER_ID       (obavezno, GitHub Secret)
  DRY_RUN=true     samo provjeri i ispiši, ne objavljuj
  POST_DATE        YYYY-MM-DD, zadano je današnji datum u Europe/Zagreb
  IG_API_VERSION   zadano v23.0
"""
import datetime as dt
import json
import os
import shutil
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parent.parent
QUEUE = ROOT / "queue"
POSTED = ROOT / "posted"
API = f"https://graph.instagram.com/{os.environ.get('IG_API_VERSION', 'v23.0')}"
REPO = os.environ.get("GITHUB_REPOSITORY", "loncarevicdario-code/djmm-ig")
# SHA je nepromjenjiv pa nema problema s kešom; inače padamo na granu.
REF = os.environ.get("GITHUB_SHA") or os.environ.get("GITHUB_REF_NAME") or "main"


def die(msg):
    print(f"::error::{msg}")
    sys.exit(1)


def call(method, url, params):
    if method == "GET":
        req = urllib.request.Request(url + "?" + urllib.parse.urlencode(params))
    else:
        req = urllib.request.Request(url, data=urllib.parse.urlencode(params).encode(), method="POST")
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        die(f"Instagram API greška {e.code}: {e.read().decode(errors='replace')}")
    except urllib.error.URLError as e:
        die(f"Mrežna greška: {e}")


def validate(post, image_path):
    caption = (post.get("caption") or "").strip()
    if not caption:
        die("Opis je prazan.")
    if len(caption) > 2200:
        die(f"Opis ima {len(caption)} znakova (max 2200).")
    tags = [w for w in caption.split() if w.startswith("#")]
    if len(tags) > 30:
        die(f"Opis ima {len(tags)} hashtagova (max 30).")
    if not image_path.is_file():
        die(f"Slika ne postoji: {image_path.name}")
    data = image_path.read_bytes()
    if data[:3] != b"\xff\xd8\xff":
        die("Slika mora biti JPEG (Instagram API ne prihvaća PNG).")
    if len(data) > 8 * 1024 * 1024:
        die("Slika je veća od 8 MB.")
    return caption


def check_url(url):
    req = urllib.request.Request(url, method="HEAD")
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return r.status == 200
    except Exception:
        return False


def main():
    today = os.environ.get("POST_DATE") or dt.datetime.now(ZoneInfo("Europe/Zagreb")).date().isoformat()
    dry = os.environ.get("DRY_RUN", "false").lower() == "true"

    if (POSTED / f"{today}.json").exists():
        print(f"Objava za {today} je već objavljena, preskačem.")
        return

    meta = QUEUE / f"{today}.json"
    if not meta.is_file():
        die(f"Nema pripremljene objave za {today} (queue/{today}.json).")

    post = json.loads(meta.read_text(encoding="utf-8"))
    image_path = QUEUE / post.get("image", f"{today}.jpg")
    caption = validate(post, image_path)
    image_url = f"https://raw.githubusercontent.com/{REPO}/{REF}/queue/{urllib.parse.quote(image_path.name)}"

    print(f"Datum: {today}\nSlika: {image_url}\nOpis ({len(caption)} znakova):\n{caption}\n")
    if dry:
        print("DRY_RUN: validacija prošla, ništa nije objavljeno.")
        return

    if not check_url(image_url):
        die("Slika nije javno dostupna na raw.githubusercontent.com (je li repo javan i je li commit pushan?).")

    token = os.environ.get("IG_ACCESS_TOKEN") or die("Nedostaje IG_ACCESS_TOKEN.")
    uid = os.environ.get("IG_USER_ID") or die("Nedostaje IG_USER_ID.")

    container = call("POST", f"{API}/{uid}/media",
                     {"image_url": image_url, "caption": caption, "access_token": token})["id"]

    for _ in range(30):
        st = call("GET", f"{API}/{container}", {"fields": "status_code,status", "access_token": token})
        code = st.get("status_code")
        if code == "FINISHED":
            break
        if code in ("ERROR", "EXPIRED"):
            die(f"Obrada slike nije uspjela: {st}")
        time.sleep(4)
    else:
        die("Istekao timeout čekajući obradu slike.")

    media_id = call("POST", f"{API}/{uid}/media_publish",
                    {"creation_id": container, "access_token": token})["id"]
    info = call("GET", f"{API}/{media_id}", {"fields": "permalink", "access_token": token})
    print(f"Objavljeno: {info.get('permalink', media_id)}")

    POSTED.mkdir(exist_ok=True)
    record = {
        "date": today,
        "media_id": media_id,
        "permalink": info.get("permalink"),
        "image": image_path.name,
        "caption": caption,
        "published_at": dt.datetime.now(dt.timezone.utc).isoformat(),
    }
    (POSTED / f"{today}.json").write_text(json.dumps(record, ensure_ascii=False, indent=2), encoding="utf-8")
    shutil.move(str(image_path), str(POSTED / image_path.name))
    meta.unlink()


if __name__ == "__main__":
    main()
