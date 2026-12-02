import unittest
from pathlib import Path
import tempfile
from unittest.mock import Mock, patch

from PIL import Image as PILImage

from computer_mcp import server


class ComputerToolTests(unittest.TestCase):
    @patch.object(server.pyautogui, "size", return_value=(1920, 1080))
    @patch.object(server.pyautogui, "click")
    def test_click_at_valid_coordinate(self, click, _size):
        result = server.click(100, 200)

        self.assertEqual(result, "Clique left (1x) em (100, 200).")
        click.assert_called_once_with(x=100, y=200, button="left", clicks=1)

    @patch.object(server.pyautogui, "size", return_value=(1920, 1080))
    @patch.object(server.pyautogui, "click")
    def test_click_rejects_coordinate_outside_screen(self, click, _size):
        with self.assertRaises(ValueError):
            server.click(1920, 200)

        click.assert_not_called()

    @patch.object(server.pyautogui, "write")
    def test_type_text_rejects_unicode(self, write):
        with self.assertRaises(ValueError):
            server.type_text("olá")

        write.assert_not_called()

    @patch.object(server.pyautogui, "write")
    def test_type_text_rejects_control_characters(self, write):
        with self.assertRaises(ValueError):
            server.type_text("line one\nline two")

        write.assert_not_called()

    @patch.object(server.pyautogui, "screenshot", return_value=PILImage.new("RGB", (2, 2)))
    def test_screenshot_returns_png_image(self, _screenshot):
        image = server.take_screenshot()

        self.assertIsInstance(image, server.Image)
        self.assertTrue(image.data.startswith(b"\x89PNG\r\n\x1a\n"))

    @patch.object(server, "Desktop")
    def test_list_open_windows_returns_visible_window_details(self, desktop):
        window = Mock()
        window.window_text.return_value = "Editor"
        window.handle = 123
        window.process_id.return_value = 456
        window.is_minimized.return_value = False
        empty_window = Mock()
        empty_window.window_text.return_value = " "
        desktop.return_value.windows.return_value = [window, empty_window]

        result = server.list_open_windows()

        self.assertEqual(
            result,
            [
                {
                    "title": "Editor",
                    "handle": 123,
                    "process_id": 456,
                    "is_minimized": False,
                }
            ],
        )
        desktop.assert_called_once_with(backend="win32")
        desktop.return_value.windows.assert_called_once_with(visible_only=True)

    @patch.object(server, "Desktop")
    def test_focus_window_restores_and_focuses_matching_window(self, desktop):
        window = Mock()
        window.handle = 123
        window.window_text.return_value = "Editor"
        window.is_minimized.return_value = True
        desktop.return_value.windows.return_value = [window]

        result = server.focus_window(123)

        self.assertEqual(result, "Janela ativada: Editor.")
        window.restore.assert_called_once_with()
        window.set_focus.assert_called_once_with()

    @patch.object(server, "Desktop")
    def test_focus_window_rejects_unknown_handle(self, desktop):
        desktop.return_value.windows.return_value = []

        with self.assertRaises(ValueError):
            server.focus_window(123)

    @patch.object(server.pyautogui, "press")
    def test_press_key_rejects_unlisted_key(self, press):
        with self.assertRaises(ValueError):
            server.press_key("f12")

        press.assert_not_called()

    def test_read_document_reads_utf8_text(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "example.txt"
            path.write_text("Conteudo de exemplo", encoding="utf-8")

            result = server.read_document(str(path))

            self.assertEqual(result["text"], "Conteudo de exemplo")
            self.assertFalse(result["truncated"])
            self.assertEqual(result["extension"], ".txt")

    def test_read_document_reads_xml_text(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "example.xml"
            path.write_text(
                "<root><item>primeiro</item><item>segundo</item></root>",
                encoding="utf-8",
            )

            result = server.read_document(str(path))

            self.assertIn("primeiro", result["text"])
            self.assertIn("segundo", result["text"])

    def test_list_document_files_filters_supported_extensions(self):
        with tempfile.TemporaryDirectory() as directory:
            folder = Path(directory)
            (folder / "dados.xlsx").write_bytes(b"x")
            (folder / "anotacoes.txt").write_text("teste", encoding="utf-8")
            (folder / "imagem.png").write_bytes(b"x")

            result = server.list_document_files(directory)

            names = {item["name"] for item in result}
            self.assertEqual(names, {"dados.xlsx", "anotacoes.txt"})

    def test_read_document_rejects_missing_file(self):
        with self.assertRaises(FileNotFoundError):
            server.read_document(r"C:\caminho\inexistente\arquivo.txt")


if __name__ == "__main__":
    unittest.main()
