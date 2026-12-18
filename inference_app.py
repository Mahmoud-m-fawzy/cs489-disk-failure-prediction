#!/usr/bin/env python3
"""
CS489 Phase 2 — Scalable Disk Failure Prediction Web Dashboard & REST API.

Runs on Amazon EC2 instances inside Private Subnets (us-east-1a / us-east-1b)
behind an Application Load Balancer and Auto Scaling Group.
- Authenticates via EC2 IAM Instance Profile (IMDSv2) — zero hardcoded keys.
- Reads trained LightGBM models and validation-calibrated thresholds directly
  from Amazon S3 (results/raw-7d/ and results/raw-30d/) via boto3, and writes
  audit prediction records back to S3 (results/live-predictions/).
- Streams application logs to Amazon CloudWatch Logs and custom metrics to
  Amazon CloudWatch Metrics.
"""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import math
import os
from pathlib import Path
import socket
import threading
import time
import urllib.error
import urllib.request
import uuid

SMART_BASE = [f"smart_{n}_raw" for n in (5, 9, 187, 188, 194, 197, 198)]
SMART_TEMPORAL = (
    SMART_BASE
    + [f"{c}_delta_1d" for c in SMART_BASE]
    + [f"{c}_delta_7d" for c in SMART_BASE]
)

PRESETS = {
    "healthy": {
        "label": "Healthy ST4000DM000 Drive",
        "serial_number": "Z304H8K2",
        "features": {
            "smart_5_raw": 0, "smart_9_raw": 28450, "smart_187_raw": 0,
            "smart_188_raw": 0, "smart_194_raw": 24, "smart_197_raw": 0, "smart_198_raw": 0,
            "smart_5_raw_delta_1d": 0, "smart_9_raw_delta_1d": 24, "smart_187_raw_delta_1d": 0,
            "smart_188_raw_delta_1d": 0, "smart_194_raw_delta_1d": 0, "smart_197_raw_delta_1d": 0, "smart_198_raw_delta_1d": 0,
            "smart_5_raw_delta_7d": 0, "smart_9_raw_delta_7d": 168, "smart_187_raw_delta_7d": 0,
            "smart_188_raw_delta_7d": 0, "smart_194_raw_delta_7d": 0, "smart_197_raw_delta_7d": 0, "smart_198_raw_delta_7d": 0,
        },
    },
    "degrading": {
        "label": "Early Degradation (Watchlist @ 1% FPR)",
        "serial_number": "Z302M19P",
        "features": {
            "smart_5_raw": 8, "smart_9_raw": 41200, "smart_187_raw": 2,
            "smart_188_raw": 0, "smart_194_raw": 29, "smart_197_raw": 8, "smart_198_raw": 8,
            "smart_5_raw_delta_1d": 0, "smart_9_raw_delta_1d": 24, "smart_187_raw_delta_1d": 1,
            "smart_188_raw_delta_1d": 0, "smart_194_raw_delta_1d": 1, "smart_197_raw_delta_1d": 0, "smart_198_raw_delta_1d": 0,
            "smart_5_raw_delta_7d": 8, "smart_9_raw_delta_7d": 168, "smart_187_raw_delta_7d": 2,
            "smart_188_raw_delta_7d": 0, "smart_194_raw_delta_7d": 2, "smart_197_raw_delta_7d": 8, "smart_198_raw_delta_7d": 8,
        },
    },
    "critical": {
        "label": "Imminent Failure Spike (Alert @ 0.1% FPR)",
        "serial_number": "S3019X7F",
        "features": {
            "smart_5_raw": 184, "smart_9_raw": 46820, "smart_187_raw": 26,
            "smart_188_raw": 2, "smart_194_raw": 31, "smart_197_raw": 48, "smart_198_raw": 48,
            "smart_5_raw_delta_1d": 32, "smart_9_raw_delta_1d": 24, "smart_187_raw_delta_1d": 7,
            "smart_188_raw_delta_1d": 1, "smart_194_raw_delta_1d": 1, "smart_197_raw_delta_1d": 16, "smart_198_raw_delta_1d": 16,
            "smart_5_raw_delta_7d": 144, "smart_9_raw_delta_7d": 168, "smart_187_raw_delta_7d": 24,
            "smart_188_raw_delta_7d": 2, "smart_194_raw_delta_7d": 2, "smart_197_raw_delta_7d": 40, "smart_198_raw_delta_7d": 40,
        },
    },
}


