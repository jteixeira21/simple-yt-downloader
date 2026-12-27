"""
Simple YT Downloader
--------------------
A small, unofficial desktop window for yt-dlp. Not affiliated with YouTube or Google.
Paste a link, pick MP3 or MP4, pick a folder, press Download.

Double-click this file to run it (needs Python 3 from python.org).
The first run installs what it needs automatically (yt-dlp + ffmpeg), so give it a minute.

EASY THINGS TO CUSTOMIZE are in the SETTINGS block just below.
"""

import json
import os
import subprocess
import sys
import sysconfig
import threading
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

# ----------------------------------------------------------------------------
# SETTINGS - change these to taste
# ----------------------------------------------------------------------------
DEFAULT_FOLDER = os.path.join(os.path.expanduser("~"), "Downloads")  # where files are saved
DEFAULT_FORMAT = "mp3"            # "mp3" or "mp4"
DEFAULT_VIDEO_QUALITY = "1080p"   # "Best", "1080p", "720p", "480p", "360p"
MP3_BITRATE = "192"               # "128", "192", "256" or "320" (bigger = better sound, bigger file)
FILE_NAME = "%(title)s.%(ext)s"   # e.g. "%(uploader)s - %(title)s.%(ext)s"
REMEMBER_LAST_CHOICES = True      # remember folder / format / quality between runs
# ----------------------------------------------------------------------------

APP_NAME = "Simple YT Downloader"
HERE = os.path.dirname(os.path.abspath(__file__))
SETTINGS_FILE = os.path.join(HERE, "downloader_settings.json")
QUALITIES = ["Best", "1080p", "720p", "480p", "360p"]
NO_WINDOW = 0x08000000 if os.name == "nt" else 0


def python_exe():
    """pythonw.exe has no console; use python.exe next to it for pip if it exists."""
    exe = sys.executable or "python"
    folder, name = os.path.split(exe)
    if name.lower().startswith("pythonw"):
        plain = os.path.join(folder, name.lower().replace("pythonw", "python"))
        if os.path.exists(plain):
            return plain
    return exe


def add_scripts_to_path():
    """Tools installed by pip (like deno) land in a Scripts folder that may not be on PATH."""
    extra = []
    for scheme in (None, "nt_user" if os.name == "nt" else "posix_user"):
        try:
            p = sysconfig.get_path("scripts", scheme) if scheme else sysconfig.get_path("scripts")
            if p and os.path.isdir(p):
                extra.append(p)
        except Exception:
            pass
    if extra:
        os.environ["PATH"] = os.pathsep.join(extra + [os.environ.get("PATH", "")])


def pip_install(packages, upgrade=False):
    cmd = [python_exe(), "-m", "pip", "install", "--disable-pip-version-check", "--quiet"]
    if upgrade:
        cmd.append("--upgrade")
    result = subprocess.run(cmd + packages, capture_output=True, text=True, creationflags=NO_WINDOW)
    return result.returncode == 0, (result.stderr or result.stdout or "").strip()[-600:]


def parse_time(text):
    """'90', '1:30' or '1:02:03' -> seconds. Empty -> None. Bad input raises ValueError."""
    text = (text or "").strip()
    if not text:
        return None
    parts = text.split(":")
    if len(parts) > 3 or not all(p.strip().replace(".", "", 1).isdigit() for p in parts):
        raise ValueError(f"'{text}' is not a time. Use 1:30 or 90 (seconds).")
    seconds = 0.0
    for p in parts:
        seconds = seconds * 60 + float(p)
    return seconds


