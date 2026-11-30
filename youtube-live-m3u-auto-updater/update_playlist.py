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


def extract_channel_title(html: str, fallback: str) -> str:
    # Try og:title or <title>
    m = re.search(r'<meta[^>]+property=["\']og:title["\'][^>]+content=["\']([^"\']+)["\']', html)
    if m:
        title = m.group(1).strip()
        if title and title.lower() != "youtube":
            return title
    m2 = re.search(r"<title>(.*?)</title>", html, re.DOTALL | re.IGNORECASE)
    if m2:
        t = re.sub(r"\s+", " ", m2.group(1)).replace("- YouTube", "").strip()
        if t:
            return t
    return fallback


def find_live_video_id(channel_id: str) -> tuple[str | None, str]:
    """
    Checks https://www.youtube.com/channel/<ID>/live for an active live stream.
    Returns (video_id, channel_name_hint).
    """
    live_url = f"https://www.youtube.com/channel/{channel_id}/live"
    html = fetch_html(live_url)
    title_hint = extract_channel_title(html, channel_id)

    # Look for canonical watch URL or videoId in ytInitialPlayerResponse
    canonical_match = re.search(r'<link[^>]+rel=["\']canonical["\'][^>]+href=["\']https?://www\.youtube\.com/watch\?v=([a-zA-Z0-9_-]{11})["\']', html)
    is_live_now = (
        '"isLive":true' in html
        or '"isLiveNow":true' in html
        or '"badging":{"badgeRenderer":{"label":{"simpleText":"LIVE"}' in html
        or 'LIVE' in html and '"style":"LIVE"' in html
    )

    vid_match = re.search(r'"videoId":"([a-zA-Z0-9_-]{11})"', html)
    video_id = canonical_match.group(1) if canonical_match else (vid_match.group(1) if vid_match else None)

    if video_id and is_live_now:
        return video_id, title_hint

    # Fallback: check /streams tab for an active LIVE badge
    streams_url = f"https://www.youtube.com/channel/{channel_id}/streams"
    try:
        s_html = fetch_html(streams_url)
        # Look for videoId near LIVE badge
        for m in re.finditer(r'"videoId":"([a-zA-Z0-9_-]{11})"', s_html):
            candidate = m.group(1)
            window = s_html[max(0, m.start() - 400): m.end() + 800]
            if '"label":{"simpleText":"LIVE"}' in window or '"style":"LIVE"' in window:
                return candidate, title_hint
    except Exception:
        pass

    return None, title_hint


def main():
    with open(CHANNELS_FILE, "r", encoding="utf-8") as f:
        channels = json.load(f)

    now_str = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
    lines = ["#EXTM3U", f"# Updated: {now_str}"]

    for ch in channels:
        ch_id = ch.get("channel_id", "").strip()
        default_name = ch.get("name", ch_id).strip()
        group = ch.get("group", "YouTube Live").strip()
        logo = ch.get("logo", "").strip()

        if not ch_id:
            continue

        try:
            video_id, title_hint = find_live_video_id(ch_id)
            display_name = default_name
            if default_name.lower().startswith("channel ") and title_hint and title_hint != ch_id:
                display_name = title_hint

            if video_id:
                watch_url = f"https://www.youtube.com/watch?v={video_id}"
                extinf = f'#EXTINF:-1 tvg-id="{ch_id}" tvg-name="{display_name}" tvg-logo="{logo}" group-title="{group}",{display_name} (LIVE)'
                lines.append(extinf)
                lines.append(watch_url)
                print(f"[LIVE] {display_name} ({ch_id}) -> {watch_url}")
            else:
                print(f"[OFFLINE] {display_name} ({ch_id}) - No active live stream found.")
        except (urllib.error.URLError, TimeoutError, Exception) as exc:
            print(f"[ERROR] {default_name} ({ch_id}) -> {exc}")

    with open(PLAYLIST_FILE, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")

    print(f"Wrote {PLAYLIST_FILE} successfully.")


if __name__ == "__main__":
    main()
