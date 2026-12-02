"""Local MCP tools for controlling the visible desktop."""

from __future__ import annotations

from io import BytesIO
import shutil
import subprocess
import tempfile
import xml.etree.ElementTree as ElementTree
from pathlib import Path
from typing import Literal

import pyautogui
import openpyxl
import xlrd
from docx import Document as DocxDocument
from mcp.server.fastmcp import FastMCP, Image
from mcp.types import ToolAnnotations
from pypdf import PdfReader
from pywinauto import Desktop

mcp = FastMCP("computer-control")

pyautogui.FAILSAFE = True
pyautogui.PAUSE = 0.1

MAX_TEXT_LENGTH = 500
MAX_SCROLL_AMOUNT = 5
MAX_MOVE_DURATION = 2.0
MAX_DOCUMENT_SIZE_MB = 100
MAX_DOCUMENT_TEXT_CHARS = 250_000
DOCUMENT_EXTENSIONS = {
    ".txt", ".csv", ".tsv", ".md", ".markdown", ".json", ".xml",
    ".html", ".htm", ".rtf", ".pdf", ".doc", ".docx", ".xls", ".xlsx",
    ".ods", ".odt",
}
ALLOWED_KEYS = {
    "enter",
    "tab",
    "esc",
    "backspace",
    "delete",
    "space",
    "up",
    "down",
    "left",
    "right",
    "home",
    "end",
    "pageup",
    "pagedown",
}


def _validate_position(x: int, y: int) -> None:
    width, height = pyautogui.size()
    if not (0 <= x < width and 0 <= y < height):
        raise ValueError(f"Coordenada fora da tela ({width}x{height}).")


@mcp.tool(annotations=ToolAnnotations(readOnlyHint=True))
def get_screen_size() -> dict[str, int]:
    """Retorna a largura e a altura da tela principal em pixels."""
    width, height = pyautogui.size()
    return {"width": width, "height": height}


@mcp.tool(annotations=ToolAnnotations(readOnlyHint=True))
def take_screenshot() -> Image:
    """Captura a tela principal e a retorna como imagem para inspeção visual."""
    screenshot = pyautogui.screenshot()
    buffer = BytesIO()
    screenshot.save(buffer, format="PNG")
    return Image(data=buffer.getvalue(), format="png")


@mcp.tool(annotations=ToolAnnotations(readOnlyHint=True))
def list_open_windows() -> list[dict[str, str | int | bool]]:
    """Lista janelas abertas com título, handle, processo e estado minimizado."""
    windows = Desktop(backend="win32").windows(visible_only=True)
    result = []
    for window in windows:
        title = window.window_text().strip()
        if title:
            result.append(
                {
                    "title": title,
                    "handle": window.handle,
                    "process_id": window.process_id(),
                    "is_minimized": window.is_minimized(),
                }
            )
    return result


@mcp.tool(
    annotations=ToolAnnotations(
        readOnlyHint=False,
        destructiveHint=False,
        idempotentHint=False,
        openWorldHint=True,
    )
)
def focus_window(handle: int) -> str:
    """Restaura e traz para frente uma janela listada por list_open_windows."""
    if handle <= 0:
        raise ValueError("handle deve ser um identificador positivo.")

    windows = Desktop(backend="win32").windows(visible_only=True)
    for window in windows:
        if window.handle == handle:
            title = window.window_text().strip()
            if window.is_minimized():
                window.restore()
            window.set_focus()
            return f"Janela ativada: {title}."

    raise ValueError(
        "Janela não encontrada entre as janelas abertas. "
        "Atualize a lista com list_open_windows."
    )


@mcp.tool(
    annotations=ToolAnnotations(
        readOnlyHint=False,
        destructiveHint=False,
        idempotentHint=False,
        openWorldHint=True,
    )
)
def move_mouse(x: int, y: int, duration: float = 0.2) -> str:
    """Move o cursor para uma coordenada visível; duração máxima: 2 segundos."""
    _validate_position(x, y)
    if not 0 <= duration <= MAX_MOVE_DURATION:
        raise ValueError(f"duration deve estar entre 0 e {MAX_MOVE_DURATION}.")
    pyautogui.moveTo(x, y, duration=duration)
    return f"Cursor movido para ({x}, {y})."


