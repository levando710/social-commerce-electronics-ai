FROM python:3.12-slim
WORKDIR /app
ENV HF_HOME=/opt/huggingface

COPY requirements.txt .
RUN pip install --no-cache-dir --index-url https://download.pytorch.org/whl/cpu \
    torch==2.14.1+cpu torchvision==0.29.1+cpu \
    && pip install --no-cache-dir -r requirements.txt

RUN mkdir -p /app/data /opt/huggingface
COPY download_models.py ./
COPY config/encoders.json ./config/
RUN python download_models.py
# Installed after the model download so that adding it does not fetch the encoders again.
RUN pip install --no-cache-dir catboost==1.2.10

ENV HF_HUB_OFFLINE=1
COPY main.py settings.py store.py ./
COPY search/ ./search/
COPY assistant/ ./assistant/
COPY recommend/ ./recommend/
COPY listing/ ./listing/
COPY config/ranking.json config/warnings.json config/needs.json ./config/
COPY config/catalog/ ./config/catalog/
EXPOSE 8001
CMD ["python", "-m", "uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8001"]
