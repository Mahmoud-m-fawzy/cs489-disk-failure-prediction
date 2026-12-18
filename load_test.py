#!/usr/bin/env python3
"""
CS489 Phase 2 — Load & High-Availability Verifier for ALB + Auto Scaling Group (Criterion B6).

Sends concurrent prediction requests to the Application Load Balancer endpoint,
reports request distribution across Availability Zones and EC2 instances, and
generates sustained load to exercise the Auto Scaling Group Target Tracking policy.
"""

import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor, as_completed
import json
import time
import urllib.request

PAYLOAD = json.dumps({
    "serial_number": "S3019X7F-LOADTEST",
    "features": {
        "smart_5_raw": 184, "smart_9_raw": 46820, "smart_187_raw": 26,
        "smart_188_raw": 2, "smart_194_raw": 31, "smart_197_raw": 48, "smart_198_raw": 48,
        "smart_5_raw_delta_1d": 32, "smart_9_raw_delta_1d": 24, "smart_187_raw_delta_1d": 7,
        "smart_188_raw_delta_1d": 1, "smart_194_raw_delta_1d": 1, "smart_197_raw_delta_1d": 16, "smart_198_raw_delta_1d": 16,
        "smart_5_raw_delta_7d": 144, "smart_9_raw_delta_7d": 168, "smart_187_raw_delta_7d": 24,
        "smart_188_raw_delta_7d": 2, "smart_194_raw_delta_7d": 2, "smart_197_raw_delta_7d": 40, "smart_198_raw_delta_7d": 40,
    },
}).encode("utf-8")


def send_one(url: str) -> tuple[str, str, float]:
    t0 = time.perf_counter()
    req = urllib.request.Request(
        url.rstrip("/") + "/api/predict",
        data=PAYLOAD,
        method="POST",
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=10) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    dt_ms = (time.perf_counter() - t0) * 1000.0
    served = data.get("served_by", {})
    return served.get("availability_zone", "?"), served.get("instance_id", "?"), dt_ms


def send_stress(url: str) -> tuple[str, str, float]:
    t0 = time.perf_counter()
    req = urllib.request.Request(
        url.rstrip("/") + "/api/stress",
        data=b"{}",
        method="POST",
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=20) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    dt_ms = (time.perf_counter() - t0) * 1000.0
    served = data.get("served_by", {})
    return served.get("availability_zone", "?"), served.get("instance_id", "?"), dt_ms


def main():
    parser = argparse.ArgumentParser(description="Verify Multi-AZ ALB routing and trigger ASG CPU scale-out")
    parser.add_argument("alb_url", help="Application Load Balancer base URL, e.g. http://cs489-alb-...amazonaws.com")
    parser.add_argument("--requests", type=int, default=100, help="Total requests to dispatch")
    parser.add_argument("--concurrency", type=int, default=16, help="Concurrent worker threads")
    parser.add_argument("--stress-seconds", type=int, default=0,
                        help="Sustained heavy LightGBM batch scoring duration (e.g. 180s) to push ASG CPU > 50%% and trigger scale-out (2 -> 4 instances)")
    args = parser.parse_args()

    if args.stress_seconds > 0:
        print(f"Running sustained ASG CPU stress test for {args.stress_seconds}s across {args.concurrency} workers...")
        deadline = time.time() + args.stress_seconds
        az_counts, inst_counts, total = Counter(), Counter(), 0
        with ThreadPoolExecutor(max_workers=args.concurrency) as pool:
            while time.time() < deadline:
                futs = [pool.submit(send_stress, args.alb_url) for _ in range(args.concurrency)]
                for f in as_completed(futs):
                    try:
                        az, inst, _ = f.result()
                        az_counts[az] += 1
                        inst_counts[inst] += 1
                        total += 1
                    except Exception:
                        pass
        print(f"Stress test complete: {total} heavy batches ({total * 2500:,} LightGBM tree inferences)")
        print("Availability Zone distribution:", dict(az_counts))
        print("EC2 Instance distribution:", dict(inst_counts))
        return

    az_counts, inst_counts, latencies, failures = Counter(), Counter(), [], 0
    started = time.perf_counter()
    with ThreadPoolExecutor(max_workers=args.concurrency) as pool:
        futures = [pool.submit(send_one, args.alb_url) for _ in range(args.requests)]
        for fut in as_completed(futures):
            try:
                az, inst, ms = fut.result()
                az_counts[az] += 1
                inst_counts[inst] += 1
                latencies.append(ms)
            except Exception:
                failures += 1
    elapsed = time.perf_counter() - started
    latencies.sort()
    p50 = latencies[len(latencies) // 2] if latencies else 0.0
    p95 = latencies[int(len(latencies) * 0.95)] if latencies else 0.0
    print(f"Completed {len(latencies)}/{args.requests} requests in {elapsed:.2f}s ({len(latencies)/max(elapsed,1e-6):.1f} req/s), failures={failures}")
    print(f"Latency: p50={p50:.1f} ms, p95={p95:.1f} ms")
    print("Availability Zone distribution:", dict(az_counts))
    print("EC2 Instance distribution:", dict(inst_counts))


if __name__ == "__main__":
    main()
