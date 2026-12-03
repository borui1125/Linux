# Mamba-IoT 專案解析

## 專案目標

本專案預計製作一個 IoT 聲控 LED 系統：使用者透過語音喚醒系統並下達開燈或關燈指令，系統控制 LED，並提供音效或訊息回饋。命令列主程式與音效播放已改為 Windows 可用，並以可在 Raspberry Pi 安裝的 Python 套件實作跨平台音效播放。語音喚醒與開關燈回饋音效使用 `mp3/` 內的 MP3 檔案，不參與麥克風收音或語音辨識。

目前資料夾已有語音辨識、喚醒詞、開關燈指令、音效，以及鬧鐘和倒數計時等功能雛形。不過 LED 目前仍是由程式變數模擬，尚未連接實體硬體。

## 資料夾內容

| 檔案或資料夾 | 用途 |
| --- | --- |
| `main.py` | 終端機輸入指令的模擬版，可輸入「開燈」、「關燈」等指令查看程式回應。 |
| `mamba.py` | 麥克風聲控版。說「老大」喚醒後，可說「開燈」或「關燈」；目前只修改程式中的 LED 狀態並播放音效。 |
| `mamba_system.py` | 整合版，包含聲控、鬧鐘、倒數計時與終端機狀態查詢。 |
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
5. 更新程式中的 `led_on` 狀態；喚醒、開燈及關燈時分別播放 `mp3/man.mp3`、`mp3/what.mp3` 及 `mp3/manbaout.mp3`。

## 目前限制與注意事項

- **尚未控制實體 LED：** `led_on = True/False` 只是軟體狀態，畫面上的「LED 已開啟（模擬）」也只是文字回應。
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

在 Raspberry Pi OS 的終端機執行：

```bash
sudo apt update
sudo apt install python3-venv portaudio19-dev
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python main.py
```

安裝完成後，也可把最後一行改成 `python mamba.py`、`python mamba_system.py` 或 `python web_app.py`。請確認 Pi 已連接可用的麥克風及喇叭，且有網路可使用 Google 語音辨識。實際 LED GPIO 控制尚未實作；目前開關燈仍是軟體模擬。

## 建議的後續工作

1. **確認硬體平台：** 選擇 Raspberry Pi、ESP32 或其他能控制 LED 的平台，並決定語音辨識在哪個裝置上執行。
2. **實作 LED 控制：** 將模擬用的 `led_on` 狀態替換為實際 GPIO 或控制板輸出，並依照硬體規格接線及使用限流電阻。
3. **統一主程式與回饋方式：** 建議以 `mamba_system.py` 為整合入口，明確定義語音指令、LED 控制和成功／失敗回饋。
4. **處理平台相容性：** 依目標裝置設定麥克風、音效輸出與 GPIO，並實際測試語音辨識服務。
5. **補充執行說明與相依套件：** 維護相依套件清單，記錄安裝方式、啟動指令、硬體接線與故障排除方法。
6. **測試主要情境：** 測試喚醒、開燈、關燈、無法辨識語音、網路中斷，以及 LED 狀態與實體輸出是否一致。

## 網頁控制台

`index.html` 提供 LED 模擬開關、瀏覽器語音辨識、鬧鐘和倒數計時操作。`web_app.py` 使用 Python 標準函式庫提供本機 API，不需額外安裝 Python 套件。若瀏覽器無法播放音效，網頁會嘗試使用瀏覽器語音合成播報回饋訊息。

原有的 `mamba.py`、`alarm.py` 和 `timer.py` 是啟動後直接進入終端機互動迴圈的獨立程式，不能直接匯入網頁伺服器使用。因此網頁版在 `web_app.py` 提供相同的喚醒／LED 模擬、鬧鐘和倒數控制邏輯；語音辨識則由瀏覽器處理，再把辨識文字送到 Python API。

在 Windows PowerShell 切換到此資料夾並完成上述套件安裝後，啟動服務：

```powershell
.\.venv\Scripts\python.exe web_app.py
```

服務啟動後，以 Chrome 或 Edge 開啟 <http://127.0.0.1:8000>。網頁語音控制由瀏覽器的 Web Speech API 處理，需允許瀏覽器使用麥克風；喚醒、開燈及關燈時分別播放 `mp3/man.mp3`、`mp3/what.mp3` 及 `mp3/manbaout.mp3`。LED 仍是模擬狀態，尚未連接實體硬體。結束服務時，在執行中的終端機按 `Ctrl+C`。

## 總結

目前專案已具備聲控互動與音效回饋的原型。要完成「IoT 聲控回饋 LED 燈」，主要還需要接上並控制實體 LED、確認目標平台相容性，並測試整體語音輸入到硬體輸出的流程。
