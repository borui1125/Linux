FROM python:3.14.8-slim

WORKDIR /app

RUN apt-get update \
    && apt-get install -y --no-install-recommends tzdata \
    && rm -rf /var/lib/apt/lists/*

ARG ENABLE_GPIO=0

RUN if [ "$ENABLE_GPIO" = "1" ]; then \
    python -m pip install --no-cache-dir gpiozero \
    https://github.com/adafruit/lgpio-python-wheels/raw/main/wheels/lgpio-0.2.2.0-cp314-cp314-linux_aarch64.whl; \
    fi

ENV TZ=Asia/Taipei
ENV PYTHONUNBUFFERED=1
ENV PYTHONDONTWRITEBYTECODE=1

COPY . .

EXPOSE 8000

CMD ["python", "web_app.py"]
