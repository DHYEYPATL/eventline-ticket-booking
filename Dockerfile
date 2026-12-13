FROM node:24-slim AS web
WORKDIR /build
COPY frontend/package*.json ./
RUN npm ci
COPY frontend/ .
RUN npm run build

FROM python:3.12-slim
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 \
    EVENTLINE_DB=/data/eventline.sqlite3 EVENTLINE_FRONTEND=/app/frontend
WORKDIR /app
COPY backend/requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt \
    && groupadd --system eventline \
    && useradd --system --gid eventline eventline \
    && mkdir -p /data \
    && chown eventline:eventline /data
COPY backend/ticketing ./ticketing
COPY --from=web /build/dist ./frontend
USER eventline
EXPOSE 8000
VOLUME ["/data"]
CMD ["uvicorn", "ticketing.app:app", "--host", "0.0.0.0", "--port", "8000"]
