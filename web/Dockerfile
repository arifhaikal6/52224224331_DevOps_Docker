FROM python:3.12-slim
ENV PYTHONUNBUFFERED=1 STALL_NAME="Warung Selera Jalanan" PORT=8080 DB_PATH=/data/orders.db
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
RUN useradd --create-home --uid 10001 appuser && mkdir /data && chown appuser /data
COPY . .
USER appuser
EXPOSE 8080
HEALTHCHECK --interval=15s --timeout=3s --start-period=10s CMD ["python", "-c", "import urllib.request as u; u.urlopen('http://127.0.0.1:8080/health')"]
CMD ["sh", "-c", "exec gunicorn --bind 0.0.0.0:$PORT --workers 1 --threads 8 app:app"]
