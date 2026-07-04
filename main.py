#!/usr/bin/env python3
"""
yt-dlp GUI Download Manager
Entrypoint script that boots the modular CustomTkinter GUI.
"""

from ytdlp_gui import YTDLPApp

if __name__ == "__main__":
    app = YTDLPApp()
    app.mainloop()
