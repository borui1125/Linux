# 勞大照你 專案解析

## 專案目標

本專案預計製作一個 IoT 聲控 LED 系統：使用者透過語音喚醒系統並下達開燈或關燈指令，系統控制 LED，並提供音效或訊息回饋。命令列主程式與音效播放已改為 Windows 可用，並以可在 Raspberry Pi 安裝的 Python 套件實作跨平台音效播放。語音喚醒與開關燈回饋音效使用 `mp3/` 內的 MP3 檔案，不參與麥克風收音或語音辨識。

目前資料夾已有語音辨識、喚醒詞、開關燈指令、音效，以及鬧鐘和倒數計時等功能。LED 控制已集中在 `led_controller.py`：Windows 使用模擬模式，Raspberry Pi 可控制 WS2812B 燈環。

## 資料夾內容

| 檔案或資料夾 | 用途 |
| --- | --- |
| `main.py` | 終端機輸入指令版；透過共用控制模組操作燈環，Windows 使用模擬模式。 |
| `mamba.py` | 麥克風聲控版。說「老大」喚醒後，可說「開燈」或「關燈」；透過共用控制模組控制 LED 並播放音效。 |
| `mamba_system.py` | 整合版，包含聲控、鬧鐘、倒數計時與終端機狀態查詢。 |
| `led_controller.py` | 共用 LED 控制模組；Windows 預設模擬，Raspberry Pi 自動使用 WS2812B GPIO 控制。 |
| `audio_player.py` | 使用 `soundfile` 解碼並透過 `sounddevice` 播放 MP3／AIFF 音效，供命令列程式共用。 |
| `requirements.txt` | 列出語音辨識、麥克風、音效播放與錄音測試所需的 Python 套件。 |
| `alarm.py` | 獨立的智慧鬧鐘程式。 |
| `timer.py` | 獨立的倒數計時程式。 |
| `voice.py` | 麥克風錄音與 Google 語音辨識測試。 |
| `test_mic.py` | 麥克風錄音測試，會產生 `test.wav`。 |
| `audio/` | 鬧鐘與計時器使用的 AIFF 音效。 |
| `mp3/man.mp3` | 說出「老大」喚醒系統時播放。 |
| `mp3/what.mp3` | 說出「開燈」時播放。 |
| `mp3/manbaout.mp3` | 說出「關燈」時播放。 |

## 聲控流程

`mamba.py` 與 `mamba_system.py` 的主要流程如下：

1. 使用實體麥克風與 `sounddevice` 錄音；偵測到語音結束後約 0.8 秒停止，最長錄音 4 秒。
2. 將錄音交給 `SpeechRecognition`，呼叫 Google 語音辨識服務辨識繁體中文。
3. 系統待機時等待「老大」作為喚醒詞。
4. 喚醒後辨識「開燈」、「關燈」或「取消」等指令。
5. 呼叫共用 LED 控制模組更新燈環及軟體狀態；喚醒、開燈及關燈時分別播放 `mp3/man.mp3`、`mp3/what.mp3` 及 `mp3/manbaout.mp3`。

## 目前限制與注意事項

- **燈珠數量需依實物設定：** `MAMBA_LED_COUNT` 預設為 16；請依實際燈環數量設定，避免只點亮部分 LED。
- **Windows 為模擬模式：** 實際 GPIO 輸出只在 Raspberry Pi 上啟用；其他平台可設定 `MAMBA_LED_MODE=mock` 明確使用模擬模式。
- **音效播放：** 命令列程式透過 `soundfile` 和 `sounddevice` 播放音效，避免依賴 macOS 專用的 `afplay`。喚醒、開燈及關燈時分別播放 `mp3/man.mp3`、`mp3/what.mp3` 及 `mp3/manbaout.mp3`；鬧鐘與計時器提醒音沿用 `audio/` 內的 AIFF 檔案。
- **語音辨識需要網路：** Google 語音辨識服務需要網路連線；網路不通時，程式會回報辨識服務連線錯誤。
- **麥克風套件：** 聲控相關程式會用到 `sounddevice` 和 `SpeechRecognition`；`test_mic.py` 另外使用 `numpy`。套件已列於 `requirements.txt`。Raspberry Pi 若無法初始化麥克風，需先安裝 PortAudio 系統套件並確認麥克風裝置。
- **功能有部分重複：** `main.py` 是鍵盤模擬，`mamba.py` 是聲控版，`mamba_system.py` 是整合版。建議確認主要展示入口，其他檔案保留為獨立測試用途。

