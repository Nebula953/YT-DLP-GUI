"""
Download engine wrapper for yt-dlp, managing background thread execution,
options formatting, custom logs, progress hooks, and cancellation events.
"""

import os
import queue
import traceback
import yt_dlp
from .config import QUALITY_CHOICES, QUALITY_CHOICES_VIDEO_ONLY, SPEED_LIMIT_CHOICES


class DownloadCancelledException(Exception):
    """Custom exception thrown to signal cancellation from hooks."""
    pass


class QueueItem:
    """Represents a download task row in the queue grid."""
    def __init__(self, url, index):
        self.url = url
        self.index = index
        self.title = url  # Fallback to URL until info is extracted
        self.status = "Pending"
        self.progress_str = "0%"
        self.size_str = "Unknown"
        
        # References to Tkinter widgets in the GUI thread
        self.title_label = None
        self.status_label = None
        self.progress_label = None
        self.size_label = None


def compile_format_string(mode, quality, video_codec="Any (Default)", audio_codec="Any (Default)"):
    # Base format strings based on mode and quality
    if mode == "Video Only":
        base_formats = QUALITY_CHOICES_VIDEO_ONLY.get(quality, "bestvideo/best").split("/")
    elif mode == "Audio Only":
        base_formats = ["bestaudio", "best"]
    else: # "Video + Audio"
        base_formats = QUALITY_CHOICES.get(quality, "bestvideo+bestaudio/best").split("/")

    # Format constraints
    v_constraint = f"[vcodec*={video_codec}]" if video_codec and video_codec != "Any (Default)" else ""
    a_constraint = f"[acodec*={audio_codec}]" if audio_codec and audio_codec != "Any (Default)" else ""

    compiled_parts = []
    for part in base_formats:
        if "+" in part:
            subparts = part.split("+")
            video_part = subparts[0] + v_constraint
            audio_part = subparts[1] + a_constraint
            compiled_parts.append(f"{video_part}+{audio_part}")
        else:
            if mode == "Video Only":
                compiled_parts.append(part + v_constraint)
            elif mode == "Audio Only":
                compiled_parts.append(part + a_constraint)
            else:
                compiled_parts.append(part + v_constraint + a_constraint)

    return "/".join(compiled_parts)


class DownloadSettings:
    """Value object containing configuration options selected in the GUI."""
    def __init__(self, mode, quality, fmt, output_dir, embed_metadata, embed_thumbnail, subtitles, ignore_errors,
                 speed_limit=None, cookies_browser=None, proxy=None, video_codec=None, audio_codec=None):
        self.mode = mode                     # "Video + Audio", "Video Only", or "Audio Only"
        self.quality = quality               # Quality choice preset key
        self.fmt = fmt                       # Container format or codec
        self.output_dir = output_dir         # Directory to save files to
        self.embed_metadata = embed_metadata # Boolean
        self.embed_thumbnail = embed_thumbnail # Boolean
        self.subtitles = subtitles           # Boolean
        self.ignore_errors = ignore_errors   # Boolean
        self.speed_limit = speed_limit       # String or None
        self.cookies_browser = cookies_browser # String or None
        self.proxy = proxy                   # String or None
        self.video_codec = video_codec       # String or None
        self.audio_codec = audio_codec       # String or None


def run_download_worker(urls, settings, update_queue, control_state):
    """
    Sequentially processes a list of video links in a background worker thread.
    
    Args:
        urls (list): List of string URL links.
        settings (DownloadSettings): Selected download configurations.
        update_queue (queue.Queue): Thread-safe queue to forward logs/updates to the GUI.
        control_state (dict): Dict wrapper containing control flags like 'cancel_requested'.
    """
    try:
        # Build yt-dlp option mapping
        ydl_opts = build_ytdlp_options(settings, update_queue, control_state)
        
        for idx, url in enumerate(urls):
            # Check for cancellation before starting the next item
            if control_state.get('cancel_requested', False):
                break

            update_queue.put(('active_index', idx))
            update_queue.put(('status_change', (idx, "Downloading", "#1A85FF")))
            update_queue.put(('log', f"[App] Extracting info and downloading: {url}"))

            try:
                with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                    ydl.download([url])
                
                update_queue.put(('status_change', (idx, "Completed", "#2EA043")))
                update_queue.put(('log', f"[App] Successfully finished download: {url}"))

            except (DownloadCancelledException, yt_dlp.utils.DownloadCancelled):
                update_queue.put(('status_change', (idx, "Cancelled", "#DA3633")))
                update_queue.put(('log', f"[App] Cancelled download for: {url}"))
                break  # Exit queue loop immediately on cancel

            except Exception as e:
                err_msg = str(e)
                # Ensure cancel events triggered asynchronously during processing are caught cleanly
                if control_state.get('cancel_requested', False) or "Download cancelled" in err_msg:
                    update_queue.put(('status_change', (idx, "Cancelled", "#DA3633")))
                    update_queue.put(('log', f"[App] Cancelled download for: {url}"))
                    break
                
                update_queue.put(('status_change', (idx, "Failed", "#DA3633")))
                update_queue.put(('log', f"[App] Failed to download: {url}. Error: {err_msg}"))
                
                if not settings.ignore_errors:
                    update_queue.put(('log', "[App] Stopping download batch due to error."))
                    break

        # Notify the UI that processing has finished
        update_queue.put(('batch_finished', None))

    except Exception as e:
        tb = traceback.format_exc()
        update_queue.put(('log', f"[App] Critical Exception inside worker thread:\n{tb}"))
        update_queue.put(('batch_finished', None))


