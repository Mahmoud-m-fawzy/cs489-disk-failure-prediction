FROM python:3.12-slim

WORKDIR /app
RUN pip install --no-cache-dir "boto3>=1.34.0,<2.0.0"

COPY inference_app.py /app/inference_app.py
COPY runs/aws-2026-12-10/cs489-evidence/experiments /app/runs/aws-2026-12-10/cs489-evidence/experiments

EXPOSE 8080
ENV PORT=8080
ENV AWS_REGION=us-east-1
ENV CS489_LOG_GROUP=/cs489/phase2/disk-failure-prediction

HEALTHCHECK --interval=15s --timeout=3s CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8080/health')" || exit 1
CMD ["python", "/app/inference_app.py", "--port", "8080"]
