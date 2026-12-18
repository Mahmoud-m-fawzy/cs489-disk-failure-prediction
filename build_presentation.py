#!/usr/bin/env python3
"""
Builds CS489_Phase2_Presentation.pptx (16:9 widescreen, 11 slides + speaker notes)
with embedded AWS architecture diagram, EC2 benchmark plots, and AWS evidence.
"""

from pathlib import Path
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE

NAVY = RGBColor(15, 23, 42)
AWS_DARK = RGBColor(35, 47, 62)
AWS_ORANGE = RGBColor(237, 113, 0)
CYAN = RGBColor(2, 132, 199)
GREEN = RGBColor(22, 163, 74)
SLATE = RGBColor(71, 85, 105)
LIGHT_BG = RGBColor(248, 250, 252)
CARD_BG = RGBColor(255, 255, 255)
BORDER = RGBColor(203, 213, 225)
WHITE = RGBColor(255, 255, 255)


def set_bg(slide, color):
    bg = slide.background
    fill = bg.fill
    fill.solid()
    fill.fore_color.rgb = color


def add_header(slide, prs, title_text, tag_text, slide_num, total_slides=13):
    set_bg(slide, LIGHT_BG)
    bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), prs.slide_width, Inches(0.88))
    bar.fill.solid()
    bar.fill.fore_color.rgb = AWS_DARK
    bar.line.fill.background()

    accent = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0.88), prs.slide_width, Inches(0.05))
    accent.fill.solid()
    accent.fill.fore_color.rgb = AWS_ORANGE
    accent.line.fill.background()

    tb = slide.shapes.add_textbox(Inches(0.5), Inches(0.14), Inches(9.6), Inches(0.6))
    tf = tb.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    r = p.add_run()
    r.text = title_text
    r.font.size = Pt(22)
    r.font.bold = True
    r.font.color.rgb = WHITE

    tag = slide.shapes.add_textbox(Inches(10.2), Inches(0.22), Inches(2.7), Inches(0.45))
    tp = tag.text_frame.paragraphs[0]
    tp.alignment = PP_ALIGN.RIGHT
    tr = tp.add_run()
    tr.text = tag_text
    tr.font.size = Pt(11)
    tr.font.bold = True
    tr.font.color.rgb = AWS_ORANGE

    foot = slide.shapes.add_textbox(Inches(0.5), Inches(7.12), Inches(12.3), Inches(0.3))
    fp = foot.text_frame.paragraphs[0]
    fp.alignment = PP_ALIGN.RIGHT
    fr = fp.add_run()
    fr.text = f"CS489 Cloud Computing · Project #7 (Team #53) · Slide {slide_num}/{total_slides}"
    fr.font.size = Pt(9.5)
    fr.font.color.rgb = SLATE


def add_card(slide, x, y, w, h, heading, bullets, accent_color=CYAN, font_size=12.5):
    box = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    box.fill.solid()
    box.fill.fore_color.rgb = CARD_BG
    box.line.color.rgb = BORDER
    box.line.width = Pt(1.2)

    strip = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(0.08))
    strip.fill.solid()
    strip.fill.fore_color.rgb = accent_color
    strip.line.fill.background()

    tb = slide.shapes.add_textbox(Inches(x + 0.18), Inches(y + 0.14), Inches(w - 0.36), Inches(h - 0.24))
    tf = tb.text_frame
    tf.word_wrap = True

    hp = tf.paragraphs[0]
    hp.space_after = Pt(6)
    hr = hp.add_run()
    hr.text = heading
    hr.font.size = Pt(15)
    hr.font.bold = True
    hr.font.color.rgb = AWS_DARK

    for b in bullets:
        bp = tf.add_paragraph()
        bp.space_after = Pt(5)
        bp.line_spacing = 1.15
        if isinstance(b, tuple):
            lead, rest = b
            r1 = bp.add_run()
            r1.text = f"• {lead}: "
            r1.font.bold = True
            r1.font.size = Pt(font_size)
            r1.font.color.rgb = NAVY
            r2 = bp.add_run()
            r2.text = rest
            r2.font.size = Pt(font_size)
            r2.font.color.rgb = SLATE
        else:
            r1 = bp.add_run()
            r1.text = f"• {b}"
            r1.font.size = Pt(font_size)
            r1.font.color.rgb = SLATE


