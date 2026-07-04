"""
Configuration options, constants, and settings presets for the yt-dlp GUI app.
"""

import os

APP_TITLE = "yt-dlp GUI Download Manager"
WINDOW_GEOMETRY = "1100x750"
MIN_WINDOW_SIZE = (1000, 650)

# Color values for the download queue item status display
COLOR_PENDING = "#B5B5B5"
COLOR_DOWNLOADING = "#1A85FF"
COLOR_COMPLETED = "#2EA043"
COLOR_FAILED = "#DA3633"
COLOR_CANCELLED = "#DA3633"

# Mapping of UI friendly labels to yt-dlp formats selection strings
QUALITY_CHOICES = {
    "Best / Max Quality": "bestvideo+bestaudio/best",
    "1440p (2K Video)": "bestvideo[height<=1440]+bestaudio/best[height<=1440]",
    "1080p (Full HD)": "bestvideo[height<=1080]+bestaudio/best[height<=1080]",
    "720p (HD Video)": "bestvideo[height<=720]+bestaudio/best[height<=720]",
    "480p (SD Video)": "bestvideo[height<=480]+bestaudio/best[height<=480]",
    "Worst / Save Data": "worstvideo+worstaudio/worst"
}

# Supported containers and output format codecs
VIDEO_CONTAINERS = ["mp4", "mkv", "webm"]
AUDIO_FORMATS = ["mp3", "m4a", "wav", "flac"]

def get_default_download_dir():
    """Returns the user's Downloads directory, falling back to the current directory."""
    downloads = os.path.expanduser("~/Downloads")
    if os.path.isdir(downloads):
        return downloads
    return os.getcwd()