@mcp.tool(
    annotations=ToolAnnotations(
        readOnlyHint=False,
        destructiveHint=True,
        idempotentHint=False,
        openWorldHint=True,
    )
)
def click(
    x: int,
    y: int,
    button: Literal["left", "right", "middle"] = "left",
    clicks: int = 1,
) -> str:
    """Clica na tela em uma coordenada; permite no máximo dois cliques."""
    _validate_position(x, y)
    if clicks not in (1, 2):
        raise ValueError("clicks deve ser 1 ou 2.")
    pyautogui.click(x=x, y=y, button=button, clicks=clicks)
    return f"Clique {button} ({clicks}x) em ({x}, {y})."


@mcp.tool(
    annotations=ToolAnnotations(
        readOnlyHint=False,
        destructiveHint=True,
        idempotentHint=False,
        openWorldHint=True,
    )
)
def type_text(text: str, interval: float = 0.02) -> str:
    """Digita até 500 caracteres ASCII na janela em foco."""
    if not text or len(text) > MAX_TEXT_LENGTH:
        raise ValueError(f"text deve conter entre 1 e {MAX_TEXT_LENGTH} caracteres.")
    if not text.isascii() or not text.isprintable():
        raise ValueError(
            "PyAutoGUI digita somente ASCII imprimível com segurança; "
            "use caracteres sem acento nesta ferramenta."
        )
    if not 0 <= interval <= 0.2:
        raise ValueError("interval deve estar entre 0 e 0.2 segundos.")
    pyautogui.write(text, interval=interval)
    return f"Texto digitado ({len(text)} caracteres)."


@mcp.tool(
    annotations=ToolAnnotations(
        readOnlyHint=False,
        destructiveHint=True,
        idempotentHint=False,
        openWorldHint=True,
    )
)
def press_key(key: str) -> str:
    """Pressiona uma tecla permitida: Enter, Tab, Esc, setas e navegação."""
    normalized_key = key.lower()
    if normalized_key not in ALLOWED_KEYS:
        raise ValueError(f"Tecla não permitida. Opções: {', '.join(sorted(ALLOWED_KEYS))}.")
    pyautogui.press(normalized_key)
    return f"Tecla pressionada: {normalized_key}."


@mcp.tool(
    annotations=ToolAnnotations(
        readOnlyHint=False,
        destructiveHint=True,
        idempotentHint=False,
        openWorldHint=True,
    )
)
def scroll(amount: int) -> str:
    """Rola a janela em foco até cinco unidades para cima ou para baixo."""
    if amount == 0 or abs(amount) > MAX_SCROLL_AMOUNT:
        raise ValueError(
            f"amount deve estar entre -{MAX_SCROLL_AMOUNT} e "
            f"{MAX_SCROLL_AMOUNT}, exceto 0."
        )
    pyautogui.scroll(amount)
    return f"Rolagem executada: {amount}."


def _resolve_document_path(path: str) -> Path:
    if not path or not path.strip():
        raise ValueError("path deve conter o caminho do documento.")
    document = Path(path).expanduser()
    if not document.is_absolute():
        document = Path.cwd() / document
    document = document.resolve()
    if not document.exists():
        raise FileNotFoundError(f"Documento não encontrado: {document}")
    if not document.is_file():
        raise ValueError(f"O caminho não é um arquivo: {document}")
    size_mb = document.stat().st_size / (1024 * 1024)
    if size_mb > MAX_DOCUMENT_SIZE_MB:
        raise ValueError(
            f"Documento excede o limite de {MAX_DOCUMENT_SIZE_MB} MB."
        )
    return document


def _limit_document_text(text: str) -> tuple[str, bool]:
    if len(text) <= MAX_DOCUMENT_TEXT_CHARS:
        return text, False
    return text[:MAX_DOCUMENT_TEXT_CHARS], True


def _read_plain_document(document: Path) -> str:
    for encoding in ("utf-8-sig", "utf-16", "cp1252", "latin-1"):
        try:
            return document.read_text(encoding=encoding)
        except UnicodeDecodeError:
            continue
    raise ValueError("Não foi possível identificar a codificação do documento.")


