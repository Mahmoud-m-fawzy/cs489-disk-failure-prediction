import argparse
from datetime import datetime, timezone
from hashlib import file_digest
from importlib.metadata import version
import json
from pathlib import Path
import platform
import re
import tempfile
from time import perf_counter
from urllib.parse import urlparse
from zipfile import ZipFile

from lightgbm import LGBMClassifier
import numpy as np
import pandas as pd
import psutil
from sklearn.metrics import average_precision_score, roc_auc_score, roc_curve
from sklearn.model_selection import train_test_split

KEYS = ["model", "serial_number"]
SMART = [f"smart_{n}_raw" for n in (5, 9, 187, 188, 194, 197, 198)]
PERIODS = {
    "train": ("2022-01-01", "2022-08-31"),
    "validation": ("2022-10-01", "2022-12-31"),
    "test": ("2023-02-01", "2023-12-31"),
}
BUDGETS = (0.0001, 0.001, 0.01)


def load(paths, derivative, models, source_gaps=()):
    columns = set(KEYS + ["date", "failure"] + SMART)
    frames = []
    source_dates = set()
    for path in paths:
        with ZipFile(path) as archive:
            for member in archive.namelist():
                if not member.lower().endswith(".csv") or "__MACOSX" in member:
                    continue
                if not derivative and Path(member).stem in source_gaps:
                    print(f"Skipping declared source gap file: {member}", flush=True)
                    continue
                daily_file = re.fullmatch(r"\d{4}-\d{2}-\d{2}", Path(member).stem)
                with archive.open(member) as source:
                    for chunk in pd.read_csv(source, usecols=columns.__contains__, chunksize=200_000,
                                             dtype={**{name: "string" for name in KEYS}, **dict.fromkeys(SMART, "float64"), "failure": "int8"}):
                        if not derivative and not chunk.empty:
                            first_date = chunk.date.iat[0]
                            if daily_file and first_date == chunk.date.iat[-1]:
                                source_dates.add(first_date)
                            else:
                                source_dates.update(chunk.date.unique())
                        selected = chunk if derivative else chunk[chunk.model.isin(models)]
                        if not selected.empty:
                            frames.append(selected.astype({col: "float32" for col in SMART if col in selected}))
        print(f"Read {path}", flush=True)
    if not frames:
        raise ValueError("No observations matched the requested archive and models")
    frame = pd.concat(frames, ignore_index=True)
    del frames
    frame[KEYS] = frame[KEYS].astype("category")
    frame["date"] = pd.to_datetime(frame.date.str.replace("/", "-", regex=False), format="%Y-%m-%d")
    if frame[KEYS + ["date", "failure"]].isna().any().any() or not frame.failure.isin((0, 1)).all():
        raise ValueError("Missing drive keys or invalid failure flags")
    drive_day = KEYS + ["date"]
    if derivative:
        # Both paired exports have the same row order, including 39 repeated drive-days.
        frame = frame.drop_duplicates(drive_day, keep="first")
    else:
        frame = frame.drop_duplicates()
        if frame.duplicated(drive_day).any():
            raise ValueError("Conflicting observations for the same drive-day")
    ordered = frame.sort_values(KEYS + ["date"]).reset_index(drop=True).reindex(
        columns=KEYS + ["date", "failure"] + SMART)
    if not derivative:
        observed = pd.to_datetime(sorted(source_dates), format="%Y-%m-%d")
        missing = pd.date_range("2022-01-01", "2023-12-31").difference(observed)
        missing_dates = missing.strftime("%Y-%m-%d").tolist()
        if set(missing_dates) != set(source_gaps):
            raise ValueError(f"Source snapshot gaps {missing_dates} differ from declared gaps {source_gaps}")
        ordered.attrs["missing_source_dates"] = missing_dates
        ordered.attrs["source_snapshot_days"] = len(observed)
        ordered.attrs["cohort_snapshot_days"] = int(ordered.date.nunique())
    return ordered


