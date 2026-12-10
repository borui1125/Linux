import os
import sys
import unittest
from types import SimpleNamespace
from unittest.mock import call, patch

with patch.dict(os.environ, {"MAMBA_LED_MODE": "mock"}):
    from led_controller import LedController, LedControllerError
    import web_app


class FakeStrip:
    def __init__(self, *settings):
        self.settings = settings
        self.pixels = {}
        self.show_count = 0

    def begin(self):
        pass

    def setPixelColor(self, index, color):
        self.pixels[index] = color

    def show(self):
        self.show_count += 1


class LedControllerTests(unittest.TestCase):
    def test_mock_mode_does_not_require_gpio_library(self):
        controller = LedController(mode="mock")

        controller.set_power(True)
        controller.set_power(False)

        self.assertEqual(controller.mode, "mock")

    def test_ws281x_mode_sets_all_pixels_white_and_then_off(self):
        strips = []

        def create_strip(*settings):
            strip = FakeStrip(*settings)
            strips.append(strip)
            return strip

        fake_module = SimpleNamespace(
            Adafruit_NeoPixel=create_strip,
            Color=lambda red, green, blue: (red, green, blue),
            ws=SimpleNamespace(WS2811_STRIP_GRB=123),
        )

        with patch.dict(sys.modules, {"rpi_ws281x": fake_module}):
            controller = LedController(mode="ws281x", led_count=3, pin=18)

        strip = strips[0]
        self.assertEqual(strip.settings[0:2], (3, 18))
        self.assertEqual(strip.settings[5], 76)
        controller.set_power(True)
        self.assertEqual(
            strip.pixels,
            {0: (255, 255, 255), 1: (255, 255, 255), 2: (255, 255, 255)},
        )

        controller.set_power(False)
        self.assertEqual(
            strip.pixels,
            {0: (0, 0, 0), 1: (0, 0, 0), 2: (0, 0, 0)},
        )

    def test_rejects_non_positive_led_count(self):
        with self.assertRaises(LedControllerError):
            LedController(mode="mock", led_count=0)


class WebLedControllerTests(unittest.TestCase):
    def setUp(self):
        with web_app.state_lock:
            web_app.state["led_on"] = False
            web_app.state["awake"] = False
            web_app.state["events"] = []

    def test_manual_and_voice_commands_use_shared_controller(self):
        handler = object.__new__(web_app.MambaHandler)
        with patch.object(web_app.led_controller, "set_power") as set_power:
            handler.set_led({"on": True})
            with web_app.state_lock:
                web_app.state["awake"] = True
            handler.handle_voice({"text": "開燈"})

        self.assertEqual(set_power.call_args_list, [call(True), call(True)])
        self.assertTrue(web_app.state["led_on"])

    def test_failed_hardware_write_does_not_report_led_on(self):
        handler = object.__new__(web_app.MambaHandler)
        with patch.object(
            web_app.led_controller,
            "set_power",
            side_effect=LedControllerError("輸出失敗"),
        ):
            with self.assertRaises(LedControllerError):
                handler.set_led({"on": True})

        self.assertFalse(web_app.state["led_on"])


if __name__ == "__main__":
    unittest.main()
