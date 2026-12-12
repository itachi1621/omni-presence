FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY main.py exampleconfig.json runningApps.py ./

# Pre-create data/ so bind mounts and non-root UIDs can write caches cleanly
RUN mkdir -p /app/data && chmod 777 /app/data

CMD ["python", "-u", "main.py"]
