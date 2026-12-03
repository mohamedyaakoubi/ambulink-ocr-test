# Reproduces the evaluation on the committed images, with the same Tesseract (5.5.0) and pinned
# packages and models. Sheet generation needs a browser and is not part of this image: the measured
# images are committed in data/, so anyone can re-score exactly the same pictures.
#
#   docker build -t ambulink-ocr .
#   docker run --rm ambulink-ocr pytest -q
#   docker run --rm ambulink-ocr python -m eval.run --engine ocria --split test
#   docker run --rm -v "$PWD/runs:/app/runs" ambulink-ocr python -m eval.run --engine paddle --split test
#   docker run --rm ambulink-ocr python -m ambulink_ocr.pipeline samples/fiche_fr.png --engine paddle
#
# PaddleOCR-VL-1.8 (engines paddle-vl-1.8 and routed) is read by llama-server, a separate program that
# runs best on the host's GPU (see requirements.txt and docs/experiments.md E13). The container reaches it
# through the host:
#   docker run --rm -e AMBULINK_VL_SERVER=http://host.docker.internal:8250/v1 ambulink-ocr python -m eval.run --engine routed --split test
# Its layout model (PP-DocLayoutV4) is downloaded on first use. This image runs Paddle on the CPU.
FROM python:3.11-slim-trixie

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1 \
    TESSERACT_CMD=/usr/bin/tesseract PADDLE_PDX_DISABLE_MODEL_SOURCE_CHECK=True

RUN apt-get update \
 && apt-get install -y --no-install-recommends tesseract-ocr=5.5.0-1+b1 libgl1 libglib2.0-0 libgomp1 git \
 && rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt \
 && pip install paddlepaddle==3.2.0 -i https://www.paddlepaddle.org.cn/packages/stable/cpu/ \
 && pip uninstall -y opencv-python opencv-python-headless \
 && pip install --force-reinstall --no-deps opencv-contrib-python==4.10.0.84

COPY scripts/get_models.py scripts/get_models.py
RUN python scripts/get_models.py \
 && python -c "from liteparse import models; models.pull('ocria-nano', quiet=True)"

COPY . .
# Download PaddleOCR's models once at build time, so runs do not depend on the network.
RUN python -c "from ambulink_ocr.engines.paddle import PaddleEngine as P; import numpy as np; e=P(); [e._get(l) for l in ('fr','ar')]"

CMD ["pytest", "-q"]
