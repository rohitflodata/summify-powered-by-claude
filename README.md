# Summify - Powered By Claude

Turns a code project (or a single code file) into a plain-English summary for non-programmers:
a styled **1-page DOCX** (up to 2 pages for large projects/files), with a simple flow diagram when it helps.

Uses your Claude Code plan login (no API key). If needed, run `claude` in a terminal and type `/login` first.

## Usage

### Desktop UI (Flet)
```powershell
uv run app.py
```
- Paste a path or use **Choose Single Code File** / **Choose Project Folder** to open the native file picker.
- Click **Generate Summary** to track live progress while Claude reads the code.
- Saves `summary_<name>.docx` in the same folder as your input file or project folder.
- Click **View Summary (.docx)** to open it directly, or **Open File Location** to reveal it in Explorer.

### CLI
```powershell
uv run main.py "C:\path\to\project"      # whole folder, recursively
uv run main.py "C:\path\to\file.py"      # that one file only
```
In CLI mode, `summary_<name>.docx` (and `summary_<name>.md`) is saved in the current working directory.

## Build Standalone `.exe` (Windows)
```powershell
uv run build.py
# or: .\build_exe.ps1
```
Output executable: `dist\Summify.exe` (bundles Python, Flet, `python-docx`, `assets/`, and `claude_agent_sdk`).

## Project Structure
- `main.py` — Core summarization and DOCX generation logic (CLI + reusable functions).
- `app.py` — Standalone Flet desktop UI wrapper around `main.py`.
- `build.py` / `build_exe.ps1` — PyInstaller build scripts for `dist\Summify.exe`.
- `assets/` — App icons (`icon.ico`, `icon.png`).

## Safety
Read-only: no project code is executed.
- **Project folder:** Claude may only use `Read`, `Glob`, and `Grep` inside the target folder.
- **Single file:** Claude reads only that file via the `Read` tool (in chunks if large, without reading other files).
- **Secrets protection:** Secret files (`.env`, `.pem`, `.key`, `credentials`, `secret`) are blocked.
