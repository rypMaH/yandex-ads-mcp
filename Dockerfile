FROM python:3.12-slim AS production

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /app

RUN useradd --system --uid 10001 --no-create-home --shell /usr/sbin/nologin appuser

COPY requirements.txt ./
# Pin the MCP SDK used by the HTTP transport. The stdio package allows mcp>=1.0.
RUN pip install -r requirements.txt "mcp==1.30.0"

COPY http_server.py server.py tools_direct_extra.py tools_metrika.py tools_audience.py ./

USER appuser
EXPOSE 8765

HEALTHCHECK --interval=30s --timeout=5s --start-period=25s --retries=3 \
  CMD python -c "import urllib.request;urllib.request.urlopen('http://127.0.0.1:8765/healthz', timeout=4)"

CMD ["python", "http_server.py"]
