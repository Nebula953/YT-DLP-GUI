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
VIDEO_CONTAINERS = ["Native (Default)", "mp4", "mkv", "webm", "mov", "avi", "flv"]
AUDIO_FORMATS = ["mp3", "m4a", "wav", "flac", "aac", "opus", "ogg"]

# Codec selections for advanced settings
VIDEO_CODECS = ["Any (Default)", "h264", "vp9", "av1", "hevc"]
AUDIO_CODECS = ["Any (Default)", "opus", "aac", "mp3", "vorbis"]

# Quality choices for video only format mapping
QUALITY_CHOICES_VIDEO_ONLY = {
    "Best / Max Quality": "bestvideo/best",
    "1440p (2K Video)": "bestvideo[height<=1440]/best[height<=1440]",
    "1080p (Full HD)": "bestvideo[height<=1080]/best[height<=1080]",
    "720p (HD Video)": "bestvideo[height<=720]/best[height<=720]",
    "480p (SD Video)": "bestvideo[height<=480]/best[height<=480]",
    "Worst / Save Data": "worstvideo/worst"
}

# Bandwidth throttling choices mapping to bytes per second
SPEED_LIMIT_CHOICES = {
    "Unlimited": None,
    "50 KB/s": 50 * 1024,
    "100 KB/s": 100 * 1024,
    "500 KB/s": 500 * 1024,
    "1 MB/s": 1024 * 1024,
    "5 MB/s": 5 * 1024 * 1024,
    "10 MB/s": 10 * 1024 * 1024
}

def get_default_download_dir():
    """Returns the user's Downloads directory, falling back to the current directory."""
    downloads = os.path.expanduser("~/Downloads")
    if os.path.isdir(downloads):
        return downloads
    return os.getcwd()