## 安裝與使用

### Python 套件

| 套件 | 用途 |
| --- | --- |
| `sounddevice` | 從實體麥克風錄音，並透過電腦／樹莓派的音訊裝置播放音效。 |
| `soundfile` | 解碼 `mp3/` 內的 MP3 和 `audio/` 內的 AIFF 音效。 |
| `SpeechRecognition` | 將麥克風錄音送至 Google 語音辨識服務；需要網路。 |
| `numpy` | `test_mic.py` 錄音測試使用；亦為音訊套件的相依套件。 |

套件都列在 `requirements.txt`，**不需要逐一搜尋或下載安裝檔**；以下 pip 指令會自動下載並安裝。

### Windows 安裝

在 PowerShell 切換到 `Mamba-IoT` 專案資料夾（或在 VS Code 開啟此資料夾的終端機），建立獨立的虛擬環境並安裝套件：

```powershell
cd "C:\Users\z7874\OneDrive\桌面\mamba\Mamba-IoT"
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

若 `py` 指令不存在，將第一行改成 `python -m venv .venv`。套件安裝完成後，可依需求執行以下入口：

| 命令 | 用途 |
| --- | --- |
| `.\.venv\Scripts\python.exe main.py` | 鍵盤模擬版；輸入「老大」、「開燈」、「關燈」、「狀態」、「時間」或「離開」。 |
| `.\.venv\Scripts\python.exe mamba.py` | 實體麥克風聲控；先說「老大」，再說「開燈」或「關燈」。 |
| `.\.venv\Scripts\python.exe mamba_system.py` | 聲控加鬧鐘／倒數計時整合版。終端機指令有 `alarm 07:30`、`timer 10`、`status`、`cancel`。 |
| `.\.venv\Scripts\python.exe alarm.py` | 單獨執行鬧鐘。 |
| `.\.venv\Scripts\python.exe timer.py` | 單獨執行倒數計時。 |
| `.\.venv\Scripts\python.exe web_app.py` | 啟動網頁控制台，然後用 Chrome／Edge 開啟 <http://127.0.0.1:8000>。 |

`voice.py` 和 `test_mic.py` 是麥克風測試程式。聲控功能需允許應用程式使用麥克風，並保持網路連線。

### Raspberry Pi 安裝

：

```bash
sudo apt update
sudo apt install python3-venv portaudio19-dev
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python main.py
```

安裝完成後，也可把最後一行改成 `python mamba.py`、`python mamba_system.py` 或 `python web_app.py`。請確認 Pi 已連接可用的麥克風及喇叭，且有網路可使用 Google 語音辨識。Raspberry Pi 上會自動啟用 WS2812B GPIO 控制；請先依後續說明安裝控制套件並確認接線。

WS2812B 控制使用額外的 `rpi_ws281x` 套件（不加入 Windows 共用的 `requirements.txt`）。在 Raspberry Pi 安裝：

```bash
python -m pip install rpi_ws281x
```

預設使用 BCM GPIO18（實體 pin 12）、16 顆燈珠，開燈時全環白光、亮度 30%。請在執行程式前依燈環實際數量設定 `MAMBA_LED_COUNT`；也可用 `MAMBA_LED_PIN` 指定 BCM 腳位。若需在 Pi 上暫時停用 GPIO，可設 `MAMBA_LED_MODE=mock`。實際硬體模式通常需要依 Raspberry Pi OS 權限設定執行。

例如燈環有 24 顆時，在啟動程式前執行：

```bash
export MAMBA_LED_COUNT=24
export MAMBA_LED_PIN=18
python mamba.py
```

接線注意：燈環以外部 5V 電源供電，燈環 GND 與 Raspberry Pi GND 共地；GPIO18 的資料訊號接燈環 Din，並建議使用 3.3V 至 5V 邏輯電平轉換器及資料線串聯電阻。不要由 GPIO 腳位或未確認供電能力的 Pi 端子直接供應燈環電流。

### 本機電腦辨識語音、Pi 控制實體燈環

本機 `mamba.py` 使用本機麥克風收音，經 Google 語音辨識服務辨識（需要網路；辨識不是離線進行），再透過 SSH tunnel 將開關燈請求送到 Pi。Pi 的 bridge 只監聽 `127.0.0.1`，不要改成對外網路監聽。

先從 Windows PowerShell 專案根目錄，將 bridge 和共用控制模組複製到 Pi 的 `~/Linux`（依你的 SSH 主機名稱或 IP 調整 `pi@pi`）：

```powershell
scp .\led_bridge_server.py pi@pi:/home/pi/Linux/
scp .\led_controller.py pi@pi:/home/pi/Linux/
```

確保 Pi 的 `.venv` 已安裝 `rpi_ws281x`。在 Pi 的 SSH 終端啟動服務：

```bash
cd ~/Linux
sudo -E env MAMBA_LED_COUNT=28 MAMBA_LED_PIN=18 \
  /home/pi/Linux/.venv/bin/python /home/pi/Linux/led_bridge_server.py