class LightGBMTextBooster:
    """Exact bit-accurate evaluator for LightGBM .txt model files (binary sigmoid)."""

    def __init__(self, model_text: str):
        self.features = []
        self.trees = []
        cur = None
        for line in model_text.splitlines():
            if line.startswith("feature_names="):
                self.features = line.split("=", 1)[1].split()
            elif line.startswith("Tree="):
                cur = {}
                self.trees.append(cur)
            elif cur is not None and "=" in line:
                k, v = line.split("=", 1)
                if k in ("split_feature", "decision_type", "left_child", "right_child"):
                    cur[k] = [int(x) for x in v.split()]
                elif k in ("threshold", "leaf_value"):
                    cur[k] = [float(x) for x in v.split()]

    def predict_proba(self, feature_map: dict) -> float:
        row = [feature_map.get(name, float("nan")) for name in self.features]
        total = 0.0
        for t in self.trees:
            sf = t["split_feature"]
            dt = t["decision_type"]
            th = t["threshold"]
            lc = t["left_child"]
            rc = t["right_child"]
            lv = t["leaf_value"]
            node = 0
            while node >= 0:
                val = row[sf[node]]
                d = dt[node]
                default_left = bool(d & 2)
                missing_zero = ((d >> 2) & 3) == 1
                is_na = val is None or (isinstance(val, float) and math.isnan(val))
                if is_na:
                    go_left = (0.0 <= th[node]) if missing_zero else default_left
                else:
                    go_left = default_left if (missing_zero and val == 0.0) else (val <= th[node])
                node = lc[node] if go_left else rc[node]
            total += lv[-node - 1]
        if total >= 0:
            return 1.0 / (1.0 + math.exp(-total))
        ez = math.exp(total)
        return ez / (1.0 + ez)


def query_imdsv2() -> dict:
    """Fetch EC2 instance metadata securely via IMDSv2."""
    info = {
        "instance_id": socket.gethostname(),
        "availability_zone": os.environ.get("AWS_AZ", "local"),
        "instance_type": "local",
        "region": os.environ.get("AWS_REGION", "us-east-1"),
    }
    try:
        req = urllib.request.Request(
            "http://169.254.169.254/latest/api/token",
            method="PUT",
            headers={"X-aws-ec2-metadata-token-ttl-seconds": "60"},
        )
        with urllib.request.urlopen(req, timeout=0.6) as resp:
            token = resp.read().decode("utf-8")
        headers = {"X-aws-ec2-metadata-token": token}
        for key, path in (
            ("instance_id", "instance-id"),
            ("availability_zone", "placement/availability-zone"),
            ("instance_type", "instance-type"),
            ("region", "placement/region"),
        ):
            r = urllib.request.Request(f"http://169.254.169.254/latest/meta-data/{path}", headers=headers)
            with urllib.request.urlopen(r, timeout=0.6) as m:
                info[key] = m.read().decode("utf-8")
    except Exception:
        pass
    return info


