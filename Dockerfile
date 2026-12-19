# Hosting (Hugging Face Spaces "Docker" or Render): runs the Python backend, opens on a public URL
FROM python:3.13-slim
RUN apt-get update && apt-get install -y --no-install-recommends libgomp1 && rm -rf /var/lib/apt/lists/*
WORKDIR /srv
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
RUN chmod -R 777 /srv/data
ENV PORT=7860
EXPOSE 7860
ENV PV_N_JOBS=1 MALLOC_ARENA_MAX=2
CMD gunicorn --preload -w 1 --threads 4 --timeout 900 -b 0.0.0.0:${PORT} app.app:app
