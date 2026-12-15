FROM python:3.14.8-slim

WORKDIR /app

RUN apt-get update \
    && apt-get install -y --no-install-recommends tzdata libportaudio2 libsndfile1 alsa-utils \
    && rm -rf /var/lib/apt/lists/*

ARG ENABLE_GPIO=0

RUN if [ "$ENABLE_GPIO" = "1" ]; then \
    apt-get update && \
    apt-get install -y --no-install-recommends build-essential && \
    python -m pip install --no-cache-dir gpiozero \
    https://github.com/adafruit/lgpio-python-wheels/raw/main/wheels/lgpio-0.2.2.0-cp314-cp314-linux_aarch64.whl \
    rpi-ws281x && \
    rm -rf /var/lib/apt/lists/*; \
    fi

ENV TZ=Asia/Taipei
ENV PYTHONUNBUFFERED=1
ENV PYTHONDONTWRITEBYTECODE=1

COPY requirements.txt .
RUN python -m pip install --no-cache-dir -r requirements.txt

COPY . .

EXPOSE 8000

CMD ["python", "web_app.py"]
