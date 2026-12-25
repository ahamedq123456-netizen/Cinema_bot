#!/usr/bin/env python3
"""بوت إشعارات أفلام Scene Cinemas على تيليجرام.

بيفحص صفحة السينما، يقارن الأفلام المعروضة بآخر مرة،
ويبعت رسالة تيليجرام لو ظهر فيلم جديد.
لو SEND_LIST=1 يبعت قائمة الأفلام المعروضة دلوقتي كلها ولينكاتها.

التشغيل:
TOKEN=... CHAT_ID=... python3 check.py
من غير TOKEN/CHAT_ID بيشتغل في وضع التجربة (dry-run) ويطبع الرسالة بس.
"""
import json
import os
import re
import sys
import urllib.request
from pathlib import Path

CINEMA_URL = os.environ.get("CINEMA_URL", "https://scenecinemas.com/english/cfc")
STATE_FILE = Path(__file__).with_name("seen.json")
TOKEN = os.environ.get("TOKEN", "").strip()
CHAT_ID = os.environ.get("CHAT_ID", "").strip()
SEND_LIST = os.environ.get("SEND_LIST", "").strip() == "1"


def fetch_movies(url=CINEMA_URL):
    """يرجع dict {slug: {title, url}} للأفلام الموجودة في الصفحة."""
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    html = urllib.request.urlopen(req, timeout=30).read().decode("utf-8", "ignore")
    movies = {}

    def key_of(title):
        return re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")

    for slug, murl, title in re.findall(
        r'"slug":"([^"]+)","url":"([^"]+)","title":"([^"]+)"', html
    ):
        movies[key_of(title)] = {"title": title, "url": murl.replace("\\/", "/")}
    for title in re.findall(r'"title":"([^"]{2,80})"', html):
        movies.setdefault(key_of(title), {"title": title, "url": url})
    return movies


def load_seen():
    if STATE_FILE.exists():
        return json.loads(STATE_FILE.read_text(encoding="utf-8"))
    return None


def save_seen(movies):
    STATE_FILE.write_text(
        json.dumps(movies, ensure_ascii=False, indent=1), encoding="utf-8"
    )


def send_telegram(text):
    if not TOKEN or not CHAT_ID:
        print("[dry-run] الرسالة اللي كانت هتتبعت:\n" + text)
        return False
    data = json.dumps({"chat_id": CHAT_ID, "text": text}).encode()
    req = urllib.request.Request(
        f"https://api.telegram.org/bot{TOKEN}/sendMessage",
        data=data,
        headers={"Content-Type": "application/json"},
    )
    urllib.request.urlopen(req, timeout=30).read()
    return True


def main():
    movies = fetch_movies()
    if not movies:
        print("ما لقيناش أفلام في الصفحة، يمكن الموقع غيّر شكله.")
        return 1
    if SEND_LIST:
        lines = [f"🎬 الأفلام المعروضة دلوقتي في Scene Cinemas ({len(movies)} فيلم):"]
        for m in movies.values():
            lines.append(f"\n🍿 {m['title']}\n{m['url']}")
        send_telegram("\n".join(lines))
        save_seen(movies)
        print(f"اتبعت قائمة بـ {len(movies)} فيلم.")
        return 0
    seen = load_seen()
    if seen is None:
        save_seen(movies)
        print(f"أول تشغيل: اتسجل {len(movies)} فيلم كأساس، من غير إشعارات.")
        for m in movies.values():
            print(" -", m["title"])
        return 0
    new = {k: v for k, v in movies.items() if k not in seen}
    if not new:
        print(f"مفيش أفلام جديدة. المعروض دلوقتي {len(movies)} فيلم.")
        return 0
    lines = ["🎬 فيلم جديد نزل في السينما!"]
    for m in new.values():
        lines.append(f"\n🍿 {m['title']}\n{m['url']}")
    send_telegram("\n".join(lines))
    save_seen(movies)
    print(f"اتبعت إشعار بـ {len(new)} فيلم جديد.")
    return 0
    
if __name__ == "__main__":
    sys.exit(main())
