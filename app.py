"""Flet desktop UI wrapper for Summify - Powered By Claude (kept separate from core main.py)."""

import asyncio
import contextlib
import io
import os
import subprocess
import sys
from pathlib import Path

import flet as ft

from main import UsageLimitError, save_docx, summarize


if sys.platform == "win32":
    # A windowed EXE has no console, so every console program it starts (the bundled
    # claude.exe) would pop up its own black terminal window. Start them hidden.
    _original_popen_init = subprocess.Popen.__init__

    def _hidden_popen_init(self, *args, **kwargs):
        kwargs["creationflags"] = kwargs.get("creationflags", 0) | subprocess.CREATE_NO_WINDOW
        _original_popen_init(self, *args, **kwargs)

    subprocess.Popen.__init__ = _hidden_popen_init

APP_NAME = "Summify - Powered By Claude"
ENV_OVERRIDES = (
    "ANTHROPIC_API_KEY",
    "ANTHROPIC_AUTH_TOKEN",
    "CLAUDE_CODE_USE_BEDROCK",
    "CLAUDE_CODE_USE_VERTEX",
)


def resource_path(relative: str) -> Path:
    """Resolve bundled resource path for both dev runs and PyInstaller EXEs."""
    base = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))
    return base / relative


class _StatusStream(io.TextIOBase):
    """Forwards printed lines from core summarize() to a UI callback."""

    def __init__(self, on_line):
        super().__init__()
        self._on_line = on_line
        self._buf = ""

    def write(self, s: str) -> int:
        self._buf += s
        while "\n" in self._buf:
            line, self._buf = self._buf.split("\n", 1)
            cleaned = line.strip()
            if cleaned:
                self._on_line(cleaned)
        return len(s)

    def flush(self) -> None:
        if self._buf.strip():
            self._on_line(self._buf.strip())
            self._buf = ""


def open_file(path: Path) -> None:
    """Open a file with the OS default application."""
    if sys.platform == "win32":
        os.startfile(str(path))
    elif sys.platform == "darwin":
        subprocess.Popen(["open", str(path)])
    else:
        subprocess.Popen(["xdg-open", str(path)])


def open_file_location(path: Path) -> None:
    """Open the containing folder and highlight the generated file."""
    if sys.platform == "win32":
        subprocess.Popen(["explorer", "/select,", str(path)])
    elif sys.platform == "darwin":
        subprocess.Popen(["open", "-R", str(path)])
    else:
        subprocess.Popen(["xdg-open", str(path.parent)])


