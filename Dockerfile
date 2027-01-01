FROM python:3.15-slim

LABEL org.opencontainers.image.title="server-health-check" \
      org.opencontainers.image.description="Noise-resistant synthetic health & SLO monitoring platform" \
      org.opencontainers.image.source="https://github.com/Attrivishal/server-health-check"

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    SERVICES_CONFIG=/app/config/services.json \
    THRESHOLDS_CONFIG=/app/config/thresholds.json \
    LOG_FILE=/var/log/server-health-check/monitor.jsonl \
    HEARTBEAT_FILE=/tmp/monitor-heartbeat

WORKDIR /app
COPY requirements.txt /app/requirements.txt
COPY src/ /app/src/
COPY migrations/ /app/migrations/
COPY config/services.json config/thresholds.json /app/config/

RUN apt-get update \
    && apt-get upgrade -y \
    && apt-get clean \
    && rm -rf /var/lib/apt/lists/* \
    && pip install --no-cache-dir -r /app/requirements.txt \
    && mkdir -p /var/log/server-health-check \
    && mkdir -p /var/lib/server-health-check \
    && chown -R 10001:10001 /app /var/log/server-health-check /var/lib/server-health-check /tmp

USER 10001:10001

HEALTHCHECK --interval=10s --timeout=3s --start-period=5s --retries=3 \
  CMD python -c "from pathlib import Path; import os,time,sys; p=Path(os.getenv('HEARTBEAT_FILE','/tmp/monitor-heartbeat')); sys.exit(0 if p.exists() and time.time()-p.stat().st_mtime < 30 else 1)"

CMD ["python", "/app/src/health_monitor.py"]



