"""Local MCP tools for controlling the visible desktop."""

from __future__ import annotations

from io import BytesIO
from typing import Literal

import pyautogui
from mcp.server.fastmcp import FastMCP, Image
from mcp.types import ToolAnnotations
from pywinauto import Desktop

mcp = FastMCP("computer-control")

pyautogui.FAILSAFE = True
pyautogui.PAUSE = 0.1

MAX_TEXT_LENGTH = 500
MAX_SCROLL_AMOUNT = 5
MAX_MOVE_DURATION = 2.0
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


def main() -> None:
    """Inicia o servidor MCP pelo transporte stdio."""
    mcp.run(transport="stdio")


if __name__ == "__main__":
    main()

