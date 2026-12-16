# Contributing to YT-DLP-GUI

Thanks for your interest in improving YT-DLP-GUI. Bug reports, feature
requests, documentation fixes, and pull requests are all welcome.

## Getting set up

1. Fork and clone the repository.
2. Create a virtual environment and install dependencies:

   ```bash
   python3 -m venv venv
   source venv/bin/activate
   pip install -r requirements.txt
   ```

3. Make sure `yt-dlp` and `ffmpeg` are installed and available on your PATH
   (see the README for per-platform instructions).
4. Run the app:

   ```bash
   python main.py
   ```

## Reporting a bug

Open an issue and include:

- Your operating system and Python version.
- The yt-dlp version (`yt-dlp --version`).
- Steps to reproduce the problem.
- What you expected to happen, and what actually happened.
- Any error text from the in-app log (remove personal paths/URLs if needed).

## Suggesting a feature

Open an issue describing the problem you want to solve and how the feature
would help. Small, focused suggestions are easier to review and merge.

## Pull requests

- Keep each pull request focused on one change.
- Match the existing code style in `ytdlp_gui/`.
- Do not commit `__pycache__/`, virtual environments, downloads, or test
  output — `.gitignore` already covers these.
- Describe what changed and how you tested it.

## License

By contributing, you agree that your contributions will be licensed under the
MIT License in the `LICENSE` file.