def add_notes(slide, text):
    notes = slide.notes_slide.notes_text_frame
    notes.text = text


def main():
    root = Path(__file__).resolve().parent
    evidence = root / "runs/aws-2026-12-10/cs489-evidence"
    report_work = root / "runs/report-build"

    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    blank = prs.slide_layouts[6]

    # -------------------------------------------------------------------------
    # SLIDE 1: Title Slide
    # -------------------------------------------------------------------------
    s1 = prs.slides.add_slide(blank)
    set_bg(s1, NAVY)
    top_band = s1.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), prs.slide_width, Inches(0.14))
    top_band.fill.solid()
    top_band.fill.fore_color.rgb = AWS_ORANGE
    top_band.line.fill.background()

    tbox = s1.shapes.add_textbox(Inches(0.85), Inches(1.15), Inches(11.6), Inches(5.3))
    tf = tbox.text_frame
    tf.word_wrap = True

    p0 = tf.paragraphs[0]
    r0 = p0.add_run()
    r0.text = "CS489 CLOUD COMPUTING · PHASE 2 PROJECT DISCUSSION"
    r0.font.size = Pt(14)
    r0.font.bold = True
    r0.font.color.rgb = AWS_ORANGE
    p0.space_after = Pt(14)

    p1 = tf.add_paragraph()
    r1 = p1.add_run()
    r1.text = "Disk Failure Prediction in Cloud Data Centres\nUnder Extreme Class Imbalance"
    r1.font.size = Pt(34)
    r1.font.bold = True
    r1.font.color.rgb = WHITE
    p1.space_after = Pt(18)

    p2 = tf.add_paragraph()
    r2 = p2.add_run()
    r2.text = "End-to-End AWS Batch Training (EC2 + S3), Multi-AZ Auto Scaling Inference (VPC + ALB + ASG), Serverless Alerts (Lambda), and CloudWatch Observability"
    r2.font.size = Pt(16)
    r2.font.color.rgb = RGBColor(186, 230, 253)
    p2.space_after = Pt(28)

    for line in [
        "Project Idea #7  |  Team #53",
        "• Ali Ahmed Nouraldahr Ibrahim Elsayed Alshawil  —  ID: 248971 (Section C1)",
        "• Mahmoud Mohamed Mahmoud Fawzy Ali  —  ID: 241805 (Section A1)",
        "Supervised by: Dr. Rabab Nabawy & Eng. Ahmed Yasser",
    ]:
        pm = tf.add_paragraph()
        rm = pm.add_run()
        rm.text = line
        rm.font.size = Pt(15) if "ID:" in line else Pt(14)
        rm.font.bold = "Project Idea" in line
        rm.font.color.rgb = WHITE if "ID:" in line or "Project" in line else RGBColor(148, 163, 184)
        pm.space_after = Pt(6)

    add_notes(s1, "Welcome Eng. Ahmed. We are Team 53 (Project 7), presenting our AWS-deployed hard drive failure prediction platform on 7.46 GB of raw Backblaze SMART telemetry.")

    # -------------------------------------------------------------------------
    # SLIDE 2: Problem, Literature Gap & Proposed Idea (A1)
    # -------------------------------------------------------------------------
    s2 = prs.slides.add_slide(blank)
    add_header(s2, prs, "Problem Statement, Literature Gap & Objectives", "Criterion A1", 2)
    add_card(
        s2, 0.5, 1.15, 5.95, 5.75,
        "Operational Challenge in Cloud Storage",
        [
            ("Extreme Class Imbalance", "In raw 2023 fleet snapshots, only 0.061% of drive-days precede a 7-day failure (3,344 positives out of 5,460,408 drive-days)."),
            ("False-Alarm Cost", "Even a 1% false-positive rate triggers >54,000 unnecessary disk replacements across the test cohort."),
            ("Literature Gap (5 Papers, 2025–2026)", "Prior works rely on curated balanced subsets or random splits (DFPoLD [1]), complex multi-state deep nets without FPR calibration (SDGR-Net [2]), or SSD balanced metrics [4]."),
            ("Right-Censoring & Leakage", "Motivated by Siemroth & Park [3] and Carrasco-Aguilar et al. [5], disappearing drives and partition boundaries require strict censoring."),
        ],
        accent_color=AWS_ORANGE,
    )
    add_card(
        s2, 6.75, 1.15, 6.08, 5.75,
        "Our Proposed Cloud Solution",
        [
            ("Past-Only Temporal SMART Deltas", "Augment 7 critical raw SMART attributes (5, 9, 187, 188, 194, 197, 198) with exact 1-day and 7-day degradation deltas."),
            ("Balanced Class Weighting", "Counteract 1:1,632 imbalance inside LightGBM histogram splitting without discarding majority fleet histories."),
            ("Frozen 0.1% Validation FPR Budget", "Calibrate alert thresholds strictly on Oct–Dec 2022 validation data and apply unchanged to Feb–Dec 2023 held-out test data."),
            ("Two-Tier AWS Architecture", "Offline EC2 batch training over 7.46 GB raw archives + Multi-AZ ALB/ASG real-time inference & serverless Lambda batch alerts."),
        ],
        accent_color=CYAN,
    )
    add_notes(s2, "Highlight why standard accuracy fails at 0.061% positive prevalence, how our 5 Phase-1 papers motivated temporal deltas + right censoring, and why freezing the threshold at 0.1% validation FPR is operationally realistic.")

    # -------------------------------------------------------------------------
    # SLIDE 3: Official AWS Architecture Diagram (B1)
    # -------------------------------------------------------------------------
    s3 = prs.slides.add_slide(blank)
    add_header(s3, prs, "Deployed AWS Cloud Architecture (Region: us-east-1)", "Criterion B1", 3)
    s3.shapes.add_picture(str(root / "aws_architecture.png"), Inches(0.45), Inches(1.02), width=Inches(12.43))
    add_notes(s3, "Walk through the diagram left-to-right: Operator -> Internet Gateway -> ALB in Public Subnets (10.0.0.0/24 & 10.0.2.0/24) -> Auto Scaling EC2 Predictor Nodes in Private Subnets (10.0.1.0/24 & 10.0.3.0/24) across us-east-1a and us-east-1b -> S3 Gateway VPC Endpoint -> Private Encrypted S3 Bucket (raw/, processed/, results/), plus Batch Trainer EC2 t3.medium (30 GiB gp3 EBS), AWS Lambda, CloudFormation, IAM/SSM, and CloudWatch.")

    # -------------------------------------------------------------------------
    # SLIDE 4: Dataset, Auditing & Direct boto3 S3 Storage (B3)
    # -------------------------------------------------------------------------
    s4 = prs.slides.add_slide(blank)
    add_header(s4, prs, "Backblaze SMART Dataset & Direct S3 Storage Layout", "Criterion B3", 4)
    add_card(
        s4, 0.5, 1.15, 6.0, 5.75,
        "Audited Chronological Fleet Dataset",
        [
            ("Provenance & Volume", "8 public quarterly Backblaze ZIP archives (Q1 2022–Q4 2023, 7.46 GB compressed), filtered to Seagate ST4000DM000 (18,694 drives)."),
            ("Data Quality Audit", "Detected misdated Q4 2022 file 2022-12-10.csv (carrying Dec 11 rows); excluded it and censored label windows crossing Dec 10 (729 clean days)."),
            ("Leakage-Free Chronological Splits", "Train: Jan–Aug 2022 (4.34M rows) · Val: Oct–Dec 2022 (1.41M rows) · Test: Feb–Dec 2023 (5.46M rows for 7d; 5.05M for 30d)."),
            ("Native Missingness", "Absent lag observations remain NaN for LightGBM learned default routing rather than synthetic imputation."),
        ],
        accent_color=CYAN,
    )
    add_card(
        s4, 6.75, 1.15, 6.08, 5.75,
        "Amazon S3 & EBS Storage Engineering (B3)",
        [
            ("Structured S3 Prefixes", "raw/backblaze/ (8 ZIPs) & raw/incoming/ · processed/ (train/val/test .csv.gz) · results/ (LightGBM models, metrics.json, live & Lambda alerts)."),
            ("Direct Python boto3 I/O", "prototype.py, inference_app.py, and lambda_handler.py stream inputs and write outputs directly to S3 via boto3 using IAM roles."),
            ("Security & Durability", "All 4 Block Public Access controls enabled, SSE-S3 AES-256 default encryption, and S3 Bucket Versioning enabled."),
            ("Cost-Optimized Storage Class", "S3 Lifecycle Rule transitions raw/ archives to STANDARD_IA after 30 days; EC2 uses 30 GiB encrypted gp3 EBS."),
        ],
        accent_color=GREEN,
    )
    add_notes(s4, "Emphasize Criterion B3: structured raw/processed/results prefixes, Block Public Access ON, SSE-S3 encryption, Versioning ON, 30-day lifecycle transition to Standard-IA, and direct boto3 S3 reads/writes.")

    # -------------------------------------------------------------------------
    # SLIDE 5: Methodology & 4-Arm Ablation (A2, A3)
    # -------------------------------------------------------------------------
    s5 = prs.slides.add_slide(blank)
    add_header(s5, prs, "Methodology: Four-Arm LightGBM Ablation & Alert Calibration", "Criteria A2 · A3", 5)
    add_card(
        s5, 0.5, 1.15, 6.0, 5.75,
        "Controlled 2 × 2 Model Ablation",
        [
            ("1. Snapshot (Baseline)", "7 same-day raw SMART attributes (5 Reallocated, 9 Power-On Hours, 187 Uncorrectable, 188 Command Timeout, 194 Temp, 197 Pending, 198 Offline Uncorrectable); unweighted."),
            ("2. Snapshot + Weighted", "Same 7 raw SMART attributes + balanced class weighting."),
            ("3. Temporal Unweighted", "7 raw SMART + 14 exact past lag deltas: Δx(t, k) = x(t) − x(t − k) for k ∈ {1, 7} days; unweighted."),
            ("4. Proposed (Temporal + Weighted)", "All 21 spatial-temporal SMART features + balanced class weights (100 trees, 31 leaves, lr=0.05, seed=42)."),
        ],
        accent_color=AWS_ORANGE,
    )
    add_card(
        s5, 6.75, 1.15, 6.08, 5.75,
        "Operational Alert Calibration & Metrics",
        [
            ("Ranking Metric (Average Precision)", "Summarizes precision-recall trade-off under 0.061% prevalence where ROC-AUC alone can look deceptively high."),
            ("Frozen Validation FPR Thresholding", "Select highest-recall threshold τ on Oct–Dec 2022 validation set satisfying FPR ≤ 0.1% (0.001), then freeze τ for 2023 test."),
            ("Drive-Level Lead-Time Evaluation", "Track fraction of failing drives warned prior to failure day and median warning lead-time days."),
            ("Bit-Exact Cloud Inference Engine", "Trained LightGBM .txt boosters run in EC2 ASG and AWS Lambda with 0.0 floating-point deviation."),
        ],
        accent_color=CYAN,
    )
    add_notes(s5, "Explain the 4 configurations clearly: isolating temporal lag deltas and balanced class weights proves that both ingredients are required together to maximize recall while respecting the 0.1% FPR budget.")

    # -------------------------------------------------------------------------
    # SLIDE 6: IAM Security, Custom VPC & CloudFormation IaC (B4, B5, C3)
    # -------------------------------------------------------------------------
    s6 = prs.slides.add_slide(blank)
    add_header(s6, prs, "IAM Security, Multi-AZ VPC Networking & CloudFormation IaC", "B4 · B5 · Bonus C3", 6)
    add_card(
        s6, 0.5, 1.15, 4.0, 5.75,
        "IAM & Zero-Key Security (B4)",
        [
            ("IAM Instance Profiles", "EC2 & Lambda authenticate via LabInstanceProfile / LabRole — zero AWS access keys in code or Git."),
            ("IMDSv2 Enforced", "HttpTokens=required (hop limit 2) prevents SSRF credential theft."),
            ("Zero SSH Exposure", "Port 22 closed across all security groups; interactive shell access uses AWS SSM Session Manager."),
        ],
        accent_color=RGBColor(221, 52, 76),
        font_size=11.8,
    )
    add_card(
        s6, 4.68, 1.15, 4.0, 5.75,
        "Custom Multi-AZ VPC (B5)",
        [
            ("Public Subnets (2 AZs)", "10.0.0.0/24 (1a) & 10.0.2.0/24 (1b) host internet-facing ALB & NAT Gateway via IGW."),
            ("Private Subnets (2 AZs)", "10.0.1.0/24 (1a) & 10.0.3.0/24 (1b) isolate the ASG predictor nodes (batch trainer ran in the Lab-provided VPC)."),
            ("Chained Security Groups", "ALB SG opens TCP 80; EC2 SG allows TCP 8080 only from ALB SG + S3 Gateway VPC Endpoint."),
        ],
        accent_color=GREEN,
        font_size=11.8,
    )
    add_card(
        s6, 8.86, 1.15, 3.97, 5.75,
        "CloudFormation IaC (Bonus C3)",
        [
            ("Single Stack Template", "cloudformation.yaml provisions 25+ resources reproducibly in ~3 minutes."),
            ("One-Command Deployer", "deploy_aws_demo.sh auto-detects sandbox roles, deploys stack, and seeds S3 models."),
            ("Full Reproducibility", "Eliminates manual console drift across ephemeral AWS Academy lab sessions."),
        ],
        accent_color=AWS_ORANGE,
        font_size=11.8,
    )
    add_notes(s6, "Point out that no SSH port 22 is open anywhere, no credentials exist in code, EC2 runs strictly in private subnets reaching S3 via a free S3 Gateway VPC Endpoint, and the entire stack is codified in cloudformation.yaml.")

    # -------------------------------------------------------------------------
    # SLIDE 7: EC2 Compute, ALB/ASG Scaling, Lambda & CloudWatch (B2, B6, B7, C2)
    # -------------------------------------------------------------------------
    s7 = prs.slides.add_slide(blank)
    add_header(s7, prs, "EC2 Compute, Auto Scaling, Serverless Lambda & CloudWatch", "B2 · B6 · B7 · Bonus C2", 7)
    add_card(
        s7, 0.5, 1.15, 6.0, 5.75,
        "EC2 Batch Compute & Multi-AZ Scaling (B2, B6)",
        [
            ("Why EC2 t3.medium for Batch?", "2 vCPUs, 4 GiB RAM (+6 GiB swap) & 30 GiB gp3 EBS fit 11.2M filtered ST4000DM000 rows in 3.38 GiB peak RSS for just $0.0418/hr."),
            ("Audited Batch Runtime", "997.4 s shared ingestion + 374.2 s (7d) + 326.7 s (30d); 29 min 18.6 s total audited run ($0.0204 compute). Idle instances stopped post-run."),
            ("Multi-AZ ALB + Auto Scaling Group", "Launch Template (Amazon Linux 2023) spans us-east-1a & us-east-1b (Min 2, Desired 2, Max 4) with CPU Target Tracking at 50%."),
            ("Verified Load Distribution", "load_test.py dispatches concurrent predictions across both AZs (<25 ms p50 latency)."),
        ],
        accent_color=AWS_ORANGE,
    )
    add_card(
        s7, 6.75, 1.15, 6.08, 5.75,
        "AWS Lambda & CloudWatch Observability (C2, B7)",
        [
            ("Serverless Batch Evaluator (Bonus C2)", "Python 3.12 Lambda function reads daily SMART JSON batches & trained LightGBM trees from S3 and writes alert reports to results/lambda-alerts/."),
            ("CloudWatch Logs", "Both EC2 predictor nodes and Lambda stream structured JSON prediction events to /cs489/phase2/disk-failure-prediction."),
            ("CloudWatch Dashboard", "Visualizes ASG CPUUtilization, ALB RequestCount & HealthyHostCount, and custom metrics (PredictionsCount, HighRiskDiskAlerts)."),
            ("Two CloudWatch Alarms", "High-CPU Alarm (ASG CPU > 70%) and Unhealthy-Target Alarm (UnHealthyHostCount ≥ 1)."),
        ],
        accent_color=CYAN,
    )
    add_notes(s7, "Cover B2 justification of t3.medium (3.38 GiB peak RSS fits 4 GiB RAM economically), B6 Multi-AZ ALB + ASG scaling, C2 Lambda serverless scoring, and B7 CloudWatch Dashboard, Logs, and 2 Alarms.")

    # -------------------------------------------------------------------------
    # SLIDE 8: Quantitative Cloud Results Table (A3)
    # -------------------------------------------------------------------------
    s8 = prs.slides.add_slide(blank)
    add_header(s8, prs, "Audited AWS EC2 Results: Baseline vs. Proposed (0.1% FPR Budget)", "Criterion A3", 8)

    rows_data = [
        ["Horizon & Variant", "Avg Precision (AP)", "Test Recall @ 0.1% FPR", "Realized Test FPR", "Warned Drives", "Train+Score (s)", "Compute USD"],
        ["7d Snapshot (Baseline)", "0.83%", "10.38%", "0.185% (Exceeded)", "80 / 488 (16.4%)", "32.5 s", "$0.00038"],
        ["7d Snapshot + Weighted", "7.67%", "17.82%", "0.073% (OK)", "132 / 488 (27.0%)", "40.3 s", "$0.00047"],
        ["7d Temporal Unweighted", "1.19%", "15.22%", "0.530% (Exceeded)", "140 / 488 (28.7%)", "39.3 s", "$0.00046"],
        ["7d Proposed (Temporal + W)", "10.50% (12.7x)", "25.66% (2.47x)", "0.065% (Passed)", "181 / 488 (37.1%)", "53.3 s", "$0.00062"],
        ["30d Snapshot (Baseline)", "7.76%", "14.54%", "0.158% (Exceeded)", "163 / 489 (33.3%)", "26.2 s", "$0.00030"],
        ["30d Snapshot + Weighted", "13.04%", "12.28%", "0.072% (OK)", "148 / 489 (30.3%)", "36.5 s", "$0.00042"],
        ["30d Temporal Unweighted", "7.11%", "12.86%", "0.139% (Exceeded)", "163 / 489 (33.3%)", "35.0 s", "$0.00041"],
        ["30d Proposed (Temporal + W)", "17.14% (2.21x)", "15.15% (1.04x)", "0.074% (Passed)", "199 / 489 (40.7%)", "46.0 s", "$0.00053"],
    ]
    tbl_shape = s8.shapes.add_table(len(rows_data), 7, Inches(0.45), Inches(1.15), Inches(12.43), Inches(4.55))
    tbl = tbl_shape.table
    col_widths = [2.65, 1.75, 2.05, 1.85, 1.85, 1.25, 1.03]
    for idx, w in enumerate(col_widths):
        tbl.columns[idx].width = Inches(w)

    for r_idx, r_vals in enumerate(rows_data):
        is_hdr = r_idx == 0
        is_prop = "Proposed" in r_vals[0]
        for c_idx, val in enumerate(r_vals):
            cell = tbl.cell(r_idx, c_idx)
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            cell.fill.solid()
            if is_hdr:
                cell.fill.fore_color.rgb = AWS_DARK
            elif is_prop:
                cell.fill.fore_color.rgb = RGBColor(224, 242, 254)
            else:
                cell.fill.fore_color.rgb = WHITE if r_idx % 2 == 1 else RGBColor(248, 250, 252)
            p = cell.text_frame.paragraphs[0]
            p.alignment = PP_ALIGN.LEFT if c_idx == 0 else PP_ALIGN.CENTER
            run = p.add_run()
            run.text = val
            run.font.size = Pt(11) if is_hdr else Pt(10.5)
            run.font.bold = is_hdr or is_prop
            run.font.color.rgb = WHITE if is_hdr else (NAVY if is_prop else SLATE)

    add_card(
        s8, 0.45, 5.85, 12.43, 1.15,
        "Key Takeaway: Why Both Temporal Deltas & Class Weighting Matter",
        [
            "Unweighted baselines collapse at extreme thresholds and violate the 0.1% test FPR budget (0.185% at 7d). Combining 1d/7d lag deltas with balanced class weights delivers 12.7x higher 7d AP, warns 37.1% of failing drives (7.0-day median lead time), and holds test FPR at 0.065% (< 0.1%).",
        ],
        accent_color=GREEN,
        font_size=11.5,
    )
    add_notes(s8, "Walk through the 7-day and 30-day rows: point out the 12.7x AP jump (0.83% -> 10.50%), 2.47x recall jump, 181 warned drives with 7-day median warning lead time, and sub-budget 0.065% test FPR at under $0.001 per model fit.")

    # -------------------------------------------------------------------------
    # SLIDE 9: Visual Performance Graphs from EC2 Run (A3)
    # -------------------------------------------------------------------------
    s9 = prs.slides.add_slide(blank)
    add_header(s9, prs, "Cloud Benchmark Plots: 7-Day vs. 30-Day Horizon Ablation", "Criterion A3", 9)
    s9.shapes.add_picture(str(evidence / "experiments/raw-7d/comparison.png"), Inches(0.45), Inches(1.25), width=Inches(6.1))
    s9.shapes.add_picture(str(evidence / "experiments/raw-30d/comparison.png"), Inches(6.78), Inches(1.25), width=Inches(6.1))

    cap = s9.shapes.add_textbox(Inches(0.5), Inches(6.35), Inches(12.3), Inches(0.65))
    cp = cap.text_frame.paragraphs[0]
    cp.alignment = PP_ALIGN.CENTER
    cr = cp.add_run()
    cr.text = "Left: 7-Day Horizon (5.46M test drive-days, 0.061% positives)   |   Right: 30-Day Horizon (5.05M test drive-days, 0.270% positives)\nGenerated directly from audited Amazon EC2 execution artifacts (metrics.json)."
    cr.font.size = Pt(11.5)
    cr.font.bold = True
    cr.font.color.rgb = AWS_DARK
    add_notes(s9, "Explain the left and right plots: note how ranking AP improves at both horizons, while operational recall improvement at 0.1% FPR is strongest on the urgent 7-day horizon where rapid SMART spikes precede failure.")

    # -------------------------------------------------------------------------
    # SLIDE 10: Live AWS Deployment Evidence (1/2): CFN, VPC Map, Multi-AZ ASG
    # -------------------------------------------------------------------------
    live_dir = root / "runs/aws-live-2026-12-18"
    s10 = prs.slides.add_slide(blank)
    add_header(s10, prs, "Live AWS Console Evidence (1/2): IaC, VPC & Multi-AZ ASG", "B5 · B6 · Bonus C3", 10)
    s10.shapes.add_picture(str(live_dir / "aws_cfn_stack.png"), Inches(0.38), Inches(1.12), width=Inches(6.22))
    s10.shapes.add_picture(str(live_dir / "aws_vpc_map.png"), Inches(6.73), Inches(1.12), width=Inches(6.22))
    s10.shapes.add_picture(str(live_dir / "aws_asg_instances.png"), Inches(3.25), Inches(4.24), width=Inches(6.83))
    c10 = s10.shapes.add_textbox(Inches(0.5), Inches(6.82), Inches(12.3), Inches(0.3))
    p10 = c10.text_frame.paragraphs[0]
    p10.alignment = PP_ALIGN.CENTER
    r10 = p10.add_run()
    r10.text = "Top-Left: cs489-phase2-stack CREATE_COMPLETE   |   Top-Right: VPC Resource Map (2 Pub + 2 Priv, IGW, NAT, S3 VPCE)   |   Bottom: ASG 2/2 Healthy (1a & 1b)"
    r10.font.size = Pt(10)
    r10.font.bold = True
    r10.font.color.rgb = AWS_DARK
    add_notes(s10, "Live Dec 18 screenshots from Account 8517-2516-8010 (us-east-1) proving our CloudFormation stack, custom Multi-AZ VPC Resource Map, and Auto Scaling Group spanning us-east-1a and us-east-1b.")

    # -------------------------------------------------------------------------
    # SLIDE 11: Live AWS Deployment Evidence (2/2): S3, Lambda & CloudWatch
    # -------------------------------------------------------------------------
    s11 = prs.slides.add_slide(blank)
    add_header(s11, prs, "Live AWS Console Evidence (2/2): S3, Lambda & CloudWatch", "B3 · B7 · Bonus C2", 11)
    s11.shapes.add_picture(str(live_dir / "aws_s3_layout.png"), Inches(0.38), Inches(1.12), width=Inches(6.22))
    s11.shapes.add_picture(str(live_dir / "aws_lambda.png"), Inches(6.73), Inches(1.12), width=Inches(6.22))
    s11.shapes.add_picture(str(live_dir / "aws_cloudwatch_dashboard.png"), Inches(3.25), Inches(4.24), width=Inches(6.83))
    c11 = s11.shapes.add_textbox(Inches(0.5), Inches(6.82), Inches(12.3), Inches(0.3))
    p11 = c11.text_frame.paragraphs[0]
    p11.alignment = PP_ALIGN.CENTER
    r11 = p11.add_run()
    r11.text = "Top-Left: Private S3 (code/, processed/, raw/, results/)   |   Top-Right: AWS Lambda smart-alert-evaluator   |   Bottom: CloudWatch Dashboard (46 req bursts, 2 healthy hosts)"
    r11.font.size = Pt(10)
    r11.font.bold = True
    r11.font.color.rgb = AWS_DARK
    add_notes(s11, "Live Dec 18 screenshots proving structured S3 prefixes, deployed serverless Lambda evaluator linked to CloudFormation, and real CloudWatch Dashboard graphs with ALB requests, healthy hosts, EC2 CPU, and custom SMART prediction metrics.")

    # -------------------------------------------------------------------------
    # SLIDE 12: Audited Dec 10 Batch EC2 Training Evidence (B2)
    # -------------------------------------------------------------------------
    s12 = prs.slides.add_slide(blank)
    add_header(s12, prs, "Audited Dec 10 Batch EC2 Training & CloudWatch CPU", "Criterion B2", 12)
    s12.shapes.add_picture(str(report_work / "aws-ec2-2026-12-10.png"), Inches(0.45), Inches(1.15), width=Inches(6.1))
    s12.shapes.add_picture(str(report_work / "aws-s3-raw-2026-12-10.png"), Inches(6.78), Inches(1.15), width=Inches(6.1))
    s12.shapes.add_picture(str(report_work / "aws-ec2-usage-2026-12-10.png"), Inches(2.9), Inches(4.15), width=Inches(7.5))
    add_notes(s12, "Dated Dec 10 batch training evidence: EC2 t3.medium in us-east-1a, private S3 bucket storing the 8 raw Backblaze archives (7.46 GB), and CloudWatch 5-minute CPUUtilization reaching 99.95% during LightGBM fitting.")

    # -------------------------------------------------------------------------
    # SLIDE 13: Live Verification Results, Limitations & Conclusion (D2)
    # -------------------------------------------------------------------------
    s13 = prs.slides.add_slide(blank)
    add_header(s13, prs, "Verified Live Multi-AZ API Proof, Limitations & Conclusion", "Criterion D2", 13)
    add_card(
        s13, 0.5, 1.15, 6.1, 5.75,
        "Live AWS Verification Results (Dec 18, 2026)",
        [
            ("Live ALB Endpoint", "http://cs489-phase2-alb-1517541096.us-east-1.elb.amazonaws.com"),
            ("Even Multi-AZ Balancing", "load_test.py routed 14 req to us-east-1a (i-00cc49a7bb52eaee3) and 13 req to us-east-1b (i-0f93ce5ed43e3753a)."),
            ("Critical Failure API Proof", "POST /api/predict scored 98.81% (CRITICAL ALERT @ 0.1% FPR) vs 2.53% Baseline (missed alert!)."),
            ("Direct boto3 S3 Audit", "Written live to s3://cs489-phase2-diskpred-851725168010-us-east-1/results/live-predictions/2026-12-18/157ab725e8e4.json"),
        ],
        accent_color=AWS_ORANGE,
    )
    add_card(
        s13, 6.85, 1.15, 5.98, 5.75,
        "Limitations, Future Work & Team Contributions",
        [
            ("Honest Limitations", "Evaluated on a single hardware cohort (ST4000DM000) and seed 42; drives recur across calendar windows. AWS Academy requires re-running deploy_aws_demo.sh per session."),
            ("Future Extensions", "Cross-model transfer (--holdout-model), multi-seed confidence intervals, ACM HTTPS listener, and ECS Fargate batch workers."),
            ("Team Contributions", "Mahmoud (241805): S3/boto3 pipeline, data audit, VPC & CloudFormation IaC · Ali (248971): LightGBM ablation, ALB/ASG app, Lambda & CloudWatch."),
            ("GitHub Repository", "github.com/Mahmoud-m-fawzy/cs489-disk-failure-prediction"),
        ],
        accent_color=GREEN,
    )
    add_notes(s13, "Summarize verified live metrics, acknowledge limitations honestly, and transition to our open AWS Console tabs for the live Q&A.")

    out_path = root / "CS489_Phase2_Presentation.pptx"
    prs.save(out_path)
    print(f"Saved presentation ({len(prs.slides)} slides): {out_path}")


if __name__ == "__main__":
    main()


