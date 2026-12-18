#!/usr/bin/env python3
"""
CS489 Phase 2 — Serverless SMART Telemetry Batch Alert Evaluator (AWS Lambda, Bonus C2).

Reads incoming SMART drive-day JSON batches from Amazon S3 via boto3, loads the
trained 7-day Temporal + Weighted LightGBM booster and frozen 0.1% validation FPR
threshold from S3 (results/raw-7d/), writes alert reports to
s3://<bucket>/results/lambda-alerts/, logs to CloudWatch Logs, and emits custom
CloudWatch metrics.
"""

from datetime import datetime, timezone
import json
import math
import os
import uuid
import boto3


def parse_lgbm_booster(text: str):
    features, trees, cur = [], [], None
    for line in text.splitlines():
        if line.startswith("feature_names="):
            features = line.split("=", 1)[1].split()
        elif line.startswith("Tree="):
            cur = {}
            trees.append(cur)
        elif cur is not None and "=" in line:
            k, v = line.split("=", 1)
            if k in ("split_feature", "decision_type", "left_child", "right_child"):
                cur[k] = [int(x) for x in v.split()]
            elif k in ("threshold", "leaf_value"):
                cur[k] = [float(x) for x in v.split()]
    return features, trees


def score_record(features, trees, record: dict) -> float:
    row = [
        float("nan") if record.get(f) in (None, "") else float(record[f])
        for f in features
    ]
    total = 0.0
    for t in trees:
        node = 0
        sf, dt, th, lc, rc, lv = (
            t["split_feature"],
            t["decision_type"],
            t["threshold"],
            t["left_child"],
            t["right_child"],
            t["leaf_value"],
        )
        while node >= 0:
            val = row[sf[node]]
            d = dt[node]
            def_left = bool(d & 2)
            miss_zero = ((d >> 2) & 3) == 1
            if math.isnan(val):
                left = (0.0 <= th[node]) if miss_zero else def_left
            else:
                left = def_left if (miss_zero and val == 0.0) else (val <= th[node])
            node = lc[node] if left else rc[node]
        total += lv[-node - 1]
    return 1.0 / (1.0 + math.exp(-total)) if total >= 0 else math.exp(total) / (1.0 + math.exp(total))


def lambda_handler(event, context):
    region = os.environ.get("AWS_REGION", "us-east-1")
    bucket = event.get("bucket") or os.environ["CS489_S3_BUCKET"]
    input_key = event.get("input_key")
    if not input_key and "Records" in event:
        s3_rec = event["Records"][0]["s3"]
        bucket = s3_rec["bucket"]["name"]
        input_key = s3_rec["object"]["key"]
    input_key = input_key or "raw/incoming/sample_smart_batch.json"

    s3 = boto3.client("s3", region_name=region)
    cw = boto3.client("cloudwatch", region_name=region)

    model_txt = s3.get_object(Bucket=bucket, Key="results/raw-7d/temporal_weighted.txt")["Body"].read().decode("utf-8")
    metrics = json.loads(s3.get_object(Bucket=bucket, Key="results/raw-7d/metrics.json")["Body"].read().decode("utf-8"))
    threshold = metrics["results"]["temporal_weighted"]["operating_points"]["0.001"]["threshold"]
    features, trees = parse_lgbm_booster(model_txt)

    batch = json.loads(s3.get_object(Bucket=bucket, Key=input_key)["Body"].read().decode("utf-8"))
    records = batch["drives"] if isinstance(batch, dict) and "drives" in batch else batch

    evaluated = []
    alerts = 0
    for item in records:
        prob = score_record(features, trees, item.get("features", item))
        triggered = bool(prob >= threshold)
        if triggered:
            alerts += 1
        evaluated.append({
            "serial_number": item.get("serial_number", "UNKNOWN"),
            "model": item.get("model", "ST4000DM000"),
            "risk_score_7d": round(prob, 6),
            "threshold_01pct_fpr": round(threshold, 6),
            "alert_triggered": triggered,
        })

    report_id = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ") + "-" + uuid.uuid4().hex[:6]
    output_key = f"results/lambda-alerts/{report_id}.json"
    summary = {
        "report_id": report_id,
        "evaluated_utc": datetime.now(timezone.utc).isoformat(),
        "source_s3_uri": f"s3://{bucket}/{input_key}",
        "output_s3_uri": f"s3://{bucket}/{output_key}",
        "total_drives": len(evaluated),
        "alerts_triggered": alerts,
        "results": evaluated,
    }
    s3.put_object(
        Bucket=bucket,
        Key=output_key,
        Body=(json.dumps(summary, indent=2) + "\n").encode("utf-8"),
        ContentType="application/json",
        ServerSideEncryption="AES256",
    )
    cw.put_metric_data(
        Namespace="CS489/DiskFailurePrediction",
        MetricData=[
            {"MetricName": "LambdaDrivesEvaluated", "Value": float(len(evaluated)), "Unit": "Count"},
            {"MetricName": "HighRiskDiskAlerts", "Value": float(alerts), "Unit": "Count"},
        ],
    )
    print(json.dumps({"event": "lambda_batch_scored", "report_id": report_id, "alerts": alerts, "total": len(evaluated)}))
    return {"statusCode": 200, "body": summary}
