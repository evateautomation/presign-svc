FROM python:3.11-slim
ENV PYTHONUNBUFFERED=1

# minimal runtime deps
RUN apt-get update && apt-get install -y --no-install-recommends ca-certificates && rm -rf /var/lib/apt/lists/*

# install python deps
RUN pip install --no-cache-dir boto3 botocore flask

WORKDIR /app
COPY presign-server.py /app/presign-server.py
RUN chmod +x /app/presign-server.py

EXPOSE 8080
CMD ["python", "/app/presign-server.py"]