def split(frame, args):
    if args.derivative:
        drives = frame.groupby(KEYS, observed=True, sort=False).failure.agg(["min", "max"]).reset_index()
        if not drives["min"].equals(drives["max"]):
            raise ValueError("Derivative targets must be constant within each drive")
        train, remaining = train_test_split(
            drives, test_size=0.4, stratify=drives["max"], random_state=args.seed)
        validation, test = train_test_split(
            remaining, test_size=0.5, stratify=remaining["max"], random_state=args.seed)
        for name, drives in zip(PERIODS, (train, validation, test)):
            part = frame.merge(drives[KEYS], on=KEYS, sort=False)
            yield name, part.assign(target=part.failure.to_numpy())
        return

    missing_dates = frame.attrs.get("missing_source_dates", [])
    failures = frame.loc[frame.failure.eq(1)].groupby(KEYS, observed=True).date.min().rename("failure_date")
    frame = frame.join(failures, on=KEYS)
    frame = frame[frame.failure_date.isna() | frame.date.le(frame.failure_date)]
    for name, (start, end) in PERIODS.items():
        part = frame[frame.date.between(start, end)].copy()
        if args.holdout_model:
            held_out = part.model.eq(args.holdout_model)
            part = part[held_out if name == "test" else ~held_out].copy()
        part["last_seen"] = part.groupby(KEYS, observed=True, sort=False).date.transform("max")
        future = part.date + pd.Timedelta(days=args.horizon)
        days_to_failure = (part.failure_date - part.date).dt.days
        positive = days_to_failure.between(1, args.horizon) & part.failure_date.le(end)
        observable = future.le(part.last_seen)
        part["target"] = positive.astype("int8")
        complete_calendar = future.le(end)
        for gap in missing_dates:
            complete_calendar &= ~(part.date.lt(gap) & future.ge(gap))
        part["eligible"] = (positive | observable) & part.failure.eq(0) & complete_calendar
        yield name, part


def features(part):
    result = part.copy()
    grouped = result.groupby(KEYS, observed=True, sort=False)
    for lag in (1, 7):
        dates = grouped.date.shift(lag)
        delta = result[SMART] - grouped[SMART].shift(lag)
        delta.loc[(result.date - dates).dt.days.ne(lag)] = np.nan
        result = result.join(delta.add_suffix(f"_delta_{lag}d"))
    if "eligible" in result:
        result = result.loc[result.eligible].drop(columns=["eligible", "last_seen", "failure"])
        result["days_to_failure"] = (result.failure_date - result.date).dt.days.where(result.target.eq(1))
        result = result.drop(columns="failure_date")
    else:
        result = result.drop(columns="failure")
    return result


def measure(test, validation, scores, validation_scores):
    y = test.target.to_numpy()
    fprs, _, thresholds = roc_curve(validation.target, validation_scores, drop_intermediate=False)
    outcome = {"average_precision": average_precision_score(y, scores),
               "roc_auc": roc_auc_score(y, scores), "operating_points": {}}
    for budget in BUDGETS:
        index = np.flatnonzero(fprs <= budget)[-1]
        threshold = thresholds[index]
        alerts = scores >= threshold
        tp = int(np.count_nonzero(alerts & (y == 1)))
        fp = int(np.count_nonzero(alerts & (y == 0)))
        positive = int(y.sum())
        point = {
            "threshold": float(threshold) if np.isfinite(threshold) else None,
            "validation_fpr": float(fprs[index]),
            "test_fpr": fp / (len(y) - positive),
            "false_alerts_per_10000_healthy_drive_days": 10_000 * fp / (len(y) - positive),
            "test_recall": tp / positive,
            "test_precision": tp / (tp + fp) if tp + fp else None,
            "test_f1": 2 * tp / (positive + tp + fp),
            "true_positives": tp, "false_positives": fp,
            "mean_alerts_per_observed_day": (tp + fp) / test.date.nunique(),
        }
        if "days_to_failure" in test:
            at_risk = test.loc[y == 1, KEYS].drop_duplicates()
            warned = test.loc[alerts & (y == 1)].groupby(KEYS, observed=True).days_to_failure.max()
            point.update(eligible_failed_drives=len(at_risk), warned_drives=len(warned),
                         eligible_failure_detection_fraction=len(warned) / len(at_risk),
                         median_first_warning_days=float(warned.median()) if len(warned) else None)
        outcome["operating_points"][str(budget)] = point
    return outcome


def parse_s3_uri(uri):
    parsed = urlparse(str(uri))
    if parsed.scheme != "s3" or not parsed.netloc or not parsed.path.lstrip("/"):
        raise ValueError(f"Invalid S3 URI: {uri}")
    return parsed.netloc, parsed.path.lstrip("/")