def _read_xml_document(document: Path) -> str:
    try:
        root = ElementTree.parse(document).getroot()
    except ElementTree.ParseError as error:
        raise ValueError(f"XML inválido: {error}") from error
    parts = []
    if root.text and root.text.strip():
        parts.append(root.text.strip())
    for element in root.iter():
        if element.tag:
            tag = str(element.tag).split("}", 1)[-1]
            text = (element.text or "").strip()
            tail = (element.tail or "").strip()
            if text:
                parts.append(f"[{tag}] {text}")
            if tail:
                parts.append(tail)
    return "\n".join(dict.fromkeys(parts))


def _read_html_document(document: Path) -> str:
    from html.parser import HTMLParser

    class _TextExtractor(HTMLParser):
        def __init__(self) -> None:
            super().__init__()
            self.parts: list[str] = []

        def handle_data(self, data: str) -> None:
            text = data.strip()
            if text:
                self.parts.append(text)

    parser = _TextExtractor()
    parser.feed(_read_plain_document(document))
    return "\n".join(parser.parts)


def _read_docx_document(document: Path) -> str:
    doc = DocxDocument(document)
    parts = [paragraph.text for paragraph in doc.paragraphs if paragraph.text]
    for table in doc.tables:
        for row in table.rows:
            parts.append(" | ".join(cell.text for cell in row.cells))
    return "\n".join(parts)


def _read_pdf_document(document: Path, page_start: int, page_end: int | None) -> dict:
    reader = PdfReader(str(document))
    if page_start < 1:
        raise ValueError("page_start deve ser maior ou igual a 1.")
    start = page_start - 1
    if page_end is not None and page_end < page_start:
        raise ValueError("page_end deve ser maior ou igual a page_start.")
    end = len(reader.pages) if page_end is None else min(page_end, len(reader.pages))
    parts = []
    for index in range(start, end):
        if index >= len(reader.pages):
            break
        page_text = reader.pages[index].extract_text() or ""
        parts.append(f"[Página {index + 1}]\n{page_text}")
    text, truncated = _limit_document_text("\n\n".join(parts))
    return {
        "pages": len(reader.pages),
        "selected_pages": f"{page_start}-{end}",
        "text": text,
        "truncated": truncated,
    }


def _read_excel_xlsx(document: Path, sheet: str | None) -> dict:
    workbook = openpyxl.load_workbook(document, read_only=True, data_only=True)
    sheet_names = workbook.sheetnames
    names = sheet_names if sheet is None else [sheet]
    if sheet is not None and sheet not in sheet_names:
        workbook.close()
        raise ValueError(
            f"A aba '{sheet}' não existe. Abas disponíveis: {', '.join(sheet_names)}."
        )
    parts = []
    for name in names:
        worksheet = workbook[name]
        parts.append(f"[Aba: {name}]")
        for row in worksheet.iter_rows(values_only=True):
            values = ["" if value is None else str(value) for value in row]
            if any(values):
                parts.append("\t".join(values))
    workbook.close()
    text, truncated = _limit_document_text("\n".join(parts))
    return {"sheet_names": sheet_names, "text": text, "truncated": truncated}


def _read_excel_xls(document: Path, sheet: str | None) -> dict:
    workbook = xlrd.open_workbook(str(document), on_demand=True)
    sheet_names = workbook.sheet_names()
    names = sheet_names if sheet is None else [sheet]
    if sheet is not None and sheet not in sheet_names:
        raise ValueError(
            f"A aba '{sheet}' não existe. Abas disponíveis: {', '.join(sheet_names)}."
        )
    parts = []
    for name in names:
        worksheet = workbook.sheet_by_name(name)
        parts.append(f"[Aba: {name}]")
        for row_index in range(worksheet.nrows):
            values = [str(value) for value in worksheet.row_values(row_index)]
            if any(value for value in values):
                parts.append("\t".join(values))
    text, truncated = _limit_document_text("\n".join(parts))
    return {"sheet_names": sheet_names, "text": text, "truncated": truncated}


