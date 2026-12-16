# Changelog

All notable changes to YT-DLP-GUI are documented here.

## [1.1.0] - 2026-12-16

### Added
- MIT `LICENSE` file (the README already stated MIT, but the license file itself was missing).
- `CONTRIBUTING.md` with setup, bug-report, and pull-request guidance.
- This changelog.

### Changed
- Repository housekeeping: removed committed `__pycache__` files, which `.gitignore` already excludes.

## [1.0.0] - 2026-07-26

### Added
- Advanced download settings: speed limits, codec constraints, and quality choices.
- Batch download queue with live progress, speed, and ETA.
- Video quality selection (Best, 2K, 1080p, 720p, 480p) and audio extraction (MP3, M4A, WAV, FLAC).
- Output container selection (MP4, MKV, WEBM), subtitle download/embedding, thumbnail and metadata embedding.
- Retry for failed downloads and safe cancellation.
