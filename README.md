# Auto-Updating YouTube Live M3U Playlist

This repository automatically checks your configured YouTube Channel IDs every **12 hours** using GitHub Actions and updates `playlist.m3u`.

## How to Use on GitHub
1. Create a new **Public** repository on GitHub.
2. Upload all files from this ZIP (keeping `.github/workflows/update.yml` inside `.github/workflows/`).
3. Go to the **Actions** tab in your repository and enable workflows if prompted, then click **Run workflow** once to test immediately and generate `playlist.m3u`.
4. Open `playlist.m3u` in your GitHub repository and click **Raw** to copy the Raw URL.
5. Paste that **Raw URL** into your M3U IPTV app.

## Adding More Channels
Edit `channels.json` and add more objects with `"name"`, `"channel_id"`, `"group"`, and `"logo"`.
