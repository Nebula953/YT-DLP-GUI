# yt-dlp GUI Download Manager

A modern, fast, and feature-rich desktop graphical interface for `yt-dlp` built with Python 3 and `CustomTkinter`. It allows downloading multiple video and audio streams simultaneously with live progress tracking, queue management, and advanced post-processing options.

---

## 🚀 GUI vs. CLI Comparison

While the original `yt-dlp` is a highly powerful command-line tool, it has a steep learning curve due to dozens of flags. Below is a comparison of how this GUI client optimizes the experience:

| Feature | Original `yt-dlp` (CLI) | yt-dlp GUI Download Manager |
| :--- | :--- | :--- |
| **User Interface** | Terminal-only commands and console logs | Clean, responsive dark-mode GUI widgets |
| **Command Memorization**| Required (e.g. `yt-dlp -x --audio-format mp3 -o ...`)| Zero. Configured via simple segmented buttons and dropdown menus |
| **Batch Downloading** | Scripting/text list files required (`-a` flag) | Paste multiple URLs directly into the UI text box |
| **Active Queue Tracking**| Prints scrolling terminal output | Scrollable list showing title, size, status, and progress % for each URL |
| **Progress Metrics** | Console progress bar updates line-by-line | Large visual progress bar, real-time Speed, and ETA gauges |
| **Output Directories** | Manual path typing or template strings | Native folder dialogue browser (`Browse` button) |
| **Post-Processing Checks**| Manual flag checking for metadata and covers | Direct checkboxes for embedding metadata, cover art, and subtitles |
| **Runtime Resilience** | Aborts playlist download on bad links unless specified| Scans finished items, alerts on failure, and offers a **one-click Retry** for failed URLs |
| **System Prerequisites** | Fails during download if `ffmpeg` is missing | Checks for `ffmpeg` at startup, showing popup errors and disabling downloads |

---

## ✨ Features

*   **Multi-Threaded Execution**: All downloads run on a background worker thread. The UI remains fully responsive (never freezes or stutters).
*   **Failed Tasks Verification**: Scans the download queue upon completion. If any tasks fail, it prompts you to **retry failed tasks with a single click**.
*   **Automatic Temp-file Cleanups**: Embedded thumbnails (`.webp` / `.jpg` images) are automatically deleted from your output directory once successfully written to the media container.
*   **Video & Audio Modes**:
    *   **Video Mode**: Adjust quality presets (Max, 2K, 1080p, 720p, etc.) and merge container format (`mp4`, `mkv`, `webm`).
    *   **Audio Mode**: Extract high-quality audio files using codecs like `mp3`, `m4a`, `wav`, or `flac`.
*   **Checklist Flags**: Embed metadata tags, download/embed subtitles, and skip broken links in batches.
*   **Console logs terminal**: View real-time logs from the `yt-dlp` engine. Supports clearing and exporting logs to text files.
*   **Startup Verification**: Scans the environment at launch to alert you if prerequisites are missing.

---

## 🛠️ Prerequisites

1.  **Python 3.7+** is required.
2.  **FFmpeg** must be installed on your system. It is required for merging high-quality streams and converting file codecs.
    *   **Ubuntu/Debian**: `sudo apt install ffmpeg`
    *   **macOS**: `brew install ffmpeg`
    *   **Windows**: Download from [FFmpeg Official site](https://ffmpeg.org/download.html) and add its `/bin` directory to your system Environment `PATH`.

---

## 📦 Installation & Setup

1.  **Clone this repository**:
    ```bash
    git clone https://github.com/your-username/yt-dlp-gui.git
    cd yt-dlp-gui
    ```

2.  **Set up a virtual environment (Recommended)**:
    ```bash
    python3 -m venv venv
    source venv/bin/activate  # On Windows: venv\Scripts\activate
    ```

3.  **Install dependencies**:
    ```bash
    pip install -r requirements.txt
    ```

4.  **Run the application**:
    ```bash
    python3 main.py
    ```

---

## 📂 Project Structure

The project has been refactored into a highly structured, modular package layout:

```text
yt-dlp-gui/
├── main.py                 # Lightweight application entrypoint
├── requirements.txt        # PIP dependencies file
├── .gitignore              # Files to ignore in git version control
└── ytdlp_gui/              # Main application source package
    ├── __init__.py         # Package level initialization
    ├── config.py           # Window dimensions, color codes, presets & directories
    ├── utils.py            # System checks (ffmpeg / yt-dlp scanner)
    ├── downloader.py       # Background worker thread & options builders
    └── ui.py               # CustomTkinter interface frames, widgets & poller
```

---

## 🔧 How It Works Under The Hood

*   **Thread Safety**: Tkinter is not thread-safe. To prevent crashes, `ytdlp_gui/downloader.py` runs `yt-dlp` inside a background thread and sends updates (speed, progress, logger texts) via a `queue.Queue`.
*   **Asynchronous Poller**: The main GUI class (`YTDLPApp` in `ytdlp_gui/ui.py`) registers a polling hook using `self.after(100, self.poll_queue)` which processes messages from the queue every 100 milliseconds.
*   **Asynchronous Aborts**: When the **Cancel / Stop** button is clicked, it toggles a `cancel_requested` flag. The progress hooks inside `downloader.py` check this flag before downloading each chunk and throw a `DownloadCancelled` exception to cleanly abort the download and unlock the GUI.
