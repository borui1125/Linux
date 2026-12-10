import json
import os
import threading
import unittest
from http.server import ThreadingHTTPServer
from unittest.mock import patch
from urllib.request import Request, urlopen

from led_bridge import LedControllerError, get_led_api_url, set_led_state
from led_bridge_server import LedBridgeHandler


class FakeResponse:
    def __init__(self, payload):
        self.payload = payload

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        return False

    def read(self):
        return json.dumps(self.payload).encode("utf-8")


class LedBridgeTests(unittest.TestCase):
    def test_local_mode_uses_local_controller(self):
        with patch.dict(os.environ, {"MAMBA_LED_API_URL": ""}):
            with patch("led_bridge.led_controller.set_power") as set_power:
                set_led_state(True)

        set_power.assert_called_once_with(True)

    def test_remote_mode_posts_led_state_to_loopback_endpoint(self):
        response = FakeResponse({"led_on": True})
        with patch.dict(
            os.environ,
            {"MAMBA_LED_API_URL": "http://127.0.0.1:8765/api/led"},
        ):
            with patch("led_bridge.urlopen", return_value=response) as urlopen:
                set_led_state(True)

        request = urlopen.call_args.args[0]
        self.assertEqual(request.full_url, "http://127.0.0.1:8765/api/led")
        self.assertEqual(json.loads(request.data), {"on": True})

    def test_rejects_non_loopback_remote_endpoint(self):
        with patch.dict(
            os.environ,
            {"MAMBA_LED_API_URL": "http://192.168.1.10:8765/api/led"},
        ):
            with self.assertRaises(LedControllerError):
                get_led_api_url()

    def test_loopback_bridge_updates_led_and_confirms_state(self):
        server = ThreadingHTTPServer(("127.0.0.1", 0), LedBridgeHandler)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            request = Request(
                f"http://127.0.0.1:{server.server_port}/api/led",
                data=b'{"on":true}',
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with patch("led_bridge_server.led_controller.set_power") as set_power:
                with urlopen(request, timeout=2) as response:
                    result = json.loads(response.read().decode("utf-8"))

            self.assertEqual(result, {"led_on": True})
            set_power.assert_called_once_with(True)
        finally:
            server.shutdown()
            server.server_close()
            thread.join(timeout=2)


if __name__ == "__main__":
    unittest.main()