def resolve_archives(raw_archives, region=None, temp_dir=None):
    """Resolve local Paths or s3://bucket/key URIs directly via boto3 (IAM Role credentials)."""
    resolved = []
    s3_client = None
    for item in raw_archives:
        text = str(item)
        if text.startswith("s3://"):
            import boto3
            if s3_client is None:
                s3_client = boto3.client("s3", region_name=region) if region else boto3.client("s3")
            bucket, key = parse_s3_uri(text)
            local_target = Path(temp_dir) / Path(key).name
            print(f"Streaming {text} directly from S3 via boto3...", flush=True)
            s3_client.download_file(bucket, key, str(local_target))
            resolved.append((local_target, text))
        else:
            p = Path(text)
            resolved.append((p, str(p)))
    return resolved


def upload_s3_outputs(output_dir, s3_bucket, run_tag, region=None):
    """Upload processed dataset splits to processed/<run_tag>/ and models/metrics to results/<run_tag>/."""
    import boto3
    s3 = boto3.client("s3", region_name=region) if region else boto3.client("s3")
    uploaded = []
    for file_path in sorted(output_dir.iterdir()):
        if not file_path.is_file():
            continue
        if file_path.name.endswith(".csv.gz"):
            prefix = f"processed/{run_tag}/{file_path.name}"
        else:
            prefix = f"results/{run_tag}/{file_path.name}"
        s3.upload_file(
            str(file_path),
            s3_bucket,
            prefix,
            ExtraArgs={"ServerSideEncryption": "AES256"},
        )
        uploaded.append(f"s3://{s3_bucket}/{prefix}")
        print(f"Uploaded s3://{s3_bucket}/{prefix}", flush=True)
    return uploaded


def main():
    parser = argparse.ArgumentParser(description="CS489 HDD warning benchmark (local & direct S3 boto3)")
    parser.add_argument("archives", nargs="+", help="Local ZIP paths or s3://bucket/raw/... URIs")
    parser.add_argument("--derivative", action="store_true")
    parser.add_argument("--model", default="ST4000DM000")
    parser.add_argument("--holdout-model")
    parser.add_argument("--horizon", choices=(7, 30), type=int, default=7)
    parser.add_argument("--both-horizons", action="store_true", help="Share raw ingestion across 7- and 30-day experiments")
    parser.add_argument("--source-gap", action="append", default=[], metavar="YYYY-MM-DD",
                        help="Exclude an audited misdated or absent source snapshot and crossing label windows")
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--threads", type=int, default=2)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--s3-bucket", help="Optional S3 bucket to write processed/ and results/ objects directly via boto3")
    parser.add_argument("--aws-region", default=None, help="AWS region for boto3 S3 operations")
    args = parser.parse_args()
    if args.holdout_model and (args.derivative or args.holdout_model == args.model):
        parser.error("--holdout-model requires raw data and a model different from --model")
    if args.derivative and (args.both_horizons or args.source_gap):
        parser.error("--both-horizons and --source-gap require raw failure-day data")
    if args.threads < 1:
        parser.error("--threads must be positive")
    started = datetime.now(timezone.utc)
    models = [args.model, args.holdout_model] if args.holdout_model else [args.model]
    with tempfile.TemporaryDirectory(prefix="cs489_s3_") as tmp_dir:
        resolved_pairs = resolve_archives(args.archives, region=args.aws_region, temp_dir=tmp_dir)
        archive_paths = [pair[0] for pair in resolved_pairs]
        provenance = []
        for path, source_uri in resolved_pairs:
            with path.open("rb") as stream:
                entry = {"name": path.name, "bytes": path.stat().st_size,
                         "sha256": file_digest(stream, "sha256").hexdigest()}
                if source_uri.startswith("s3://"):
                    entry["s3_uri"] = source_uri
                provenance.append(entry)
        prepare = perf_counter()
        data = load(archive_paths, args.derivative, models, args.source_gap)
        ingestion_seconds = perf_counter() - prepare
        if not args.derivative:
            print(f"Source snapshot days: {data.attrs['source_snapshot_days']}; "
                  f"cohort snapshot days: {data.attrs['cohort_snapshot_days']}", flush=True)
        output_root = args.output
        for horizon in (7, 30) if args.both_horizons else (args.horizon,):
            args.horizon = horizon
            run_tag = f"raw-{horizon}d" if not args.derivative else output_root.name
            args.output = output_root / f"raw-{horizon}d" if args.both_horizons else output_root
            run_experiment(args, data, provenance, started, ingestion_seconds, run_tag=run_tag)