def _read_rtf_or_office_document(document: Path) -> str:
    soffice = shutil.which("soffice")
    if not soffice:
        raise ValueError(
            "Para este formato, instale LibreOffice ou converta o arquivo "
            "para DOCX, ODT, TXT ou PDF."
        )
    with tempfile.TemporaryDirectory() as temp_directory:
        result = subprocess.run(
            [
                soffice,
                "--headless",
                "--convert-to",
                "txt:Text",
                "--outdir",
                temp_directory,
                str(document),
            ],
            capture_output=True,
            text=True,
            timeout=60,
            check=False,
        )
        if result.returncode != 0:
            raise ValueError(
                f"Não foi possível converter o documento: {result.stderr.strip()}"
            )
        converted = Path(temp_directory) / f"{document.stem}.txt"
        if not converted.exists():
            raise ValueError("O LibreOffice não produziu o arquivo de texto esperado.")
        return converted.read_text(encoding="utf-8")


@mcp.tool(annotations=ToolAnnotations(readOnlyHint=True))
def list_document_files(
    directory: str = ".",
    recursive: bool = False,
) -> list[dict[str, str | int | bool]]:
    """Lista documentos suportados em uma pasta local."""
    folder = Path(directory).expanduser()
    if not folder.is_absolute():
        folder = Path.cwd() / folder
    folder = folder.resolve()
    if not folder.exists():
        raise FileNotFoundError(f"Pasta não encontrada: {folder}")
    if not folder.is_dir():
        raise ValueError(f"O caminho não é uma pasta: {folder}")
    iterator = folder.rglob("*") if recursive else folder.iterdir()
    result = []
    for item in iterator:
        if not item.is_file() or item.suffix.lower() not in DOCUMENT_EXTENSIONS:
            continue
        result.append(
            {
                "path": str(item),
                "name": item.name,
                "extension": item.suffix.lower(),
                "size_bytes": item.stat().st_size,
            }
        )
    return sorted(result, key=lambda item: str(item["path"]).lower())


@mcp.tool(annotations=ToolAnnotations(readOnlyHint=True))
def read_document(
    path: str,
    sheet: str | None = None,
    page_start: int = 1,
    page_end: int | None = None,
) -> dict:
    """Le texto de PDF, Word, Excel, TXT, XML, HTML, RTF, CSV e outros documentos."""
    document = _resolve_document_path(path)
    extension = document.suffix.lower()
    if extension not in DOCUMENT_EXTENSIONS:
        raise ValueError(
            f"Formato não suportado '{extension}'. "
            f"Formatos: {', '.join(sorted(DOCUMENT_EXTENSIONS))}."
        )

    metadata = {
        "path": str(document),
        "name": document.name,
        "extension": extension,
        "size_bytes": document.stat().st_size,
    }

    if extension in {".txt", ".csv", ".tsv", ".md", ".markdown", ".json"}:
        text, truncated = _limit_document_text(_read_plain_document(document))
        return {**metadata, "text": text, "truncated": truncated}
    if extension == ".xml":
        text, truncated = _limit_document_text(_read_xml_document(document))
        return {**metadata, "text": text, "truncated": truncated}
    if extension in {".html", ".htm"}:
        text, truncated = _limit_document_text(_read_html_document(document))
        return {**metadata, "text": text, "truncated": truncated}
    if extension == ".docx":
        text, truncated = _limit_document_text(_read_docx_document(document))
        return {**metadata, "text": text, "truncated": truncated}
    if extension == ".pdf":
        return {**metadata, **_read_pdf_document(document, page_start, page_end)}
    if extension == ".xlsx":
        return {**metadata, **_read_excel_xlsx(document, sheet)}
    if extension == ".xls":
        return {**metadata, **_read_excel_xls(document, sheet)}
    if extension in {".doc", ".rtf", ".ods", ".odt"}:
        text, truncated = _limit_document_text(
            _read_rtf_or_office_document(document)
        )
        return {**metadata, "text": text, "truncated": truncated}
    raise ValueError(f"Formato não suportado: {extension}")


def main() -> None:
    """Inicia o servidor MCP pelo transporte stdio."""
    mcp.run(transport="stdio")


if __name__ == "__main__":
    main()