async def main(page: ft.Page) -> None:
    page.title = APP_NAME
    page.theme_mode = ft.ThemeMode.DARK
    page.bgcolor = "#0F172A"
    page.padding = 28
    page.window.width = 780
    page.window.height = 580
    page.window.min_width = 740
    page.window.min_height = 500
    page.window.max_width = 820
    page.window.max_height = 680
    page.window.maximizable = False
    page.horizontal_alignment = ft.CrossAxisAlignment.CENTER
    page.scroll = ft.ScrollMode.AUTO

    ico_path = resource_path("assets/icon.ico")
    if ico_path.exists():
        page.window.icon = str(ico_path)

    page.theme = ft.Theme(
        color_scheme_seed="#2563EB",
        use_material3=True,
    )

    file_picker = ft.FilePicker()
    page.services.append(file_picker)

    generated_docx: dict[str, Path | None] = {"path": None}

    path_input = ft.TextField(
        label="Project folder or code file path",
        hint_text=r"Paste a path (e.g. C:\Projects\my-app) or use Browse below",
        border_radius=10,
        bgcolor="#0B1220",
        border_color="#334155",
        focused_border_color="#3B82F6",
        text_size=14,
        expand=True,
    )

    status_label = ft.Text(
        "Starting...",
        size=13,
        color="#94A3B8",
        max_lines=2,
        overflow=ft.TextOverflow.ELLIPSIS,
    )

    loader_card = ft.Container(
        visible=False,
        padding=18,
        border_radius=12,
        bgcolor="#1E293B",
        border=ft.Border.all(1, "#334155"),
        content=ft.Column(
            spacing=10,
            controls=[
                ft.Row(
                    spacing=12,
                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                    controls=[
                        ft.ProgressRing(width=20, height=20, stroke_width=2.5, color="#3B82F6"),
                        ft.Text("Generating plain-English summary...", size=14, weight=ft.FontWeight.W_600),
                    ],
                ),
                ft.ProgressBar(color="#3B82F6", bgcolor="#0F172A", border_radius=4),
                status_label,
            ],
        ),
    )

    limit_text = ft.Text("", size=13, color="#FDE68A", selectable=True)
    limit_card = ft.Container(
        visible=False,
        padding=14,
        border_radius=12,
        bgcolor="#3A2A0B",
        border=ft.Border.all(1, "#92400E"),
        content=ft.Row(
            spacing=10,
            vertical_alignment=ft.CrossAxisAlignment.START,
            controls=[
                ft.Icon(ft.Icons.HOURGLASS_TOP_ROUNDED, color="#FBBF24", size=20),
                ft.Column(
                    spacing=4,
                    expand=True,
                    controls=[
                        ft.Text("Claude usage limit reached", size=14,
                                weight=ft.FontWeight.W_600, color="#FEF3C7"),
                        limit_text,
                    ],
                ),
            ],
        ),
    )

    error_text = ft.Text("", size=13, color="#FCA5A5", selectable=True)
    error_card = ft.Container(
        visible=False,
        padding=14,
        border_radius=12,
        bgcolor="#3B1219",
        border=ft.Border.all(1, "#7F1D1D"),
        content=ft.Row(
            spacing=10,
            vertical_alignment=ft.CrossAxisAlignment.START,
            controls=[
                ft.Icon(ft.Icons.ERROR_OUTLINE_ROUNDED, color="#F87171", size=20),
                ft.Container(content=error_text, expand=True),
            ],
        ),
    )

    result_path_text = ft.Text("", size=13, color="#CBD5E1", selectable=True)

    def on_view_click(_e) -> None:
        if generated_docx["path"] and generated_docx["path"].exists():
            open_file(generated_docx["path"])

    def on_open_location_click(_e) -> None:
        if generated_docx["path"] and generated_docx["path"].exists():
            open_file_location(generated_docx["path"])

    view_btn = ft.Button(
        "View Summary (.docx)",
        icon=ft.Icons.DESCRIPTION_OUTLINED,
        on_click=on_view_click,
        style=ft.ButtonStyle(
            bgcolor="#10B981",
            color="#FFFFFF",
            padding=ft.Padding.symmetric(horizontal=18, vertical=12),
            shape=ft.RoundedRectangleBorder(radius=10),
        ),
    )

    location_btn = ft.OutlinedButton(
        "Open File Location",
        icon=ft.Icons.FOLDER_OPEN_OUTLINED,
        on_click=on_open_location_click,
        style=ft.ButtonStyle(
            color="#E2E8F0",
            side=ft.BorderSide(1, "#475569"),
            padding=ft.Padding.symmetric(horizontal=18, vertical=12),
            shape=ft.RoundedRectangleBorder(radius=10),
        ),
    )

    result_card = ft.Container(
        visible=False,
        padding=18,
        border_radius=12,
        bgcolor="#112A24",
        border=ft.Border.all(1, "#065F46"),
        content=ft.Column(
            spacing=12,
            controls=[
                ft.Row(
                    spacing=10,
                    controls=[
                        ft.Icon(ft.Icons.CHECK_CIRCLE_ROUNDED, color="#34D399", size=22),
                        ft.Text("Summary ready!", size=15, weight=ft.FontWeight.W_600, color="#ECFDF5"),
                    ],
                ),
                result_path_text,
                ft.Row(spacing=12, wrap=True, controls=[view_btn, location_btn]),
            ],
        ),
    )

    async def on_pick_file(_e) -> None:
        files = await file_picker.pick_files(dialog_title="Select a code file")
        if files and files[0].path:
            path_input.value = files[0].path
            path_input.update()

    async def on_pick_folder(_e) -> None:
        folder = await file_picker.get_directory_path(dialog_title="Select a project folder")
        if folder:
            path_input.value = folder
            path_input.update()

    browse_file_btn = ft.OutlinedButton(
        "Choose Single Code File",
        icon=ft.Icons.INSERT_DRIVE_FILE_OUTLINED,
        on_click=on_pick_file,
        style=ft.ButtonStyle(
            color="#E2E8F0",
            side=ft.BorderSide(1, "#334155"),
            padding=ft.Padding.symmetric(horizontal=14, vertical=12),
            shape=ft.RoundedRectangleBorder(radius=10),
        ),
    )

    browse_folder_btn = ft.OutlinedButton(
        "Choose Project Folder",
        icon=ft.Icons.FOLDER_OUTLINED,
        on_click=on_pick_folder,
        style=ft.ButtonStyle(
            color="#E2E8F0",
            side=ft.BorderSide(1, "#334155"),
            padding=ft.Padding.symmetric(horizontal=14, vertical=12),
            shape=ft.RoundedRectangleBorder(radius=10),
        ),
    )

    generate_btn = ft.Button(
        "Generate Summary",
        icon=ft.Icons.AUTO_AWESOME_ROUNDED,
        style=ft.ButtonStyle(
            bgcolor="#2563EB",
            color="#FFFFFF",
            padding=ft.Padding.symmetric(horizontal=18, vertical=12),
            shape=ft.RoundedRectangleBorder(radius=10),
        ),
    )

    def set_busy(busy: bool) -> None:
        path_input.disabled = busy
        browse_file_btn.disabled = busy
        browse_folder_btn.disabled = busy
        generate_btn.disabled = busy
        loader_card.visible = busy

    async def on_generate(_e) -> None:
        raw = (path_input.value or "").strip().strip('"')
        error_card.visible = False
        limit_card.visible = False
        result_card.visible = False
        generated_docx["path"] = None

        if not raw:
            error_text.value = "Please paste a path or choose a file/folder first."
            error_card.visible = True
            page.update()
            return

        target = Path(raw).expanduser().resolve()
        if not target.exists():
            error_text.value = f"Path not found: {target}"
            error_card.visible = True
            page.update()
            return

        for name in ENV_OVERRIDES:
            os.environ.pop(name, None)

        status_label.value = f"Preparing {'project' if target.is_dir() else 'file'}: {target.name}"
        set_busy(True)
        page.update()

        def update_status(line: str) -> None:
            status_label.value = line
            try:
                status_label.update()
            except Exception:
                pass

        stream = _StatusStream(update_status)
        try:
            with contextlib.redirect_stdout(stream):
                summary_md = await summarize(target)
            stream.flush()

            docx_path = (target.parent / f"summary_{target.stem}").with_suffix(".docx")
            save_docx(summary_md, docx_path)

            generated_docx["path"] = docx_path
            result_path_text.value = f"Saved to: {docx_path}"
            result_card.visible = True
        except UsageLimitError as exc:
            limit_text.value = str(exc)
            limit_card.visible = True
        except SystemExit as exc:
            error_text.value = str(exc)
            error_card.visible = True
        except Exception as exc:
            error_text.value = (
                f"{exc}\n\nIf this is a login problem, run 'claude' in a terminal, "
                "type /login, and try again."
            )
            error_card.visible = True
        finally:
            set_busy(False)
            page.update()

    generate_btn.on_click = on_generate

    png_path = resource_path("assets/icon.png")
    header_icon = (
        ft.Image(src=str(png_path), width=46, height=46, border_radius=10)
        if png_path.exists()
        else ft.Icon(ft.Icons.SUMMARIZE_ROUNDED, size=40, color="#3B82F6")
    )

    header = ft.Row(
        spacing=14,
        vertical_alignment=ft.CrossAxisAlignment.CENTER,
        controls=[
            header_icon,
            ft.Column(
                spacing=2,
                controls=[
                    ft.Text(APP_NAME, size=22, weight=ft.FontWeight.BOLD, color="#F8FAFC"),
                    ft.Text(
                        "Plain-English DOCX summaries for any code project or file",
                        size=13,
                        color="#94A3B8",
                    ),
                ],
            ),
        ],
    )

    input_card = ft.Container(
        padding=20,
        border_radius=14,
        bgcolor="#1E293B",
        border=ft.Border.all(1, "#334155"),
        content=ft.Column(
            spacing=14,
            controls=[
                path_input,
                ft.Row(
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                    spacing=10,
                    controls=[
                        ft.Row(spacing=10, controls=[browse_file_btn, browse_folder_btn]),
                        generate_btn,
                    ],
                ),
            ],
        ),
    )

    page.add(
        ft.Container(
            width=720,
            content=ft.Column(
                spacing=18,
                controls=[
                    header,
                    input_card,
                    loader_card,
                    limit_card,
                    error_card,
                    result_card,
                ],
            ),
        )
    )


if __name__ == "__main__":
    ft.run(main, assets_dir=str(resource_path("assets")))
