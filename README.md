# Simple YT Downloader

A tiny desktop window for downloading videos as **MP3** or **MP4**. Paste a link, pick a format and folder, and press Download.

I made this for myself because I wanted something simple without ads, sketchy websites or command lines. Feel free to use it.

> **Unofficial.** This is a personal project. It's not affiliated with or endorsed by YouTube or Google. It's just a simple window on top of the open-source [yt-dlp](https://github.com/yt-dlp/yt-dlp) tool, which does the actual downloading.

## Features

- MP3 (audio) or MP4 (video), with a quality picker (Best / 1080p / 720p / 480p / 360p)
- Trim: download only part of a video (e.g. `0:30` to `2:15`)
- Remembers your folder, format and quality
- Sets itself up: the first run installs yt-dlp and ffmpeg automatically
- **Update** button for when YouTube changes something and downloads stop working
- Works with many other sites that yt-dlp supports

## Install (Windows)

1. Install **Python 3** from [python.org](https://www.python.org/downloads/). During setup, tick **"Add python.exe to PATH"**.
2. Download this repo (green **Code** button → **Download ZIP**) and unzip it anywhere.
3. Double-click **`Start Downloader.bat`**.

The first launch takes about a minute while it installs its tools. After that it opens instantly.

It also runs on Mac and Linux: run `python3 youtube_downloader.pyw` (Python needs Tkinter).

## Customize

Open `youtube_downloader.pyw` in any text editor. The **SETTINGS** block at the top lets you change the default folder, format, video quality, MP3 bitrate and file-name pattern.

## Privacy

- Nothing is collected or sent anywhere except to the site you download from.
- Your choices are saved in `downloader_settings.json` next to the script, on your PC only. That file is ignored by git, so it won't be uploaded if you fork this repo.

## Use responsibly

Only download content you own, that is freely licensed, or that you have permission to download. Respect copyright and the terms of the sites you use.

## Credits

- [yt-dlp](https://github.com/yt-dlp/yt-dlp): the downloader
- [imageio-ffmpeg](https://github.com/imageio/imageio-ffmpeg): provides ffmpeg for converting and trimming

## License

[MIT](LICENSE) (this script only; yt-dlp and ffmpeg have their own licenses)
