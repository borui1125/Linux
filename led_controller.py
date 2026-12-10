import os
import sys
import threading
from pathlib import Path


class LedControllerError(RuntimeError):
    pass


class LedController:
    def __init__(self, mode=None, led_count=None, pin=None):
        requested_mode = (mode or os.environ.get("MAMBA_LED_MODE", "auto")).lower()
        if requested_mode not in ("auto", "mock", "ws281x"):
            raise LedControllerError(
                "MAMBA_LED_MODE 必須是 auto、mock 或 ws281x"
            )

        try:
            self.led_count = int(
                led_count
                if led_count is not None
                else os.environ.get("MAMBA_LED_COUNT", "16")
            )
            self.pin = int(
                pin if pin is not None else os.environ.get("MAMBA_LED_PIN", "18")
            )
        except ValueError as error:
            raise LedControllerError(
                "MAMBA_LED_COUNT 和 MAMBA_LED_PIN 必須是整數"
            ) from error

        if self.led_count <= 0:
            raise LedControllerError("MAMBA_LED_COUNT 必須大於 0")
        if self.pin < 0:
            raise LedControllerError("MAMBA_LED_PIN 必須是有效的 BCM GPIO 編號")

        is_raspberry_pi = (
            sys.platform == "linux"
            and Path("/proc/device-tree/model").is_file()
        )
        use_hardware = requested_mode == "ws281x" or (
            requested_mode == "auto" and is_raspberry_pi
        )
        self.mode = "ws281x" if use_hardware else "mock"
        self._lock = threading.Lock()
        self._strip = None
        self._color = None

        if use_hardware:
            self._initialize_ws281x()
            self.set_power(False)

    def _initialize_ws281x(self):
        try:
            from rpi_ws281x import Adafruit_NeoPixel, Color, ws
        except ImportError as error:
            raise LedControllerError(
                "找不到 rpi_ws281x；請在 Raspberry Pi 安裝該套件，"
                "或設定 MAMBA_LED_MODE=mock"
            ) from error

        try:
            self._strip = Adafruit_NeoPixel(
                self.led_count,
                self.pin,
                800000,
                10,
                False,
                round(255 * 0.30),
                0,
                ws.WS2811_STRIP_GRB,
            )
            self._strip.begin()
        except (OSError, RuntimeError) as error:
            raise LedControllerError(f"WS2812B 初始化失敗：{error}") from error

        self._color = Color

    def set_power(self, on):
        if self.mode == "mock":
            return

        color = self._color(255, 255, 255) if on else self._color(0, 0, 0)
        try:
            with self._lock:
                for index in range(self.led_count):
                    self._strip.setPixelColor(index, color)
                self._strip.show()
        except (OSError, RuntimeError) as error:
            raise LedControllerError(f"WS2812B 輸出失敗：{error}") from error

    def close(self):
        if self.mode == "ws281x":
            self.set_power(False)


led_controller = LedController()
