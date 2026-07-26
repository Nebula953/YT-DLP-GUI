"""
UI Presentation Layer for the yt-dlp GUI Manager, built with CustomTkinter.
"""

import os
import queue
import sys
import threading
import tkinter as tk
from tkinter import filedialog, messagebox
import customtkinter as ctk

from .config import (
    APP_TITLE, WINDOW_GEOMETRY, MIN_WINDOW_SIZE,
    COLOR_PENDING, COLOR_DOWNLOADING, COLOR_COMPLETED, COLOR_FAILED, COLOR_CANCELLED,
    QUALITY_CHOICES, VIDEO_CONTAINERS, AUDIO_FORMATS, get_default_download_dir,
    SPEED_LIMIT_CHOICES, VIDEO_CODECS, AUDIO_CODECS
)
from .utils import check_dependencies
from .downloader import QueueItem, DownloadSettings, run_download_worker


class YTDLPApp(ctk.CTk):
    def __init__(self):
        super().__init__()

        # Window Config
        self.title(APP_TITLE)
        self.geometry(WINDOW_GEOMETRY)
        self.minsize(*MIN_WINDOW_SIZE)

        # Threading & Control State
        self.download_queue = []
        self.active_index = -1
        self.is_downloading = False
        self.control_state = {"cancel_requested": False}
        self.update_queue = queue.Queue()
        self.download_thread = None

        # Build UI layout
        self.setup_layout()
        
        # Start periodic GUI queue polling (100ms interval)
        self.after(100, self.poll_queue)

        # Run startup dependency check
        self.perform_startup_checks()

    def setup_layout(self):
        # Configure main window grid
        self.grid_columnconfigure(0, weight=0, minsize=460)  # Left panel: config
        self.grid_columnconfigure(1, weight=1)              # Right panel: status & logs
        self.grid_rowconfigure(0, weight=1)

        # ------------------ LEFT SIDEBAR PANEL (CONFIG) ------------------
        self.left_panel = ctk.CTkFrame(self, corner_radius=15)
        self.left_panel.grid(row=0, column=0, padx=15, pady=15, sticky="nsew")
        self.left_panel.grid_columnconfigure(0, weight=1)
        self.left_panel.grid_rowconfigure(1, weight=1)

        # Sidebar Title
        sidebar_title = ctk.CTkLabel(
            self.left_panel, text="DOWNLOAD SETTINGS", 
            font=ctk.CTkFont(family="Inter", size=18, weight="bold")
        )
        sidebar_title.grid(row=0, column=0, padx=15, pady=15, sticky="w")

        # Scrollable Frame for Settings
        self.settings_frame = ctk.CTkScrollableFrame(self.left_panel, fg_color="transparent")
        self.settings_frame.grid(row=1, column=0, padx=10, pady=0, sticky="nsew")
        self.settings_frame.grid_columnconfigure(0, weight=1)

        # 1. URL Input Block
        url_section_label = ctk.CTkLabel(
            self.settings_frame, text="Video URLs (one per line):", 
            font=ctk.CTkFont(size=14, weight="bold")
        )
        url_section_label.grid(row=0, column=0, padx=5, pady=(5, 5), sticky="w")

        self.url_textbox = ctk.CTkTextbox(self.settings_frame, height=130, border_width=1)
        self.url_textbox.grid(row=1, column=0, padx=5, pady=5, sticky="ew")
        self.url_textbox.insert("1.0", "# Paste YouTube, Vimeo, or other stream links here\n")

        # URL Action Buttons
        url_buttons_frame = ctk.CTkFrame(self.settings_frame, fg_color="transparent")
        url_buttons_frame.grid(row=2, column=0, padx=5, pady=5, sticky="ew")
        url_buttons_frame.grid_columnconfigure(0, weight=1)
        url_buttons_frame.grid_columnconfigure(1, weight=1)

        self.import_btn = ctk.CTkButton(
            url_buttons_frame, text="Import Text File", 
            command=self.import_urls_file, height=32
        )
        self.import_btn.grid(row=0, column=0, padx=(0, 5), sticky="ew")

        self.clear_urls_btn = ctk.CTkButton(
            url_buttons_frame, text="Clear URLs", 
            command=self.clear_urls, fg_color="#3A3A3A", hover_color="#505050", height=32
        )
        self.clear_urls_btn.grid(row=0, column=1, padx=(5, 0), sticky="ew")

        self.add_separator(self.settings_frame, 3)

        # 2. Format & Quality Mode
        mode_label = ctk.CTkLabel(
            self.settings_frame, text="Format Type:", 
            font=ctk.CTkFont(size=14, weight="bold")
        )
        mode_label.grid(row=4, column=0, padx=5, pady=(5, 5), sticky="w")

        self.mode_var = ctk.StringVar(value="Video + Audio")
        self.mode_selector = ctk.CTkSegmentedButton(
            self.settings_frame, values=["Video + Audio", "Video Only", "Audio Only"],
            variable=self.mode_var, command=self.on_mode_change, height=36
        )
        self.mode_selector.grid(row=5, column=0, padx=5, pady=5, sticky="ew")

        # Quality Preset Dropdown
        quality_label = ctk.CTkLabel(
            self.settings_frame, text="Quality Preset:", 
            font=ctk.CTkFont(size=13, weight="bold")
        )
        quality_label.grid(row=6, column=0, padx=5, pady=(8, 3), sticky="w")

        self.quality_var = ctk.StringVar(value="Best / Max Quality")
        self.quality_menu = ctk.CTkOptionMenu(
            self.settings_frame, values=list(QUALITY_CHOICES.keys()),
            variable=self.quality_var, height=32
        )
        self.quality_menu.grid(row=7, column=0, padx=5, pady=5, sticky="ew")

        # Container / Codec Selection (Conditional)
        self.format_label = ctk.CTkLabel(
            self.settings_frame, text="Video Container / Merge Format:", 
            font=ctk.CTkFont(size=13, weight="bold")
        )
        self.format_label.grid(row=8, column=0, padx=5, pady=(8, 3), sticky="w")
        
        self.format_var = ctk.StringVar(value="mp4")
        self.format_menu = ctk.CTkOptionMenu(
            self.settings_frame, values=VIDEO_CONTAINERS,
            variable=self.format_var, height=32
        )
        self.format_menu.grid(row=9, column=0, padx=5, pady=5, sticky="ew")

        self.add_separator(self.settings_frame, 10)

        # 3. Output Path Block
        output_label = ctk.CTkLabel(
            self.settings_frame, text="Save Destination:", 
            font=ctk.CTkFont(size=14, weight="bold")
        )
        output_label.grid(row=11, column=0, padx=5, pady=(5, 3), sticky="w")

        folder_frame = ctk.CTkFrame(self.settings_frame, fg_color="transparent")
        folder_frame.grid(row=12, column=0, padx=5, pady=5, sticky="ew")
        folder_frame.grid_columnconfigure(0, weight=1)

        self.path_var = ctk.StringVar(value=get_default_download_dir())
        self.path_entry = ctk.CTkEntry(folder_frame, textvariable=self.path_var, height=32)
        self.path_entry.grid(row=0, column=0, padx=(0, 5), sticky="ew")

        self.browse_btn = ctk.CTkButton(
            folder_frame, text="Browse", width=80, 
            command=self.browse_output_dir, height=32
        )
        self.browse_btn.grid(row=0, column=1, sticky="e")

        self.add_separator(self.settings_frame, 13)

        # 4. Extra Options
        extras_label = ctk.CTkLabel(
            self.settings_frame, text="Additional Flags:", 
            font=ctk.CTkFont(size=14, weight="bold")
        )
        extras_label.grid(row=14, column=0, padx=5, pady=(5, 5), sticky="w")

        self.embed_metadata_var = tk.BooleanVar(value=True)
        self.chk_metadata = ctk.CTkCheckBox(
            self.settings_frame, text="Embed Metadata (Tags)",
            variable=self.embed_metadata_var
        )
        self.chk_metadata.grid(row=15, column=0, padx=8, pady=5, sticky="w")

        self.embed_thumbnail_var = tk.BooleanVar(value=True)
        self.chk_thumbnail = ctk.CTkCheckBox(
            self.settings_frame, text="Embed Video Thumbnail / Cover",
            variable=self.embed_thumbnail_var
        )
        self.chk_thumbnail.grid(row=16, column=0, padx=8, pady=5, sticky="w")

        self.subtitles_var = tk.BooleanVar(value=False)
        self.chk_subtitles = ctk.CTkCheckBox(
            self.settings_frame, text="Download & Embed Subtitles",
            variable=self.subtitles_var
        )
        self.chk_subtitles.grid(row=17, column=0, padx=8, pady=5, sticky="w")

        self.ignore_errors_var = tk.BooleanVar(value=True)
        self.chk_ignore_errors = ctk.CTkCheckBox(
            self.settings_frame, text="Ignore Errors (Skip Broken Links)",
            variable=self.ignore_errors_var
        )
        self.chk_ignore_errors.grid(row=18, column=0, padx=8, pady=5, sticky="w")

        self.add_separator(self.settings_frame, 19)

        # 5. Advanced Settings Block
        advanced_label = ctk.CTkLabel(
            self.settings_frame, text="Advanced Settings:", 
            font=ctk.CTkFont(size=14, weight="bold")
        )
        advanced_label.grid(row=20, column=0, padx=5, pady=(5, 5), sticky="w")

        advanced_group = ctk.CTkFrame(self.settings_frame, fg_color="transparent")
        advanced_group.grid(row=21, column=0, padx=5, pady=5, sticky="ew")
        advanced_group.grid_columnconfigure(0, weight=1)

        # Speed Limit Widget
        speed_label = ctk.CTkLabel(
            advanced_group, text="Max Download Speed:", 
            font=ctk.CTkFont(size=12, weight="bold")
        )
        speed_label.grid(row=0, column=0, padx=0, pady=(5, 2), sticky="w")

        self.speed_limit_var = ctk.StringVar(value="Unlimited")
        self.speed_limit_menu = ctk.CTkOptionMenu(
            advanced_group, values=list(SPEED_LIMIT_CHOICES.keys()),
            variable=self.speed_limit_var, height=32
        )
        self.speed_limit_menu.grid(row=1, column=0, padx=0, pady=2, sticky="ew")

        # Cookies Widget
        cookies_label = ctk.CTkLabel(
            advanced_group, text="Extract Cookies From:", 
            font=ctk.CTkFont(size=12, weight="bold")
        )
        cookies_label.grid(row=2, column=0, padx=0, pady=(8, 2), sticky="w")

        self.cookies_browser_var = ctk.StringVar(value="None")
        self.cookies_menu = ctk.CTkOptionMenu(
            advanced_group, values=["None", "Chrome", "Firefox", "Edge", "Safari", "Brave", "Opera"],
            variable=self.cookies_browser_var, height=32
        )
        self.cookies_menu.grid(row=3, column=0, padx=0, pady=2, sticky="ew")

        # Proxy Widget
        proxy_label = ctk.CTkLabel(
            advanced_group, text="Proxy (http/socks5 URL):", 
            font=ctk.CTkFont(size=12, weight="bold")
        )
        proxy_label.grid(row=4, column=0, padx=0, pady=(8, 2), sticky="w")

        self.proxy_var = ctk.StringVar(value="")
        self.proxy_entry = ctk.CTkEntry(
            advanced_group, textvariable=self.proxy_var, 
            placeholder_text="e.g. socks5://127.0.0.1:1080", height=32
        )
        self.proxy_entry.grid(row=5, column=0, padx=0, pady=2, sticky="ew")

        # Video Codec Constraint Widget
        vcodec_label = ctk.CTkLabel(
            advanced_group, text="Video Codec Constraint:", 
            font=ctk.CTkFont(size=12, weight="bold")
        )
        vcodec_label.grid(row=6, column=0, padx=0, pady=(8, 2), sticky="w")

        self.video_codec_var = ctk.StringVar(value="Any (Default)")
        self.video_codec_menu = ctk.CTkOptionMenu(
            advanced_group, values=VIDEO_CODECS,
            variable=self.video_codec_var, height=32
        )
        self.video_codec_menu.grid(row=7, column=0, padx=0, pady=2, sticky="ew")

        # Audio Codec Constraint Widget
        acodec_label = ctk.CTkLabel(
            advanced_group, text="Audio Codec Constraint:", 
            font=ctk.CTkFont(size=12, weight="bold")
        )
        acodec_label.grid(row=8, column=0, padx=0, pady=(8, 2), sticky="w")

        self.audio_codec_var = ctk.StringVar(value="Any (Default)")
        self.audio_codec_menu = ctk.CTkOptionMenu(
            advanced_group, values=AUDIO_CODECS,
            variable=self.audio_codec_var, height=32
        )
        self.audio_codec_menu.grid(row=9, column=0, padx=0, pady=2, sticky="ew")

        ctk.CTkLabel(self.settings_frame, text="").grid(row=22, column=0, pady=10)

        # ------------------ RIGHT CONTENT PANEL ------------------
        self.right_panel = ctk.CTkFrame(self, corner_radius=15)
        self.right_panel.grid(row=0, column=1, padx=15, pady=15, sticky="nsew")
        self.right_panel.grid_columnconfigure(0, weight=1)
        self.right_panel.grid_rowconfigure(1, weight=3)  # Queue Table
        self.right_panel.grid_rowconfigure(3, weight=0)  # Progress status bar
        self.right_panel.grid_rowconfigure(5, weight=2)  # Log View
        self.right_panel.grid_rowconfigure(6, weight=0)  # Control buttons

        # Title
        queue_header_label = ctk.CTkLabel(
            self.right_panel, text="DOWNLOAD QUEUE & PROGRESS STATUS", 
            font=ctk.CTkFont(family="Inter", size=18, weight="bold")
        )
        queue_header_label.grid(row=0, column=0, padx=20, pady=(15, 5), sticky="w")

        # 1. Download Queue Scrollable Frame
        self.queue_container = ctk.CTkScrollableFrame(self.right_panel, border_width=1)
        self.queue_container.grid(row=1, column=0, padx=20, pady=5, sticky="nsew")
        self.queue_container.grid_columnconfigure(0, weight=3) # URL / Title
        self.queue_container.grid_columnconfigure(1, weight=1) # Size
        self.queue_container.grid_columnconfigure(2, weight=1) # Progress %
        self.queue_container.grid_columnconfigure(3, weight=1) # Status label

        q_hdr_title = ctk.CTkLabel(self.queue_container, text="Video / Audio Title", font=ctk.CTkFont(size=12, weight="bold"))
        q_hdr_title.grid(row=0, column=0, padx=5, pady=5, sticky="w")
        q_hdr_size = ctk.CTkLabel(self.queue_container, text="File Size", font=ctk.CTkFont(size=12, weight="bold"))
        q_hdr_size.grid(row=0, column=1, padx=5, pady=5, sticky="w")
        q_hdr_prog = ctk.CTkLabel(self.queue_container, text="Progress", font=ctk.CTkFont(size=12, weight="bold"))
        q_hdr_prog.grid(row=0, column=2, padx=5, pady=5, sticky="w")
        q_hdr_stat = ctk.CTkLabel(self.queue_container, text="Status", font=ctk.CTkFont(size=12, weight="bold"))
        q_hdr_stat.grid(row=0, column=3, padx=5, pady=5, sticky="w")

        queue_sep = ctk.CTkFrame(self.queue_container, height=2, fg_color="gray")
        queue_sep.grid(row=1, column=0, columnspan=4, sticky="ew", pady=(0, 5))

        self.queue_placeholder = ctk.CTkLabel(
            self.queue_container, text="Queue is empty. Add URLs and click Start Download.", 
            text_color="gray", font=ctk.CTkFont(slant="italic")
        )
        self.queue_placeholder.grid(row=2, column=0, columnspan=4, pady=25, sticky="ew")

        # 2. Active Download Progress Bar
        self.active_progress_frame = ctk.CTkFrame(self.right_panel, fg_color="transparent")
        self.active_progress_frame.grid(row=3, column=0, padx=20, pady=10, sticky="ew")
        self.active_progress_frame.grid_columnconfigure(0, weight=1)

        self.active_title_label = ctk.CTkLabel(
            self.active_progress_frame, text="Active Task: Idle", 
            font=ctk.CTkFont(size=13, weight="bold"), anchor="w"
        )
        self.active_title_label.grid(row=0, column=0, columnspan=2, sticky="ew", pady=(0, 2))

        self.progress_bar = ctk.CTkProgressBar(self.active_progress_frame)
        self.progress_bar.set(0)
        self.progress_bar.grid(row=1, column=0, columnspan=2, sticky="ew", pady=5)

        self.meta_info_label = ctk.CTkLabel(
            self.active_progress_frame, 
            text="Speed: -- MB/s  |  ETA: --:--  |  Downloaded: -- / -- (0%)",
            font=ctk.CTkFont(size=11, family="monospace"), anchor="w"
        )
        self.meta_info_label.grid(row=2, column=0, sticky="w", pady=(2, 0))

        # 3. Log Output
        log_header_label = ctk.CTkLabel(
            self.right_panel, text="LIVE CONSOLE LOGS", 
            font=ctk.CTkFont(size=13, weight="bold")
        )
        log_header_label.grid(row=4, column=0, padx=20, pady=(10, 2), sticky="w")

        self.log_textbox = ctk.CTkTextbox(
            self.right_panel, border_width=1, 
            font=ctk.CTkFont(family="Courier", size=11)
        )
        self.log_textbox.grid(row=5, column=0, padx=20, pady=5, sticky="nsew")
        self.log_textbox.insert("1.0", "--- yt-dlp GUI Manager Started ---\n")
        self.log_textbox.configure(state="disabled")

        # Log Actions Frame
        log_actions_frame = ctk.CTkFrame(self.right_panel, fg_color="transparent")
        log_actions_frame.grid(row=6, column=0, padx=20, pady=(5, 10), sticky="ew")
        log_actions_frame.grid_columnconfigure(0, weight=1)

        self.clear_logs_btn = ctk.CTkButton(
            log_actions_frame, text="Clear Logs", 
            command=self.clear_logs, fg_color="#3A3A3A", hover_color="#505050", width=100, height=28
        )
        self.clear_logs_btn.grid(row=0, column=1, padx=(0, 10), sticky="e")

        self.export_logs_btn = ctk.CTkButton(
            log_actions_frame, text="Export Logs", 
            command=self.export_logs, fg_color="#3A3A3A", hover_color="#505050", width=100, height=28
        )
        self.export_logs_btn.grid(row=0, column=2, sticky="e")

        # 4. Master Controls
        self.controls_frame = ctk.CTkFrame(self.right_panel, fg_color="transparent")
        self.controls_frame.grid(row=7, column=0, padx=20, pady=(10, 20), sticky="ew")
        self.controls_frame.grid_columnconfigure(0, weight=2)
        self.controls_frame.grid_columnconfigure(1, weight=1)

        self.start_btn = ctk.CTkButton(
            self.controls_frame, text="START DOWNLOADS", 
            command=self.start_download_flow, fg_color="#1E7A37", hover_color="#18622c",
            font=ctk.CTkFont(size=15, weight="bold"), height=45
        )
        self.start_btn.grid(row=0, column=0, padx=(0, 10), sticky="ew")

        self.cancel_btn = ctk.CTkButton(
            self.controls_frame, text="CANCEL / STOP", 
            command=self.request_cancel, fg_color="#A32626", hover_color="#821E1E",
            font=ctk.CTkFont(size=15, weight="bold"), height=45, state="disabled"
        )
        self.cancel_btn.grid(row=0, column=1, sticky="ew")

    def add_separator(self, parent, row):
        sep = ctk.CTkFrame(parent, height=2, fg_color="#2A2A2A")
        sep.grid(row=row, column=0, padx=5, pady=12, sticky="ew")

    def perform_startup_checks(self):
        """Verifies if yt-dlp and ffmpeg are present; displays warning alerts if missing."""
        checks = check_dependencies()
        if not (checks["yt-dlp"] and checks["ffmpeg"]):
            # Write red-colored warning header inside logs terminal
            self.write_log("\n" + "=" * 55)
            self.write_log("[WARNING] MISSING SYSTEM PREREQUISITES:")
            for err in checks["errors"]:
                self.write_log(f" - {err}")
            self.write_log("=" * 55 + "\n")

            # Disable downloads start button
            self.start_btn.configure(
                state="disabled",
                text="DOWNLOADS DISABLED (Missing Dependencies)",
                fg_color="#4F4F4F", hover_color="#4F4F4F"
            )

            # Show dialog alerts popup summarizing the issues
            error_summary = "The following dependencies are missing and must be installed to run the download manager:\n\n"
            for idx, err in enumerate(checks["errors"], start=1):
                error_summary += f"{idx}. {err}\n\n"
            error_summary += "Please install these prerequisites and restart the application."
            
            messagebox.showerror("Dependencies Missing", error_summary)

    # ------------------ EVENT HANDLERS & CALLBACKS ------------------

    def on_mode_change(self, selected_mode):
        """Updates the Container/Codec dropdown options when mode toggles."""
        if selected_mode == "Video + Audio":
            self.format_label.configure(text="Video Container / Merge Format:")
            self.format_menu.configure(values=VIDEO_CONTAINERS)
            self.format_var.set("mp4")
            self.quality_menu.configure(state="normal")
            self.video_codec_menu.configure(state="normal")
            self.audio_codec_menu.configure(state="normal")
        elif selected_mode == "Video Only":
            self.format_label.configure(text="Video Container / Format:")
            self.format_menu.configure(values=VIDEO_CONTAINERS)
            self.format_var.set("mp4")
            self.quality_menu.configure(state="normal")
            self.video_codec_menu.configure(state="normal")
            self.audio_codec_menu.configure(state="disabled")
        else:
            self.format_label.configure(text="Audio Output Format:")
            self.format_menu.configure(values=AUDIO_FORMATS)
            self.format_var.set("mp3")
            self.quality_menu.configure(state="disabled")
            self.video_codec_menu.configure(state="disabled")
            self.audio_codec_menu.configure(state="normal")

    def browse_output_dir(self):
        folder = filedialog.askdirectory(initialdir=self.path_var.get())
        if folder:
            self.path_var.set(folder)

    def import_urls_file(self):
        file_path = filedialog.askopenfilename(
            title="Select Text File with Video URLs",
            filetypes=[("Text files", "*.txt"), ("All files", "*.*")]
        )
        if file_path:
            try:
                with open(file_path, "r", encoding="utf-8") as f:
                    urls = [line.strip() for line in f if line.strip()]
                
                current_text = self.url_textbox.get("1.0", "end-1c").strip()
                if current_text.startswith("# Paste"):
                    self.url_textbox.delete("1.0", "end")
                    
                self.url_textbox.insert("end", "\n".join(urls) + "\n")
                self.write_log(f"[App] Imported {len(urls)} URLs from: {os.path.basename(file_path)}")
            except Exception as e:
                messagebox.showerror("Error", f"Failed to import URLs: {e}")

    def clear_urls(self):
        self.url_textbox.delete("1.0", "end")

    def clear_logs(self):
        self.log_textbox.configure(state="normal")
        self.log_textbox.delete("1.0", "end")
        self.log_textbox.configure(state="disabled")

    def export_logs(self):
        file_path = filedialog.asksaveasfilename(
            defaultextension=".txt",
            filetypes=[("Text files", "*.txt"), ("All files", "*.*")],
            title="Save Log Output"
        )
        if file_path:
            try:
                logs = self.log_textbox.get("1.0", "end-1c")
                with open(file_path, "w", encoding="utf-8") as f:
                    f.write(logs)
                messagebox.showinfo("Export Successful", f"Logs successfully exported to:\n{file_path}")
            except Exception as e:
                messagebox.showerror("Error", f"Failed to export logs: {e}")

    def write_log(self, text):
        self.log_textbox.configure(state="normal")
        self.log_textbox.insert("end", f"{text}\n")
        self.log_textbox.see("end")
        self.log_textbox.configure(state="disabled")

    # ------------------ DOWNLOAD ENGINE CORE ------------------

    def start_download_flow(self, urls_to_download=None):
        if self.is_downloading:
            return

        if urls_to_download is None:
            raw_text = self.url_textbox.get("1.0", "end-1c")
            urls = []
            for line in raw_text.splitlines():
                line = line.strip()
                if line and not line.startswith("#"):
                    urls.append(line)
        else:
            urls = urls_to_download

        if not urls:
            messagebox.showwarning("No URLs", "Please enter at least one valid video URL to download.")
            return

        # Disable configuration settings during active download
        self.toggle_widgets_state("disabled")

        self.control_state["cancel_requested"] = False
        self.is_downloading = True
        self.active_index = -1
        self.download_queue = []

        # Clear existing rows in queue UI container (except header components)
        for widget in self.queue_container.winfo_children():
            grid_info = widget.grid_info()
            row = int(grid_info.get("row", 0))
            if row > 1 and widget is not self.queue_placeholder:
                widget.destroy()

        # Build Queue Items
        for idx, url in enumerate(urls):
            item = QueueItem(url, idx)
            self.download_queue.append(item)
            
            row_idx = idx + 2
            
            item.title_label = ctk.CTkLabel(
                self.queue_container, text=url, anchor="w", 
                font=ctk.CTkFont(size=12), width=320, wraplength=310
            )
            item.title_label.grid(row=row_idx, column=0, padx=5, pady=4, sticky="w")
            
            item.size_label = ctk.CTkLabel(self.queue_container, text="Unknown", font=ctk.CTkFont(size=12))
            item.size_label.grid(row=row_idx, column=1, padx=5, pady=4, sticky="w")
            
            item.progress_label = ctk.CTkLabel(self.queue_container, text="0%", font=ctk.CTkFont(size=12))
            item.progress_label.grid(row=row_idx, column=2, padx=5, pady=4, sticky="w")
            
            item.status_label = ctk.CTkLabel(
                self.queue_container, text="Pending", 
                text_color=COLOR_PENDING, font=ctk.CTkFont(size=12, weight="bold")
            )
            item.status_label.grid(row=row_idx, column=3, padx=5, pady=4, sticky="w")

        # Hide placeholder
        if self.queue_placeholder.winfo_exists():
            self.queue_placeholder.grid_remove()

        # Package settings values
        settings = DownloadSettings(
            mode=self.mode_var.get(),
            quality=self.quality_var.get(),
            fmt=self.format_var.get(),
            output_dir=self.path_var.get(),
            embed_metadata=self.embed_metadata_var.get(),
            embed_thumbnail=self.embed_thumbnail_var.get(),
            subtitles=self.subtitles_var.get(),
            ignore_errors=self.ignore_errors_var.get(),
            speed_limit=self.speed_limit_var.get(),
            cookies_browser=self.cookies_browser_var.get(),
            proxy=self.proxy_var.get(),
            video_codec=self.video_codec_var.get(),
            audio_codec=self.audio_codec_var.get()
        )

        self.write_log("[App] Starting download thread...")
        
        # Spawn Background Worker Thread
        self.download_thread = threading.Thread(
            target=run_download_worker,
            args=(urls, settings, self.update_queue, self.control_state),
            daemon=True
        )
        self.download_thread.start()

    def request_cancel(self):
        if not self.is_downloading:
            return
        
        self.write_log("[App] Cancellation requested. Stopping after current chunk...")
        self.control_state["cancel_requested"] = True
        self.cancel_btn.configure(state="disabled", text="CANCELLING...")

    def toggle_widgets_state(self, state):
        self.url_textbox.configure(state="normal" if state == "normal" else "disabled")
        self.import_btn.configure(state="normal" if state == "normal" else "disabled")
        self.clear_urls_btn.configure(state="normal" if state == "normal" else "disabled")
        self.mode_selector.configure(state="normal" if state == "normal" else "disabled")
        self.quality_menu.configure(state="normal" if state == "normal" else "disabled")
        self.format_menu.configure(state="normal" if state == "normal" else "disabled")
        self.path_entry.configure(state="normal" if state == "normal" else "disabled")
        self.browse_btn.configure(state="normal" if state == "normal" else "disabled")
        
        self.chk_metadata.configure(state="normal" if state == "normal" else "disabled")
        self.chk_thumbnail.configure(state="normal" if state == "normal" else "disabled")
        self.chk_subtitles.configure(state="normal" if state == "normal" else "disabled")
        self.chk_ignore_errors.configure(state="normal" if state == "normal" else "disabled")
        
        self.speed_limit_menu.configure(state="normal" if state == "normal" else "disabled")
        self.cookies_menu.configure(state="normal" if state == "normal" else "disabled")
        self.proxy_entry.configure(state="normal" if state == "normal" else "disabled")

        if state == "normal":
            mode = self.mode_var.get()
            self.video_codec_menu.configure(state="normal" if mode != "Audio Only" else "disabled")
            self.audio_codec_menu.configure(state="normal" if mode != "Video Only" else "disabled")
        else:
            self.video_codec_menu.configure(state="disabled")
            self.audio_codec_menu.configure(state="disabled")

        if state == "disabled":
            self.start_btn.configure(state="disabled", text="DOWNLOADING...")
            self.cancel_btn.configure(state="normal", text="CANCEL / STOP")
        else:
            self.start_btn.configure(state="normal", text="START DOWNLOADS")
            self.cancel_btn.configure(state="disabled", text="CANCEL / STOP")

    # ------------------ THREAD-SAFE GUI QUEUE POLLING ------------------

    def poll_queue(self):
        try:
            while True:
                msg_type, data = self.update_queue.get_nowait()

                if msg_type == 'log':
                    self.write_log(data)

                elif msg_type == 'active_index':
                    self.active_index = data
                    if self.active_index < len(self.download_queue):
                        current_item = self.download_queue[self.active_index]
                        self.active_title_label.configure(text=f"Active Task: {current_item.title}")

                elif msg_type == 'title':
                    if self.active_index != -1 and self.active_index < len(self.download_queue):
                        current_item = self.download_queue[self.active_index]
                        current_item.title = data
                        display_title = data
                        if len(display_title) > 55:
                            display_title = display_title[:52] + "..."
                        current_item.title_label.configure(text=display_title)
                        self.active_title_label.configure(text=f"Active Task: {data}")

                elif msg_type == 'status_change':
                    idx, status_str, color_hex = data
                    if idx < len(self.download_queue):
                        item = self.download_queue[idx]
                        item.status = status_str
                        item.status_label.configure(text=status_str, text_color=color_hex)
                        if status_str in ["Completed", "Failed", "Cancelled"]:
                            item.progress_label.configure(text="100%" if status_str == "Completed" else "0%")

                elif msg_type == 'progress':
                    if self.active_index != -1 and self.active_index < len(self.download_queue):
                        item = self.download_queue[self.active_index]
                        status = data['status']

                        if status == 'downloading':
                            pct = data.get('percent_str', '0%')
                            speed = data.get('speed_str', '-- B/s')
                            eta = data.get('eta_str', '--:--')
                            
                            downloaded = data.get('downloaded_bytes', 0)
                            total = data.get('total_bytes', 0)
                            
                            prog_val = 0.0
                            if total > 0:
                                prog_val = downloaded / total
                                size_mb = total / (1024 * 1024)
                                item.size_str = f"{size_mb:.1f} MB"
                                item.size_label.configure(text=item.size_str)
                            
                            item.progress_str = pct
                            item.progress_label.configure(text=pct)
                            self.progress_bar.set(prog_val)
                            
                            downloaded_mb = downloaded / (1024 * 1024)
                            total_mb = total / (1024 * 1024)
                            
                            self.meta_info_label.configure(
                                text=f"Speed: {speed}  |  ETA: {eta}  |  Downloaded: {downloaded_mb:.1f} MB / {total_mb:.1f} MB ({pct})"
                            )

                        elif status == 'finished':
                            item.progress_str = "100%"
                            item.progress_label.configure(text="100%")
                            
                            total_bytes = data.get('total_bytes', 0)
                            if total_bytes > 0:
                                size_mb = total_bytes / (1024 * 1024)
                                item.size_str = f"{size_mb:.1f} MB"
                                item.size_label.configure(text=item.size_str)

                            self.progress_bar.set(1.0)
                            self.meta_info_label.configure(
                                text=f"Speed: 0 B/s  |  ETA: 00:00  |  Downloaded: Finished"
                            )

                elif msg_type == 'batch_finished':
                    self.is_downloading = False
                    self.toggle_widgets_state("normal")
                    self.active_title_label.configure(text="Active Task: Idle")
                    self.progress_bar.set(0)
                    self.meta_info_label.configure(text="Speed: -- MB/s  |  ETA: --:--  |  Downloaded: -- / -- (0%)")
                    
                    if self.control_state.get("cancel_requested", False):
                        # Clean up remaining pending tasks visually
                        for item in self.download_queue:
                            if item.status == "Pending":
                                item.status = "Cancelled"
                                item.status_label.configure(text="Cancelled", text_color=COLOR_CANCELLED)
                                item.progress_label.configure(text="0%")
                        messagebox.showwarning("Cancelled", "Downloads were stopped/cancelled.")
                    else:
                        # Scan queue for failed downloads
                        failed_items = [item for item in self.download_queue if item.status == "Failed"]
                        
                        if failed_items:
                            failed_urls = [item.url for item in failed_items]
                            self.write_log(f"[App] Batch complete with errors: {len(failed_items)} tasks failed.")
                            
                            retry = messagebox.askyesno(
                                "Downloads Finished with Errors",
                                f"{len(failed_items)} of {len(self.download_queue)} tasks failed to download.\n\n"
                                "Would you like to retry downloading the failed tasks?"
                            )
                            if retry:
                                self.control_state["cancel_requested"] = False
                                self.start_download_flow(urls_to_download=failed_urls)
                                self.update_queue.task_done()
                                continue
                        else:
                            messagebox.showinfo("Completed", "All download operations have finished successfully.")
                    
                    self.control_state["cancel_requested"] = False

                self.update_queue.task_done()
        except queue.Empty:
            pass
        finally:
            self.after(100, self.poll_queue)
