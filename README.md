## 勞大"照"你

## Concept Development 專案簡介
在每個平常的夜晚，你是否覺得孤單寂寞又寒冷，覺得室內燈光枯燥乏味，我們的勞大聲控燈來"照"你，不只有老大磁性嗓音的聲音回饋，甚至還可以叫醒好友，鬧鐘、到計時多功能應用
## System Architructure 系統架構
<img width="977" height="697" alt="messageImage_1797579794481" src="https://github.com/user-attachments/assets/75a084a1-53e2-4759-b135-12bc61740b6e" />

## Implementation Resources 使用資源

- 自製燈罩
- Raspberry Pi 4
- 燈條 ×1
- 麵包板 ×1
- 杜邦線 ×3
- 可接線喇叭 ×1
- 可接線麥克風 ×1
- USB 轉接線 ×2
<img width="250" height="200" alt="S__136888335_0" src="https://github.com/user-attachments/assets/9a917945-3a14-4364-afcb-acefdaab00d4" />
<img width="250" height="200" alt="螢幕擷取畫面 2026-12-16 144159" src="https://github.com/user-attachments/assets/1c1ea02a-fac7-4edc-9221-225b0ef33a90" />
<img width="250" height="200" alt="螢幕擷取畫面 2026-12-17 164908" src="https://github.com/user-attachments/assets/e5af18a6-c3c7-4ac5-9761-1a2b668549f5" />



## Existing Library/Software

- Python
- HTML/CSS/JAVAScript
- Google Speech Recognition：Python SpeechRecognition 套件呼叫
- Open-Meteo API：取得埔里天氣資料
- Web Speech API：瀏覽器語音辨識
- Raspberry Pi CLI:GPIO輸出
- Git/Github:版本控制
## Implementation Process

1. 建立樹莓派與 WS2812B LED 燈環硬體環境，設定燈珠數量與 GPIO 腳位。

2. 封裝 Python LED 控制模組，支援實體燈環與模擬模式。

3. 建立麥克風錄音與語音辨識流程，辨識「老人」、「開燈」及「關燈」指令。

4. 透過本機 API 或 SSH Tunnel 將語音指令傳送至樹莓派控制 LED。

5. 使用 sounddevice 與 soundfile 播放喚醒、開燈及關燈等音效。

6. 建立網頁控制台，整合 LED、鬧鐘、倒數計時與語音控制功能。

7. 串接 Open-Meteo 天氣 API，提供即時天氣與語音播報資訊。

8. 使用 SQLite 實作好友密鑰、登入、權限管理與叫醒紀錄。

9. 部署 HTTP／HTTPS、Nginx、防火牆及 Docker Compose 服務

## Knowledge from Lecture
- SSH:遠端操控Raspberry pi os
- Nginx:作為網頁入口將瀏覽器的 HTTP／HTTPS 請求轉送到只在 Pi 本機提供服務的 Python 網頁程式。
- Docker:將 Python 程式和執行環境包在容器中；Docker Compose 負責建立、啟動與維護容器。
- IPv4:管理電腦與手機使用的 IP 位址

## Installation
- Windows 安裝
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

- Raspberry Pi 安裝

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

- 本機電腦辨識語音、Pi 控制實體燈環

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

## Usage
- 聲控開關燈:只要說出喚醒詞與開/關燈命令，系統會自動辨識與傳達命令給與gpio
- 鬧鐘
- 倒數計時器
- 好友叫醒:可遠端控制好友聲控燈，隨時叫醒不怕遲到
- 天氣播報
<img width="2382" height="522" alt="mamba-IOT drawio" src="https://github.com/user-attachments/assets/175f065a-0471-46c1-aacc-a0f5d3b74cff" />


## Job Assignment
| 組員 | 工作內容 |
|-------|-------|
| 卓柏睿 |主題發想/GUI設計/系統邏輯製作  |
| 宋政賢 |主題發想/系統邏輯製作/docker、系統腳本自動部屬 |
| 馮懷立 |主題發想/燈罩實作//簡報製作  |
| 吳凱祐 |燈罩實作/簡報製作/硬體提供 |
| 呂宥蓁 |系統邏輯製作/簡報製作/硬體提供  |
