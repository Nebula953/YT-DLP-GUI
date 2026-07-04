"""
Utility functions and helper modules, including environment checks.
"""

import shutil

def check_dependencies():
    """
    Checks if the system prerequisites (yt-dlp package and ffmpeg executable) are installed.
    Returns:
        dict: A status summary containing:
            - 'yt-dlp': boolean
            - 'ffmpeg': boolean
            - 'errors': list of strings detailing any missing dependencies
    """
    results = {
        "yt-dlp": False,
        "ffmpeg": False,
        "errors": []
    }

    # 1. Check if the yt_dlp python module can be imported
    try:
        import yt_dlp
        results["yt-dlp"] = True
    except ImportError:
        results["errors"].append(
            "The Python library 'yt-dlp' is missing in your current environment.\n"
            "Please run: pip install yt-dlp"
        )

    # 2. Check if the 'ffmpeg' system binary is available on the path
    if shutil.which("ffmpeg"):
        results["ffmpeg"] = True
    else:
        results["errors"].append(
            "The system command-line tool 'ffmpeg' is not found on your path.\n"
            "This is required for merging high-quality streams and extracting audio.\n"
            "Please install ffmpeg on your operating system (e.g. sudo apt install ffmpeg)."
        )

    return results