class CloudTelemetrySink:
    """Direct boto3 S3 read/write + CloudWatch Logs & Metrics sink."""

    def __init__(self, bucket: str | None, region: str, log_group: str, instance_info: dict):
        self.bucket = bucket
        self.region = region
        self.log_group = log_group
        self.instance_info = instance_info
        self.s3 = None
        self.cw = None
        self.logs = None
        self.log_stream = f"{instance_info['instance_id']}-{int(time.time())}"
        self._lock = threading.Lock()
        self._logs_ready = False
        if bucket:
            try:
                import boto3
                self.s3 = boto3.client("s3", region_name=region)
                self.cw = boto3.client("cloudwatch", region_name=region)
                self.logs = boto3.client("logs", region_name=region)
            except Exception as exc:
                print(f"[warn] boto3 client init skipped: {exc}", flush=True)

    def read_text_from_s3(self, key: str) -> str:
        if not self.s3 or not self.bucket:
            raise FileNotFoundError("S3 not configured")
        obj = self.s3.get_object(Bucket=self.bucket, Key=key)
        return obj["Body"].read().decode("utf-8")

    def record_prediction(self, payload: dict):
        ts = datetime.now(timezone.utc)
        if self.s3 and self.bucket:
            key = f"results/live-predictions/{ts.strftime('%Y-%m-%d')}/{payload['request_id']}.json"
            try:
                self.s3.put_object(
                    Bucket=self.bucket,
                    Key=key,
                    Body=(json.dumps(payload, indent=2) + "\n").encode("utf-8"),
                    ContentType="application/json",
                    ServerSideEncryption="AES256",
                )
                payload["s3_audit_uri"] = f"s3://{self.bucket}/{key}"
            except Exception as exc:
                payload["s3_audit_error"] = str(exc)

        if self.cw:
            try:
                alert_val = 1.0 if payload["alert_7d_01pct_fpr"] else 0.0
                self.cw.put_metric_data(
                    Namespace="CS489/DiskFailurePrediction",
                    MetricData=[
                        {"MetricName": "PredictionsCount", "Value": 1.0, "Unit": "Count"},
                        {"MetricName": "HighRiskDiskAlerts", "Value": alert_val, "Unit": "Count"},
                    ],
                )
            except Exception:
                pass

        if self.logs and self.log_group:
            with self._lock:
                try:
                    if not self._logs_ready:
                        try:
                            self.logs.create_log_group(logGroupName=self.log_group)
                        except Exception:
                            pass
                        try:
                            self.logs.create_log_stream(
                                logGroupName=self.log_group, logStreamName=self.log_stream
                            )
                        except Exception:
                            pass
                        self._logs_ready = True
                    self.logs.put_log_events(
                        logGroupName=self.log_group,
                        logStreamName=self.log_stream,
                        logEvents=[
                            {
                                "timestamp": int(ts.timestamp() * 1000),
                                "message": json.dumps(payload),
                            }
                        ],
                    )
                except Exception:
                    pass


class ModelRegistry:
    """Loads 7-day and 30-day LightGBM models directly from S3 (or local fallback)."""

    def __init__(self, sink: CloudTelemetrySink, local_evidence_dir: Path):
        self.models = {}
        self.thresholds = {}
        self.source = "local-evidence"
        for horizon in (7, 30):
            metrics = self._load_json(
                sink,
                f"results/raw-{horizon}d/metrics.json",
                local_evidence_dir / f"raw-{horizon}d/metrics.json",
            )
            for variant in ("temporal_weighted", "snapshot_unweighted"):
                txt = self._load_text(
                    sink,
                    f"results/raw-{horizon}d/{variant}.txt",
                    local_evidence_dir / f"raw-{horizon}d/{variant}.txt",
                )
                self.models[(horizon, variant)] = LightGBMTextBooster(txt)
                ops = metrics["results"][variant]["operating_points"]
                self.thresholds[(horizon, variant)] = {
                    "0.001": ops["0.001"]["threshold"],
                    "0.01": ops["0.01"]["threshold"],
                    "ap": metrics["results"][variant]["average_precision"],
                    "test_recall_001": ops["0.001"]["test_recall"],
                    "test_fpr_001": ops["0.001"]["test_fpr"],
                }

    def _load_text(self, sink: CloudTelemetrySink, s3_key: str, local_path: Path) -> str:
        if sink.s3 and sink.bucket:
            try:
                text = sink.read_text_from_s3(s3_key)
                self.source = f"s3://{sink.bucket}/results/"
                return text
            except Exception as exc:
                print(f"[info] Fallback to local {local_path} ({exc})", flush=True)
        return local_path.read_text(encoding="utf-8")

    def _load_json(self, sink: CloudTelemetrySink, s3_key: str, local_path: Path) -> dict:
        return json.loads(self._load_text(sink, s3_key, local_path))

    def evaluate(self, features: dict) -> dict:
        clean = {}
        for k in SMART_TEMPORAL:
            v = features.get(k, None)
            if v in ("", None):
                clean[k] = float("nan")
            else:
                clean[k] = float(v)
        out = {}
        for horizon in (7, 30):
            prop_score = self.models[(horizon, "temporal_weighted")].predict_proba(clean)
            base_score = self.models[(horizon, "snapshot_unweighted")].predict_proba(clean)
            prop_meta = self.thresholds[(horizon, "temporal_weighted")]
            base_meta = self.thresholds[(horizon, "snapshot_unweighted")]
            th_001 = prop_meta["0.001"]
            th_01 = prop_meta["0.01"]
            if th_001 is not None and prop_score >= th_001:
                status = "CRITICAL ALERT (0.1% FPR Budget)"
            elif th_01 is not None and prop_score >= th_01:
                status = "WATCHLIST WARNING (1.0% FPR Budget)"
            else:
                status = "HEALTHY / NORMAL"
            out[f"{horizon}d"] = {
                "proposed_temporal_weighted_score": round(prop_score, 6),
                "baseline_snapshot_unweighted_score": round(base_score, 6),
                "threshold_01pct_fpr": round(th_001, 6) if th_001 else None,
                "threshold_1pct_fpr": round(th_01, 6) if th_01 else None,
                "alert_triggered": bool(th_001 is not None and prop_score >= th_001),
                "baseline_alert_triggered": bool(
                    base_meta["0.001"] is not None and base_score >= base_meta["0.001"]
                ),
                "status": status,
            }
        return out


