import unittest
from unittest.mock import patch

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

    @patch.object(server.pyautogui, "press")
    def test_press_key_rejects_unlisted_key(self, press):
        with self.assertRaises(ValueError):
            server.press_key("f12")

        press.assert_not_called()


if __name__ == "__main__":
    unittest.main()
