# CS489 Phase 2 · Disk Failure Prediction in Cloud Data Centres Under Extreme Class Imbalance

**Project Topic #7 · Team #53**
- **Ali Ahmed Nouraldahr Ibrahim Elsayed Alshawil** — ID: `248971` (Section C1)
- **Mahmoud Mohamed Mahmoud Fawzy Ali** — ID: `241805` (Section A1)
- **Supervised by:** Dr. Rabab Nabawy & Eng. Ahmed Yasser

---

## 1. Overview & Key Results

This project implements an end-to-end **AWS Cloud Disk Failure Prediction Platform** on **7.46 GB** of raw 2022–2023 Backblaze SMART telemetry (`ST4000DM000` cohort, 11.2M+ chronological drive-days across 18,694 drives). Under natural fleet prevalence (**0.0612%** positive rate for the 7-day horizon), naive unweighted models either miss imminent failures or exceed strict maintenance false-alarm budgets.

We isolate **past-only temporal SMART lag deltas** (`1-day` and `7-day` exact differences across SMART 5, 9, 187, 188, 194, 197, 198) and **balanced class weighting** in a controlled four-arm LightGBM ablation calibrated to a frozen **0.1% validation False-Positive-Rate (FPR)** budget:

| Horizon & Model Arm | Average Precision (AP) | Test Recall @ 0.1% Val FPR | Realized Test FPR | Warned Failing Drives | EC2 Train+Score | Compute USD |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **7d Snapshot (Baseline)** | 0.83% | 10.38% | 0.185% *(exceeded)* | 80 / 488 (16.4%) | 32.5 s | $0.00038 |
| **7d Snapshot + Weighted** | 7.67% | 17.82% | 0.073% | 132 / 488 (27.0%) | 40.3 s | $0.00047 |
| **7d Temporal Unweighted** | 1.19% | 15.22% | 0.530% *(exceeded)* | 140 / 488 (28.7%) | 39.3 s | $0.00046 |
| **7d Proposed (Temporal + W)** | **10.50% (12.7×)** | **25.66% (2.47×)** | **0.065% (passed)** | **181 / 488 (37.1%, 7d lead)** | **53.3 s** | **$0.00062** |
| **30d Snapshot (Baseline)** | 7.76% | 14.54% | 0.158% *(exceeded)* | 163 / 489 (33.3%) | 26.2 s | $0.00030 |
| **30d Snapshot + Weighted** | 13.04% | 12.28% | 0.072% | 148 / 489 (30.3%) | 36.5 s | $0.00042 |
| **30d Temporal Unweighted** | 7.11% | 12.86% | 0.139% *(exceeded)* | 163 / 489 (33.3%) | 35.0 s | $0.00041 |
| **30d Proposed (Temporal + W)** | **17.14% (2.21×)** | **15.15% (1.04×)** | **0.074% (passed)** | **199 / 489 (40.7%)** | **46.0 s** | **$0.00053** |

---

## 2. AWS Cloud Architecture

![AWS Architecture Diagram](aws_architecture.png)

