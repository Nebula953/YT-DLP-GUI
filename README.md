# yt-dlp GUI Download Manager

A modern, responsive graphical user interface for `yt-dlp` built with Python and `CustomTkinter`. It allows downloading multiple videos or audio tracks simultaneously with features like live speed, ETA indicators, real-time logging, and extensive configuration options.

![GUI Mockup](https://raw.githubusercontent.com/yt-dlp/yt-dlp/master/Cargo.png) <!-- Just as a visual element, or user can run the app directly -->

## Features

- **Modern Dark-Mode Interface**: Styled using `CustomTkinter` following clean design standards.
- **Responsive Threading Model**: The UI never freezes or stutters during downloads; all yt-dlp operations run on a background worker thread.
- **Batch Download Queue**: Input multiple links at once (or import from a text file) and monitor status (Pending, Downloading, Completed, Failed).
- **Quality & Format Controls**:
  - Download High-Definition Videos (Max, 2K, 1080p, 720p, 480p).
  - Extract Audio-Only tracks in various formats (MP3, M4A, WAV, FLAC).
  - Select container types (MP4, MKV, WEBM).
- **Post-Processing Options**:
  - Embed media metadata tags.
  - Embed video thumbnail as audio cover art.
  - Write and embed subtitles.
  - Fail-safe options like ignoring download errors to keep processing playlists.
- **Logs Terminal**: Integrated, scrollable logs box that mirrors output from the running `yt-dlp` download engine. Can be exported or cleared.

## Prerequisites

Make sure you have Python 3 and `ffmpeg` installed on your machine.
For Linux (Debian/Ubuntu), you can install `ffmpeg` using:
```bash
sudo apt install ffmpeg
```

## Running the Application

A virtual environment (`venv`) has already been configured with `yt-dlp` and `customtkinter`.

To start the application, run:
```bash
./venv/bin/python main.py
```

## How It Works

- The GUI accepts input from text areas, dropdowns, and checkboxes.
- Clicking **Start Download** parses the input URLs, adds them to the scrollable table queue, builds the yt-dlp options dictionary, and triggers a background worker thread.
- The worker thread communicates back to the Tkinter GUI thread via a thread-safe `queue.Queue`.
- The main GUI loop polls the queue every 100ms and updates progress bars, speeds, ETAs, row states, and logs safely.
- Pressing **Cancel / Stop** sets a cancellation flag which intercepts the next chunk download inside the yt-dlp progress hooks and cleanly terminates the operation.
