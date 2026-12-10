# Summify - Powered By Claude

Turns a code project (or one file) into a plain-English summary for non-programmers:
a styled **1-page DOCX** (up to 2 pages for large projects),
with a simple flow diagram when it helps.

Uses your Claude Code plan login (no API key). If needed, run `claude` and type `/login` first.

```
uv run app.py                            # launch desktop UI
uv run main.py "C:\path\to\project"      # CLI: whole folder, recursively
uv run main.py "C:\path\to\file.py"      # CLI: that one file only
```

### Build Standalone `.exe` (Windows)
```powershell
uv run build.py
# or: .\build_exe.ps1
```
Output executable: `dist\Summify.exe`

Output: `summary_<name>.docx` in the same directory as the input path (when using the desktop UI) or the current folder (CLI).

**Safety:** read-only. For a folder, Claude may only Read/Glob/Grep inside it; secret files
(`.env`, keys, credentials) are blocked. For a single file, Claude gets that file's text
(with obvious secrets masked) and no tools at all. No project code is executed.

