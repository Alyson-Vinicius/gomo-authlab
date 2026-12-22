FROM python:3.12-slim
WORKDIR /app
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 AUTHLAB_DATA_DIR=/app/data
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt && mkdir -p /app/data && touch /app/data/.init && chown 10001:10001 /app/data
COPY backend/ backend/
COPY web/ web/
USER 10001:10001
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=5s --start-period=10s CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health/database',timeout=3)"
CMD ["python","-m","uvicorn","backend.main:app","--host","0.0.0.0","--port","8000","--no-proxy-headers"]
