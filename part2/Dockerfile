FROM python:3.12-slim

WORKDIR /app

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PORT=8000 \
    DATA_DIR=/data

COPY app/ ./app/

EXPOSE 8000

CMD ["python", "-m", "app.server"]
