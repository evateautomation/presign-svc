#!/usr/bin/env python3
# presign-server.py - presign GET object URLs for S3/MinIO

from flask import Flask, request, jsonify
from botocore.client import Config
import boto3
import os

app = Flask(__name__)

MINIO_ENDPOINT = os.environ.get("MINIO_ENDPOINT")       # e.g. https://minio.example.com or http://minio:9000
MINIO_ACCESS   = os.environ.get("MINIO_ACCESS")
MINIO_SECRET   = os.environ.get("MINIO_SECRET")
MINIO_REGION   = os.environ.get("MINIO_REGION", "us-east-1")
MINIO_VERIFY   = os.environ.get("MINIO_VERIFY_TLS", "true").lower() not in ("0","false","no")
API_KEY        = os.environ.get("PRESIGN_API_KEY")      # optional: require X-API-KEY

def make_s3_client():
    return boto3.client(
        "s3",
        aws_access_key_id=MINIO_ACCESS,
        aws_secret_access_key=MINIO_SECRET,
        endpoint_url=MINIO_ENDPOINT,
        region_name=MINIO_REGION,
        verify=MINIO_VERIFY,
        config=Config(signature_version="s3v4", s3={"addressing_style":"path"}),
    )

@app.route("/health")
def health():
    return jsonify({"ok": True})

@app.route("/presign", methods=["GET"])
def presign():
    # API key check if configured
    if API_KEY:
        key = request.headers.get("X-API-KEY") or request.args.get("api_key")
        if not key or key != API_KEY:
            return jsonify({"error":"unauthorized"}), 401

    bucket = request.args.get("bucket")
    object_key = request.args.get("key")
    expires = request.args.get("expires", "3600")
    filename = request.args.get("filename")

    if not bucket or not object_key:
        return jsonify({"error":"bucket and key query params required (e.g. ?bucket=BUCKET&key=path/to/file)"}), 400

    try:
        expires = int(expires)
        if expires <= 0 or expires > 7*24*3600:
            # limit to max 7 days for safety
            expires = max(1, min(expires, 7*24*3600))
    except Exception:
        return jsonify({"error":"expires must be integer seconds"}), 400

    s3 = make_s3_client()
    params = {"Bucket": bucket, "Key": object_key}
    if filename:
        params["ResponseContentDisposition"] = f'attachment; filename="{filename}"'

    try:
        url = s3.generate_presigned_url("get_object", Params=params, ExpiresIn=expires)
    except Exception as e:
        app.logger.exception("presign error")
        return jsonify({"error":"presign_failed","details": str(e)}), 500

    return jsonify({"url": url, "expires": expires})

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 8080)))