def build_options(fmt, quality, folder, start, end, ffmpeg_path, hook):
    """Turn the choices on screen into yt-dlp options."""
    opts = {
        "outtmpl": os.path.join(folder, FILE_NAME),
        "noplaylist": True,          # a link inside a playlist downloads just that one video
        "quiet": True,
        "no_warnings": True,
        "progress_hooks": [hook],
        "windowsfilenames": True,
    }
    if ffmpeg_path:
        opts["ffmpeg_location"] = ffmpeg_path
    if fmt == "mp3":
        opts["format"] = "bestaudio/best"
        opts["postprocessors"] = [{"key": "FFmpegExtractAudio", "preferredcodec": "mp3",
                                   "preferredquality": MP3_BITRATE}]
    else:
        limit = "" if quality == "Best" else f"[height<={quality.rstrip('p')}]"
        opts["format"] = (f"bv*{limit}[ext=mp4]+ba[ext=m4a]/b{limit}[ext=mp4]/"
                          f"bv*{limit}+ba/b{limit}/b")
        opts["merge_output_format"] = "mp4"
    if start is not None or end is not None:
        from yt_dlp.utils import download_range_func
        opts["download_ranges"] = download_range_func(None, [(start or 0, end if end is not None else float("inf"))])
        opts["force_keyframes_at_cuts"] = True
    return opts


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title(APP_NAME)
        self.resizable(False, False)
        self.ffmpeg_path = None
        self.busy = False
        saved = self.load_settings()

        pad = {"padx": 10, "pady": 6}
        frame = ttk.Frame(self, padding=14)
        frame.grid()

        ttk.Label(frame, text="Video link").grid(row=0, column=0, sticky="w", **pad)
        self.url = tk.StringVar()
        entry = ttk.Entry(frame, textvariable=self.url, width=52)
        entry.grid(row=0, column=1, columnspan=2, sticky="we", **pad)
        ttk.Button(frame, text="Paste", command=self.paste).grid(row=0, column=3, **pad)
        entry.focus_set()

        ttk.Label(frame, text="Save as").grid(row=1, column=0, sticky="w", **pad)
        self.fmt = tk.StringVar(value=saved.get("format", DEFAULT_FORMAT))
        box = ttk.Frame(frame)
        box.grid(row=1, column=1, sticky="w", **pad)
        ttk.Radiobutton(box, text="MP3 (audio)", value="mp3", variable=self.fmt, command=self.format_changed).pack(side="left")
        ttk.Radiobutton(box, text="MP4 (video)", value="mp4", variable=self.fmt, command=self.format_changed).pack(side="left", padx=12)
        self.quality = tk.StringVar(value=saved.get("quality", DEFAULT_VIDEO_QUALITY))
        self.quality_box = ttk.Combobox(frame, textvariable=self.quality, values=QUALITIES, width=8, state="readonly")
        self.quality_box.grid(row=1, column=2, sticky="w", **pad)

        ttk.Label(frame, text="Save to").grid(row=2, column=0, sticky="w", **pad)
        self.folder = tk.StringVar(value=saved.get("folder", DEFAULT_FOLDER))
        ttk.Entry(frame, textvariable=self.folder, width=52).grid(row=2, column=1, columnspan=2, sticky="we", **pad)
        ttk.Button(frame, text="Browse", command=self.browse).grid(row=2, column=3, **pad)

        ttk.Label(frame, text="Only part of it?").grid(row=3, column=0, sticky="w", **pad)
        trim = ttk.Frame(frame)
        trim.grid(row=3, column=1, columnspan=3, sticky="w", **pad)
        self.start, self.end = tk.StringVar(), tk.StringVar()
        ttk.Label(trim, text="from").pack(side="left")
        ttk.Entry(trim, textvariable=self.start, width=8).pack(side="left", padx=6)
        ttk.Label(trim, text="to").pack(side="left")
        ttk.Entry(trim, textvariable=self.end, width=8).pack(side="left", padx=6)
        ttk.Label(trim, text="e.g. 0:30 to 2:15 - leave empty for the whole thing", foreground="#666").pack(side="left", padx=6)

        self.button = ttk.Button(frame, text="Download", command=self.start_download)
        self.button.grid(row=4, column=1, sticky="we", **pad)
        ttk.Button(frame, text="Open folder", command=self.open_folder).grid(row=4, column=2, sticky="w", **pad)
        ttk.Button(frame, text="Update", command=self.update_tools).grid(row=4, column=3, **pad)

        self.bar = ttk.Progressbar(frame, maximum=100, length=520)
        self.bar.grid(row=5, column=0, columnspan=4, sticky="we", **pad)
        self.status = tk.StringVar(value="Getting ready...")
        ttk.Label(frame, textvariable=self.status, wraplength=520, justify="left").grid(row=6, column=0, columnspan=4, sticky="w", **pad)

        self.bind("<Return>", lambda _e: self.start_download())
        self.protocol("WM_DELETE_WINDOW", self.close)
        self.format_changed()
        self.set_busy(True)
        threading.Thread(target=self.setup, daemon=True).start()

    # ---------- small helpers ----------
    def say(self, text):
        self.after(0, self.status.set, text)

    def set_busy(self, busy):
        self.busy = busy
        self.after(0, lambda: self.button.config(state="disabled" if busy else "normal"))

    def format_changed(self):
        self.quality_box.config(state="readonly" if self.fmt.get() == "mp4" else "disabled")

    def paste(self):
        try:
            self.url.set(self.clipboard_get().strip())
        except tk.TclError:
            pass

    def browse(self):
        picked = filedialog.askdirectory(initialdir=self.folder.get() or DEFAULT_FOLDER, parent=self)
        if picked:
            self.folder.set(os.path.normpath(picked))

    def open_folder(self):
        folder = self.folder.get()
        if os.path.isdir(folder):
            if os.name == "nt":
                os.startfile(folder)
            else:
                subprocess.Popen(["xdg-open" if sys.platform != "darwin" else "open", folder])

    def load_settings(self):
        if not REMEMBER_LAST_CHOICES:
            return {}
        try:
            with open(SETTINGS_FILE, encoding="utf-8") as f:
                return json.load(f)
        except (OSError, ValueError):
            return {}

    def save_settings(self):
        if not REMEMBER_LAST_CHOICES:
            return
        try:
            with open(SETTINGS_FILE, "w", encoding="utf-8") as f:
                json.dump({"format": self.fmt.get(), "quality": self.quality.get(), "folder": self.folder.get()}, f, indent=2)
        except OSError:
            pass

    def close(self):
        self.save_settings()
        self.destroy()

    # ---------- first-run setup ----------
    def setup(self):
        add_scripts_to_path()
        try:
            import yt_dlp  # noqa: F401
        except ImportError:
            self.say("First run: installing the downloader (about a minute)...")
            ok, err = pip_install(["yt-dlp[default]"])
            if not ok:
                self.say("Couldn't install yt-dlp. Check your internet and reopen.\n" + err)
                return
        try:
            import imageio_ffmpeg
        except ImportError:
            self.say("First run: installing the converter (ffmpeg)...")
            ok, err = pip_install(["imageio-ffmpeg"])
            if not ok:
                self.say("Couldn't install ffmpeg. Check your internet and reopen.\n" + err)
                return
            import imageio_ffmpeg
        try:
            self.ffmpeg_path = imageio_ffmpeg.get_ffmpeg_exe()
        except Exception as e:
            self.say(f"ffmpeg isn't available ({e}). MP3 and trimming won't work.")
        # YouTube needs a small JavaScript helper these days; install it quietly if missing.
        from shutil import which
        if not which("deno"):
            pip_install(["deno"])
            add_scripts_to_path()
        self.say("Ready. Paste a link and press Download.")
        self.set_busy(False)

    def update_tools(self):
        if self.busy:
            return
        self.set_busy(True)
        self.say("Updating the downloader...")

        def job():
            ok, err = pip_install(["yt-dlp[default]"], upgrade=True)
            self.say("Updated. Close and reopen this window to use the new version." if ok else "Update failed:\n" + err)
            self.set_busy(False)
        threading.Thread(target=job, daemon=True).start()

    # ---------- downloading ----------
    def start_download(self):
        if self.busy:
            return
        url = self.url.get().strip()
        folder = self.folder.get().strip()
        if not url.lower().startswith(("http://", "https://")):
            messagebox.showinfo(APP_NAME, "Paste a link first (it should start with https://).", parent=self)
            return
        try:
            start, end = parse_time(self.start.get()), parse_time(self.end.get())
            if start is not None and end is not None and end <= start:
                raise ValueError("The 'to' time has to be after the 'from' time.")
            os.makedirs(folder, exist_ok=True)
        except (ValueError, OSError) as e:
            messagebox.showinfo(APP_NAME, str(e), parent=self)
            return
        self.save_settings()
        self.set_busy(True)
        self.bar["value"] = 0
        self.say("Starting...")
        args = (url, self.fmt.get(), self.quality.get(), folder, start, end)
        threading.Thread(target=self.download, args=args, daemon=True).start()

    def hook(self, d):
        if d.get("status") == "downloading":
            total = d.get("total_bytes") or d.get("total_bytes_estimate") or 0
            done = d.get("downloaded_bytes") or 0
            if total:
                pct = done * 100 / total
                self.after(0, lambda: self.bar.config(value=pct))
                self.say(f"Downloading... {pct:.0f}%")
            else:
                self.say(f"Downloading... {done / 1048576:.1f} MB")
        elif d.get("status") == "finished":
            self.after(0, lambda: self.bar.config(value=100))
            self.say("Converting...")

    def download(self, url, fmt, quality, folder, start, end):
        try:
            import yt_dlp
            opts = build_options(fmt, quality, folder, start, end, self.ffmpeg_path, self.hook)
            with yt_dlp.YoutubeDL(opts) as ydl:
                info = ydl.extract_info(url, download=True)
            title = (info or {}).get("title", "your file")
            self.say(f"Done: {title}.{fmt}\nSaved in {folder}")
        except Exception as e:
            msg = str(e).replace("ERROR: ", "")
            self.say(f"That didn't work: {msg[:300]}\nIf this keeps happening, press Update and try again.")
        finally:
            self.set_busy(False)


if __name__ == "__main__":
    App().mainloop()