HTML_PAGE = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>CS489 Phase 2 · AWS Disk Failure Prediction Service</title>
<style>
  :root { --bg:#0f172a; --card:#1e293b; --border:#334155; --text:#f8fafc; --muted:#94a3b8; --accent:#38bdf8; --ok:#22c55e; --warn:#f59e0b; --crit:#ef4444; }
  body { font-family: system-ui, -apple-system, sans-serif; background: var(--bg); color: var(--text); margin: 0; padding: 24px; }
  .wrap { max-width: 1080px; margin: 0 auto; }
  .banner { display:flex; flex-wrap:wrap; justify-content:space-between; align-items:center; gap:12px; background:var(--card); border:1px solid var(--border); border-radius:12px; padding:18px 22px; margin-bottom:20px; }
  h1 { font-size: 1.35rem; margin: 0 0 4px 0; }
  .sub { color: var(--muted); font-size: 0.9rem; }
  .badges { display:flex; gap:8px; flex-wrap:wrap; }
  .badge { background:#0b1220; border:1px solid var(--border); border-radius:999px; padding:6px 12px; font-size:0.82rem; color:var(--accent); font-weight:600; }
  .grid { display:grid; grid-template-columns: 1.25fr 1fr; gap:20px; }
  @media (max-width: 860px) { .grid { grid-template-columns: 1fr; } }
  .card { background:var(--card); border:1px solid var(--border); border-radius:12px; padding:20px; }
  .card h2 { margin:0 0 12px 0; font-size:1.05rem; color:var(--accent); }
  .presets { display:flex; gap:8px; flex-wrap:wrap; margin-bottom:16px; }
  button { cursor:pointer; border:1px solid var(--border); background:#0f172a; color:var(--text); padding:8px 14px; border-radius:8px; font-weight:600; font-size:0.85rem; }
  button:hover { border-color:var(--accent); }
  button.primary { background:#0284c7; border-color:#0284c7; width:100%; padding:11px; font-size:0.95rem; margin-top:12px; }
  .fields { display:grid; grid-template-columns: repeat(3, 1fr); gap:10px; }
  .field label { display:block; font-size:0.75rem; color:var(--muted); margin-bottom:3px; }
  .field input { width:100%; box-sizing:border-box; padding:7px 8px; border-radius:6px; border:1px solid var(--border); background:#0f172a; color:var(--text); font-size:0.85rem; }
  .result-box { border:1px solid var(--border); background:#0f172a; border-radius:10px; padding:14px; margin-bottom:12px; }
  .status { font-weight:700; font-size:0.95rem; margin-bottom:6px; }
  .ok { color:var(--ok); } .warn { color:var(--warn); } .crit { color:var(--crit); }
  .kv { display:flex; justify-content:space-between; font-size:0.86rem; padding:4px 0; border-bottom:1px solid #1e293b; }
  .meta { font-size:0.8rem; color:var(--muted); margin-top:10px; word-break:break-all; }
</style>
</head>
<body>
<div class="wrap">
  <div class="banner">
    <div>
      <h1>CS489 Phase 2 · Cloud Disk Failure Prediction (ST4000DM000)</h1>
      <div class="sub">Proposed Temporal + Balanced Class-Weighted LightGBM vs Snapshot Unweighted Baseline</div>
    </div>
    <div class="badges">
      <span class="badge">Instance: __INSTANCE_ID__</span>
      <span class="badge">AZ: __AZ__</span>
      <span class="badge">Model Source: __SOURCE__</span>
    </div>
  </div>
  <div class="grid">
    <div class="card">
      <h2>1. SMART Telemetry Input (Raw + 1d / 7d Lag Deltas)</h2>
      <div class="presets">
        <button type="button" onclick="loadPreset('healthy')">Healthy Drive Preset</button>
        <button type="button" onclick="loadPreset('degrading')">Early Degradation Preset</button>
        <button type="button" onclick="loadPreset('critical')">Imminent Failure Preset</button>
      </div>
      <div class="fields" id="formFields"></div>
      <button type="button" class="primary" onclick="runPredict()">Evaluate Failure Risk on AWS EC2</button>
    </div>
    <div class="card">
      <h2>2. Live Cloud Prediction &amp; Alert Decision</h2>
      <div id="output">Select a preset or enter SMART values and click <b>Evaluate Failure Risk</b>.</div>
      <h2 style="margin-top:18px;">3. Audited AWS Benchmark Summary (7.46 GB Raw Data)</h2>
      <div class="result-box">
        <div class="kv"><span>7-Day Average Precision (Baseline &rarr; Proposed)</span><b>0.83% &rarr; 10.50% (12.7&times;)</b></div>
        <div class="kv"><span>7-Day Recall @ 0.1% Validation FPR Budget</span><b>10.38% &rarr; 25.66% (2.47&times;)</b></div>
        <div class="kv"><span>7-Day Realized Test FPR (Budget &le; 0.100%)</span><b>0.065% (Passed)</b></div>
        <div class="kv"><span>30-Day Average Precision (Baseline &rarr; Proposed)</span><b>7.76% &rarr; 17.14% (2.21&times;)</b></div>
      </div>
    </div>
  </div>
</div>
<script>
const PRESETS = __PRESETS_JSON__;
const FEATURES = __FEATURES_JSON__;
const container = document.getElementById('formFields');
FEATURES.forEach(f => {
  const d = document.createElement('div');
  d.className = 'field';
  d.innerHTML = `<label>${f}</label><input id="f_${f}" type="number" step="any" value="0">`;
  container.appendChild(d);
});
function loadPreset(name) {
  const p = PRESETS[name].features;
  FEATURES.forEach(f => { document.getElementById('f_' + f).value = p[f] ?? 0; });
  runPredict(PRESETS[name].serial_number);
}
async function runPredict(serial='ST4000-DEMO') {
  const features = {};
  FEATURES.forEach(f => {
    const v = document.getElementById('f_' + f).value;
    features[f] = v === '' ? null : Number(v);
  });
  const res = await fetch('/api/predict', {
    method: 'POST',
    headers: {'Content-Type': 'application/json'},
    body: JSON.stringify({serial_number: serial, features})
  });
  const data = await res.json();
  const renderHorizon = (label, h) => {
    const cls = h.status.startsWith('CRITICAL') ? 'crit' : (h.status.startsWith('WATCHLIST') ? 'warn' : 'ok');
    return `<div class="result-box">
      <div class="status ${cls}">${label}: ${h.status}</div>
      <div class="kv"><span>Proposed (Temporal + Weighted) Risk Score</span><b>${(h.proposed_temporal_weighted_score*100).toFixed(2)}%</b></div>
      <div class="kv"><span>Baseline (Snapshot Unweighted) Score</span><span>${(h.baseline_snapshot_unweighted_score*100).toFixed(3)}%</span></div>
      <div class="kv"><span>Frozen 0.1% Validation FPR Threshold</span><span>${(h.threshold_01pct_fpr*100).toFixed(2)}%</span></div>
    </div>`;
  };
  document.getElementById('output').innerHTML =
    renderHorizon('7-Day Horizon', data.predictions['7d']) +
    renderHorizon('30-Day Horizon', data.predictions['30d']) +
    `<div class="meta">Served by EC2 <b>${data.served_by.instance_id}</b> in <b>${data.served_by.availability_zone}</b>` +
    (data.s3_audit_uri ? `<br>Direct boto3 S3 Audit: <code>${data.s3_audit_uri}</code>` : '') + `</div>`;
}
loadPreset('critical');
</script>
</body>
</html>
"""


def build_handler(registry: ModelRegistry, sink: CloudTelemetrySink, instance_info: dict):
    class Handler(BaseHTTPRequestHandler):
        def _send_json(self, code: int, obj: dict):
            body = (json.dumps(obj, indent=2) + "\n").encode("utf-8")
            self.send_response(code)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            if self.path == "/health":
                self._send_json(200, {
                    "status": "healthy",
                    "instance_id": instance_info["instance_id"],
                    "availability_zone": instance_info["availability_zone"],
                    "model_source": registry.source,
                })
                return
            if self.path == "/" or self.path.startswith("/?"):
                html = (
                    HTML_PAGE
                    .replace("__INSTANCE_ID__", instance_info["instance_id"])
                    .replace("__AZ__", instance_info["availability_zone"])
                    .replace("__SOURCE__", registry.source)
                    .replace("__PRESETS_JSON__", json.dumps(PRESETS))
                    .replace("__FEATURES_JSON__", json.dumps(SMART_TEMPORAL))
                ).encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(html)))
                self.end_headers()
                self.wfile.write(html)
                return
            self._send_json(404, {"error": "Not found"})

        def do_POST(self):
            if self.path == "/api/predict":
                length = int(self.headers.get("Content-Length", "0"))
                raw = self.rfile.read(length).decode("utf-8") if length else "{}"
                body = json.loads(raw)
                features = body.get("features", {})
                preds = registry.evaluate(features)
                record = {
                    "request_id": uuid.uuid4().hex[:12],
                    "timestamp_utc": datetime.now(timezone.utc).isoformat(),
                    "serial_number": body.get("serial_number", "UNKNOWN"),
                    "served_by": instance_info,
                    "model_source": registry.source,
                    "alert_7d_01pct_fpr": preds["7d"]["alert_triggered"],
                    "predictions": preds,
                }
                sink.record_prediction(record)
                self._send_json(200, record)
                return
            if self.path == "/api/stress":
                # Executes 2,500 batch LightGBM tree evaluations per request to test ASG CPU Target Tracking (B6)
                t0 = time.perf_counter()
                sample = PRESETS["critical"]["features"]
                for _ in range(2500):
                    registry.models[(7, "temporal_weighted")].predict_proba(sample)
                self._send_json(200, {
                    "status": "stressed",
                    "evaluations": 2500,
                    "compute_ms": round((time.perf_counter() - t0) * 1000.0, 2),
                    "served_by": instance_info,
                })
                return
            self._send_json(404, {"error": "Not found"})

        def log_message(self, fmt, *args):
            print(f"[{self.log_date_time_string()}] {fmt % args}", flush=True)

    return Handler


def main():
    parser = argparse.ArgumentParser(description="CS489 Phase 2 Scalable SMART Inference Service")
    parser.add_argument("--port", type=int, default=int(os.environ.get("PORT", "8080")))
    parser.add_argument("--s3-bucket", default=os.environ.get("CS489_S3_BUCKET"))
    parser.add_argument("--region", default=os.environ.get("AWS_REGION", "us-east-1"))
    parser.add_argument("--log-group", default=os.environ.get("CS489_LOG_GROUP", "/cs489/phase2/disk-failure-prediction"))
    parser.add_argument(
        "--local-evidence",
        type=Path,
        default=Path(__file__).resolve().parent / "runs/aws-2026-12-10/cs489-evidence/experiments",
    )
    args = parser.parse_args()

    instance_info = query_imdsv2()
    sink = CloudTelemetrySink(args.s3_bucket, args.region, args.log_group, instance_info)
    registry = ModelRegistry(sink, args.local_evidence)
    server = ThreadingHTTPServer(("0.0.0.0", args.port), build_handler(registry, sink, instance_info))
    print(
        f"CS489 Inference Service listening on 0.0.0.0:{args.port} "
        f"(AZ={instance_info['availability_zone']}, source={registry.source})",
        flush=True,
    )
    server.serve_forever()


if __name__ == "__main__":
    main()
