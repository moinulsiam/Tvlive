import json
import re
import urllib.request
import urllib.error
from datetime import datetime, timezone

CHANNELS_FILE = "channels.json"
PLAYLIST_FILE = "playlist.m3u"
USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/128.0.0.0 Safari/537.36"
)


def fetch_html(url: str) -> str:
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": USER_AGENT,
            "Accept-Language": "en-US,en;q=0.9",
        },
    )
    with urllib.request.urlopen(req, timeout=20) as resp:
        return resp.read().decode("utf-8", errors="ignore")


def normalize_handle_url(handle: str) -> str:
    h = handle.strip()
    if h.startswith("http://") or h.startswith("https://"):
        base = h.rstrip("/")
    else:
        if not h.startswith("@"):
            h = "@" + h
        base = f"https://www.youtube.com/{h}"
    return base


def extract_live_video_id_from_html(html: str) -> str | None:
    # 1) Canonical watch URL on /live page
    m_canon = re.search(
        r'<link[^>]+rel=["\']canonical["\'][^>]+href=["\']https?://(?:www\.)?youtube\.com/watch\?v=([a-zA-Z0-9_-]{11})["\']',
        html,
    )
    if m_canon:
        vid = m_canon.group(1)
        # Verify stream is actually live rather than a static channel page
        if '"isLiveNow":true' in html or '"isLive":true' in html:
            return vid

    # 2) Look for videoId inside playerResponse or live stream metadata
    for m in re.finditer(r'"videoId":"([a-zA-Z0-9_-]{11})"', html):
        vid = m.group(1)
        snippet = html[max(0, m.start() - 500): m.end() + 900]
        if '"isLiveNow":true' in snippet or ('"isLive":true' in snippet and '"style":"LIVE"' in snippet):
            return vid
        if '"label":{"simpleText":"LIVE"}' in snippet or '"style":"LIVE"' in snippet:
            return vid

    return None


def find_live_watch_url(handle: str) -> str | None:
    base = normalize_handle_url(handle)
    live_url = f"{base}/live"
    try:
        html = fetch_html(live_url)
        vid = extract_live_video_id_from_html(html)
        if vid:
            return f"https://www.youtube.com/watch?v={vid}"
    except Exception:
        pass

    streams_url = f"{base}/streams"
    try:
        s_html = fetch_html(streams_url)
        vid = extract_live_video_id_from_html(s_html)
        if vid:
            return f"https://www.youtube.com/watch?v={vid}"
    except Exception:
        pass

    return None


def main():
    with open(CHANNELS_FILE, "r", encoding="utf-8") as f:
        channels = json.load(f)

    now_str = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
    lines = ["#EXTM3U", f"# Updated: {now_str}"]

    for ch in channels:
        name = ch.get("name", "").strip()
        handle = ch.get("handle", "").strip()
        group = ch.get("group", "BD News").strip()
        logo = ch.get("logo", "").strip()

        if not handle:
            continue

        label = name if name else handle
        watch_url = find_live_watch_url(handle)
        if watch_url:
            extinf = f'#EXTINF:-1 tvg-id="{handle}" tvg-name="{label}" tvg-logo="{logo}" group-title="{group}",{label}'
            lines.append(extinf)
            lines.append(watch_url)
            print(f"[LIVE] {label} -> {watch_url}")
        else:
            print(f"[OFFLINE] {label} ({handle})")

    with open(PLAYLIST_FILE, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")

    print(f"Wrote {PLAYLIST_FILE} successfully.")


if __name__ == "__main__":
    main()