```

在本機 Windows PowerShell 的另一個終端建立 SSH tunnel，保持此終端開啟：

```powershell
ssh -N -L 8765:127.0.0.1:8765 pi@pi
```

然後在本機專案終端執行聲控程式：

```powershell
$env:MAMBA_LED_MODE = "mock"
$env:MAMBA_LED_API_URL = "http://127.0.0.1:8765/api/led"
.\.venv\Scripts\python.exe mamba.py
```

說「老大」喚醒後，說「開燈」或「關燈」。若 Pi bridge 或 SSH tunnel 未啟動，程式會回報控制連線錯誤。`MAMBA_LED_COUNT` 請依燈環實際顆數設定。

## 建議的後續工作

1. **確認硬體平台：** 選擇 Raspberry Pi、ESP32 或其他能控制 LED 的平台，並決定語音辨識在哪個裝置上執行。
2. **確認 LED 硬體設定：** 依燈環實際燈珠數量設定 `MAMBA_LED_COUNT`，並確認電源、共地、資料腳位及訊號電平。
3. **統一主程式與回饋方式：** 建議以 `mamba_system.py` 為整合入口，明確定義語音指令、LED 控制和成功／失敗回饋。
4. **處理平台相容性：** 依目標裝置設定麥克風、音效輸出與 GPIO，並實際測試語音辨識服務。
5. **補充執行說明與相依套件：** 維護相依套件清單，記錄安裝方式、啟動指令、硬體接線與故障排除方法。
6. **測試主要情境：** 測試喚醒、開燈、關燈、無法辨識語音、網路中斷，以及 LED 狀態與實體輸出是否一致。

## 網頁控制台

`index.html` 提供 LED 開關、瀏覽器語音辨識、鬧鐘和倒數計時操作。`web_app.py` 使用 Python 標準函式庫提供本機 API，不需額外安裝 Python 套件；LED 操作則共用 `led_controller.py`。若瀏覽器無法播放音效，網頁會嘗試使用瀏覽器語音合成播報回饋訊息。

原有的 `mamba.py`、`alarm.py` 和 `timer.py` 是啟動後直接進入終端機互動迴圈的獨立程式，不能直接匯入網頁伺服器使用。因此網頁版在 `web_app.py` 提供相同的喚醒、LED、鬧鐘和倒數控制邏輯；語音辨識則由瀏覽器處理，再把辨識文字送到 Python API。

在 Windows PowerShell 切換到此資料夾並完成上述套件安裝後，啟動服務：

```powershell
.\.venv\Scripts\python.exe web_app.py
```

服務啟動後，以 Chrome 或 Edge 開啟 <http://127.0.0.1:8000>。網頁語音控制由瀏覽器的 Web Speech API 處理，需允許瀏覽器使用麥克風；喚醒、開燈及關燈時分別播放 `mp3/man.mp3`、`mp3/what.mp3` 及 `mp3/manbaout.mp3`。網頁會顯示目前是實體燈環或模擬模式。結束服務時，在執行中的終端機按 `Ctrl+C`。

## 總結

目前專案已具備聲控互動、音效回饋及 WS2812B 燈環控制；仍需依實物設定燈珠數量並測試整體語音輸入到硬體輸出的流程。
