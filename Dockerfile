# MathOS website — docker build -t mathos-web . && docker run -p 8000:8000 -v mathos-data:/data mathos-web
FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 MATHOS_WEB_DATA=/data
WORKDIR /app
COPY requirements-web.txt ./
RUN pip install --no-cache-dir -r requirements-web.txt && useradd --create-home --uid 10001 mathos && mkdir /data && chown mathos /data
COPY mathos ./mathos
COPY content ./content
COPY ui ./ui
USER mathos
VOLUME /data
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=5s CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/healthz')"
CMD ["python", "-m", "mathos.web", "serve", "--host", "0.0.0.0", "--port", "8000"]