- **Source draw.io Diagram:** `aws_architecture.drawio` (editable at [app.diagrams.net](https://app.diagrams.net/))
- **Infrastructure as Code (Bonus C3):** `cloudformation.yaml` deploys:
  - **Custom Multi-AZ VPC (`10.0.0.0/16`)** across `us-east-1a` and `us-east-1b` with **2 Public Subnets** (`10.0.0.0/24`, `10.0.2.0/24`), **2 Private Subnets** (`10.0.1.0/24`, `10.0.3.0/24`), **Internet Gateway**, **NAT Gateway**, and **S3 Gateway VPC Endpoint**.
  - **Least-Privilege Security & IAM:** IMDSv2 (`HttpTokens=required`), IAM Instance Profiles (`LabInstanceProfile`) & Lambda Execution Role (`LabRole`) with **zero hardcoded AWS keys**, chained Security Groups (`ALB :80` -> `EC2 :8080`), and **no SSH (`22`) open anywhere** (managed via **AWS Systems Manager Session Manager**).
  - **Private Amazon S3 Bucket:** All 4 Block Public Access controls enabled, **SSE-S3 (`AES-256`)** default encryption, **Bucket Versioning enabled**, **30-day `STANDARD_IA` Lifecycle rule** on `raw/`, and direct Python `boto3` I/O across `raw/`, `processed/`, and `results/`.
  - **Compute & High Availability:** Audited **EC2 `t3.medium`** (`30 GiB` encrypted `gp3` EBS) for batch training + **Application Load Balancer** & **Multi-AZ Auto Scaling Group** (`Min: 2, Desired: 2, Max: 4`, CPU Target Tracking `50%`) serving `inference_app.py`.
  - **Serverless Batch Evaluator (Bonus C2):** Python 3.12 **AWS Lambda** (`lambda_handler.py`) scoring incoming S3 SMART JSON batches against the trained 7-day LightGBM booster and writing alert reports to `results/lambda-alerts/`.
  - **Observability:** **Amazon CloudWatch Dashboard**, **CloudWatch Logs** (`/cs489/phase2/disk-failure-prediction`), and **2 CloudWatch Alarms** (`HighCpuAlarm` & `UnhealthyHostAlarm`).

---

## 3. Repository Structure

| File | Purpose |
| :--- | :--- |
| `prototype.py` | Chronological preprocessing, leakage/gap auditing, 4-arm LightGBM training/evaluation, and direct `boto3` S3 `s3://` input/output |
| `plot_results.py` | Generates multi-panel precision/recall/FPR comparison plots from `metrics.json` |
| `ec2.sh` | Automated staging & EC2 batch benchmark runner (IMDSv2 verification + direct `boto3` S3 sync) |
| `inference_app.py` | Scalable Multi-AZ Web Dashboard & REST API (`/`, `/api/predict`, `/health`) with direct `boto3` S3 & CloudWatch Logs/Metrics |
| `lambda_handler.py` | Serverless Python 3.12 AWS Lambda batch SMART alert evaluator |
| `load_test.py` | Concurrent Multi-AZ load tester verifying ALB instance distribution & ASG scaling |
| `cloudformation.yaml` | Full-stack AWS CloudFormation template (VPC, Subnets, NAT, S3 VPCE, S3, ALB, ASG, Lambda, CloudWatch) |
| `deploy_aws_demo.sh` | One-command AWS CloudShell deployment & live verification script (AWS Academy compatible) |
| `aws_architecture.drawio` / `.png` | Official AWS Architecture Diagram |
| `CS489_Phase2_IEEE_Report.docx` / `.pdf` | Final IEEE technical report with embedded figures and live Dec 18 + Dec 10 cloud evidence appendix |
| `CS489_Phase2_Presentation.pptx` | 13-slide widescreen presentation deck with live AWS Console screenshots and speaker notes |
| `CS489_Rubric_Sheet_Team53_Filled.docx` / `.pdf` | Printable rubric pre-filled with Team #53 / Project #7 member details |
| `runs/aws-2026-12-10/cs489-evidence/` | Audited EC2 trained LightGBM `.txt` models, `metrics.json`, logs, and AWS resource configs |
| `runs/aws-live-2026-12-18/` | Live deployed AWS Console screenshots (CloudFormation, VPC Map, Multi-AZ ASG, S3, Lambda, CloudWatch) |

---

## 4. Reproducing All Results

### A. One-Command Live AWS Stack Deployment (AWS CloudShell / AWS Academy)

Open **AWS CloudShell** in `us-east-1` and run:

```bash
git clone https://github.com/Mahmoud-m-fawzy/cs489-disk-failure-prediction.git
cd cs489-disk-failure-prediction
bash deploy_aws_demo.sh
```

This single script:
1. Auto-detects `LabInstanceProfile` and `LabRole` in AWS Academy (or standard IAM profiles).
2. Deploys `cloudformation.yaml` (`cs489-phase2-stack`).
3. Populates `s3://<bucket>/raw/`, `processed/`, `results/`, and `code/`.
4. Invokes the **AWS Lambda** SMART batch evaluator and prints the S3 alert report.
5. Verifies Multi-AZ **Application Load Balancer** routing across `us-east-1a` and `us-east-1b` and prints the live Web UI URL.

To exercise Auto Scaling load distribution manually:

```bash
python3 load_test.py http://<ALB-DNS-NAME> --requests 200 --concurrency 20
```

### B. Re-running the Full 7.46 GB Raw Backblaze Batch Benchmark on Amazon EC2

On an Amazon Linux 2023 EC2 `t3.medium` instance (`30 GiB gp3` EBS, IAM role attached):

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt

# 1. Stage the 8 official 2022–2023 quarterly Backblaze archives into s3://$BUCKET/raw/backblaze/
bash ec2.sh stage "$BUCKET" us-east-1

# 2. Run audited 7-day & 30-day experiments reading & writing S3 directly via boto3
.venv/bin/python -u prototype.py \
  "s3://$BUCKET/raw/backblaze/data_Q1_2022.zip" \
  "s3://$BUCKET/raw/backblaze/data_Q2_2022.zip" \
  "s3://$BUCKET/raw/backblaze/data_Q3_2022.zip" \
  "s3://$BUCKET/raw/backblaze/data_Q4_2022.zip" \
  "s3://$BUCKET/raw/backblaze/data_Q1_2023.zip" \
  "s3://$BUCKET/raw/backblaze/data_Q2_2023.zip" \
  "s3://$BUCKET/raw/backblaze/data_Q3_2023.zip" \
  "s3://$BUCKET/raw/backblaze/data_Q4_2023.zip" \
  --both-horizons --source-gap 2022-12-10 --threads 2 \
  --s3-bucket "$BUCKET" --aws-region us-east-1 --output runs/audited

.venv/bin/python plot_results.py runs/audited/raw-7d/metrics.json
.venv/bin/python plot_results.py runs/audited/raw-30d/metrics.json
```

### C. Local Pipeline & Inference UI Verification

```bash
python -m venv .venv
.venv/Scripts/python.exe -m pip install -r requirements.txt

# Launch the interactive Disk Failure Prediction Web UI locally on http://localhost:8080
.venv/Scripts/python.exe inference_app.py --port 8080
```