def run_experiment(args, data, provenance, started, ingestion_seconds, run_tag="experiment"):
    job = perf_counter()
    prepare = job
    print(f"Running {args.horizon}-day Horizon" if not args.derivative else "Running derivative", flush=True)
    prepared = {}
    for name, part in split(data, args):
        prepared[name] = features(part)
        print(f"Prepared {name}", flush=True)
    del part
    prep_seconds = perf_counter() - prepare
    for name, part in prepared.items():
        if part.target.nunique() != 2:
            raise ValueError(f"{name} must contain both classes after preprocessing")
        print(f"{name}: {len(part):,} observations, {part.target.sum():,} positives", flush=True)
    args.output.mkdir(parents=True, exist_ok=True)
    for name, part in prepared.items():
        part.to_csv(args.output / f"{name}.csv.gz", index=False, compression={"method": "gzip", "compresslevel": 1})
    train, validation, test = (prepared[name] for name in PERIODS)
    groups = {name: set(zip(part.model, part.serial_number)) for name, part in prepared.items()}
    results = {}
    model_params = dict(n_estimators=100, num_leaves=31, learning_rate=0.05,
                        random_state=args.seed, n_jobs=args.threads, verbosity=-1,
                        deterministic=True, force_col_wise=True)
    for name, temporal, weighted in (
        ("snapshot_unweighted", False, False), ("snapshot_weighted", False, True),
        ("temporal_unweighted", True, False), ("temporal_weighted", True, True),
    ):
        columns = [col for col in train if col.startswith("smart_")] if temporal else SMART
        begin = perf_counter()
        model = LGBMClassifier(**model_params, class_weight="balanced" if weighted else None)
        model.fit(train[columns], train.target)
        train_seconds = perf_counter() - begin
        begin = perf_counter()
        validation_scores = model.predict_proba(validation[columns])[:, 1]
        scores = model.predict_proba(test[columns])[:, 1]
        score_seconds = perf_counter() - begin
        results[name] = measure(test, validation, scores, validation_scores)
        results[name].update(training_seconds=train_seconds, scoring_seconds=score_seconds,
                             feature_columns=columns)
        model.booster_.save_model(str(args.output / f"{name}.txt"))
        print(f"{name}: AP={results[name]['average_precision']:.6f}", flush=True)
    metadata = {
        "started_utc": started.isoformat(), "mode": "derivative" if args.derivative else "raw",
        "horizon_days": None if args.derivative else args.horizon,
        "models": sorted(set().union(*(set(p.model) for p in prepared.values()))),
        "held_out_model": args.holdout_model,
        "split_periods": None if args.derivative else PERIODS, "seed": args.seed,
        "settings": model_params, "input_archives": provenance, "system": platform.platform(),
        "python": platform.python_version(), "logical_cpu_count": psutil.cpu_count(),
        "ram_bytes": psutil.virtual_memory().total,
        "versions": {p: version(p) for p in ("lightgbm", "numpy", "pandas", "psutil", "scikit-learn")},
        "partitions": {name: {"rows": len(p), "positive_rows": int(p.target.sum()),
                              "drives": len(groups[name]),
                              "positive_drives": len(p.loc[p.target.eq(1), KEYS].drop_duplicates())}
                       for name, p in prepared.items()},
        "train_validation_drive_overlap": len(groups["train"] & groups["validation"]),
        "train_test_drive_overlap": len(groups["train"] & groups["test"]),
        "source_snapshot_days": data.attrs.get("source_snapshot_days"),
        "missing_source_dates": data.attrs.get("missing_source_dates"),
        "cohort_snapshot_days": data.attrs.get("cohort_snapshot_days"),
        "raw_ingestion_seconds": ingestion_seconds, "ingestion_shared": args.both_horizons,
        "preprocessing_seconds": prep_seconds, "job_seconds": perf_counter() - job,
        "results": results,
    }
    (args.output / "metrics.json").write_text(json.dumps(metadata, indent=2, allow_nan=False) + "\n",
                                              encoding="utf-8")
    if getattr(args, "s3_bucket", None):
        upload_s3_outputs(args.output, args.s3_bucket, run_tag=run_tag, region=args.aws_region)


if __name__ == "__main__":
    main()