def build_ytdlp_options(settings, update_queue, control_state):
    """
    Compiles settings into a dictionary of options required by the yt-dlp.YoutubeDL engine.
    """
    ydl_opts = {
        'quiet': True,
        'no_warnings': False,
        'noprogress': True,  # Progress is reported via custom progress_hook callback
        'ignoreerrors': settings.ignore_errors,
        'outtmpl': os.path.join(settings.output_dir, '%(title)s.%(ext)s'),
    }

    # Format and container options configuration
    video_codec = getattr(settings, 'video_codec', 'Any (Default)')
    audio_codec = getattr(settings, 'audio_codec', 'Any (Default)')

    if settings.mode == "Video + Audio":
        ydl_opts['format'] = compile_format_string(settings.mode, settings.quality, video_codec, audio_codec)
        if settings.fmt and settings.fmt != "Native (Default)":
            ydl_opts['merge_output_format'] = settings.fmt
            if 'postprocessors' not in ydl_opts:
                ydl_opts['postprocessors'] = []
            ydl_opts['postprocessors'].append({
                'key': 'FFmpegVideoRemuxer',
                'preferedformat': settings.fmt,
            })
    elif settings.mode == "Video Only":
        ydl_opts['format'] = compile_format_string(settings.mode, settings.quality, video_codec, audio_codec)
        if settings.fmt and settings.fmt != "Native (Default)":
            if 'postprocessors' not in ydl_opts:
                ydl_opts['postprocessors'] = []
            ydl_opts['postprocessors'].append({
                'key': 'FFmpegVideoRemuxer',
                'preferedformat': settings.fmt,
            })
    else:
        # Audio Only extraction
        ydl_opts['format'] = compile_format_string(settings.mode, settings.quality, video_codec, audio_codec)
        ydl_opts['postprocessors'] = [{
            'key': 'FFmpegExtractAudio',
            'preferredcodec': settings.fmt,
            'preferredquality': '192',
        }]

    # Apply advanced settings configurations
    if settings.speed_limit:
        limit_bytes = SPEED_LIMIT_CHOICES.get(settings.speed_limit)
        if limit_bytes is not None:
            ydl_opts['ratelimit'] = limit_bytes

    if settings.cookies_browser and settings.cookies_browser != "None":
        ydl_opts['cookiesfrombrowser'] = (settings.cookies_browser.lower(),)

    if settings.proxy and settings.proxy.strip():
        ydl_opts['proxy'] = settings.proxy.strip()

    # Post processing options using direct native flags
    if settings.embed_metadata:
        ydl_opts['addmetadata'] = True

    if settings.embed_thumbnail:
        ydl_opts['embedthumbnail'] = True

    if settings.subtitles:
        ydl_opts['writesubtitles'] = True
        ydl_opts['allsubtitles'] = True
        ydl_opts['embedsubtitles'] = True

    # Custom logger integration
    class YTDLPLogger:
        def __init__(self, log_queue):
            self.log_queue = log_queue
            
        def debug(self, msg):
            # Suppress noisy standard logs regarding progress/chunks to prevent GUI lockups
            if not any(x in msg for x in ["[download]", "% of ", "ETA", "speed"]):
                self.log_queue.put(('log', f"[yt-dlp] {msg}"))
                
        def info(self, msg):
            self.log_queue.put(('log', f"[yt-dlp] {msg}"))
            
        def warning(self, msg):
            self.log_queue.put(('log', f"[Warning] {msg}"))
            
        def error(self, msg):
            self.log_queue.put(('log', f"[Error] {msg}"))

    ydl_opts['logger'] = YTDLPLogger(update_queue)

    # Custom progress tracking hook
    def progress_hook(d):
        if control_state.get('cancel_requested', False):
            raise yt_dlp.utils.DownloadCancelled("Download cancelled by user.")
            
        if d['status'] == 'downloading':
            progress_info = {
                'status': 'downloading',
                'filename': d.get('filename'),
                'downloaded_bytes': d.get('downloaded_bytes', 0),
                'total_bytes': d.get('total_bytes') or d.get('total_bytes_estimate', 0),
                'speed': d.get('speed'),
                'eta': d.get('eta'),
                'percent_str': d.get('_percent_str', '0%').strip(),
                'speed_str': d.get('_speed_str', '-- B/s').strip(),
                'eta_str': d.get('_eta_str', '--:--').strip(),
            }
            update_queue.put(('progress', progress_info))
        elif d['status'] == 'finished':
            update_queue.put(('progress', {
                'status': 'finished',
                'filename': d.get('filename'),
                'total_bytes': d.get('total_bytes', 0)
            }))

    ydl_opts['progress_hooks'] = [progress_hook]

    # Pre-download hook to capture metadata/title info
    def pre_download_hook(info):
        title = info.get('title', 'Unknown Video')
        update_queue.put(('title', title))

    ydl_opts['pre_download_hooks'] = [pre_download_hook]

    return ydl_opts
