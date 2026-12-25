FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    DB_PATH=/data/spyguard.db

WORKDIR /app
COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

COPY spyguard ./spyguard
RUN mkdir -p /data
VOLUME ["/data"]

CMD ["python", "-m", "spyguard"]
