import json
import os
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import Request, urlopen

from led_controller import LedControllerError, led_controller


def get_led_api_url():
    url = os.environ.get("MAMBA_LED_API_URL", "").strip()
    if not url:
        return None

    parsed = urlsplit(url)
    if (
        parsed.scheme != "http"
        or parsed.hostname not in ("127.0.0.1", "localhost", "::1")
        or parsed.path != "/api/led"
        or parsed.query
        or parsed.fragment
    ):
        raise LedControllerError(
            "MAMBA_LED_API_URL 必須使用 SSH tunnel 的 localhost /api/led 位址"
        )
    return url


def set_led_state(on):
    if not isinstance(on, bool):
        raise ValueError("LED 狀態必須是布林值")

    url = get_led_api_url()
    if url is None:
        led_controller.set_power(on)
        return

    request = Request(
        url,
        data=json.dumps({"on": on}).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urlopen(request, timeout=3) as response:
            result = json.loads(response.read().decode("utf-8"))
    except HTTPError as error:
        details = error.read().decode("utf-8", errors="replace")
        raise LedControllerError(
            f"Pi LED 服務回報 HTTP {error.code}: {details}"
        ) from error
    except (URLError, TimeoutError) as error:
        raise LedControllerError(
            "無法連到 Pi LED 服務；請確認服務已啟動且 SSH tunnel 正在執行"
        ) from error
    except (UnicodeDecodeError, json.JSONDecodeError) as error:
        raise LedControllerError("Pi LED 服務回傳了無效回應") from error

    if not isinstance(result, dict) or result.get("led_on") is not on:
        raise LedControllerError("Pi LED 服務未確認要求的燈環狀態")
