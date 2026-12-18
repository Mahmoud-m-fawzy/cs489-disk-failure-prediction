#!/usr/bin/env python3
"""
Renders the official-style AWS Architecture Diagram PNG (aws_architecture.png)
matching aws_architecture.drawio and AWS Architecture Icons visual guidelines.
"""

from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Rectangle, Circle, Arc


def draw_padlock(ax, cx, cy, color="white", open_shackle=False):
    body = FancyBboxPatch((cx - 0.075, cy - 0.095), 0.15, 0.115,
                          boxstyle="round,pad=0.01,rounding_size=0.02",
                          facecolor="none", edgecolor=color, linewidth=1.5, zorder=6)
    ax.add_patch(body)
    arc_x = cx + (0.04 if open_shackle else 0.0)
    shackle = Arc((arc_x, cy + 0.025), 0.10, 0.11, angle=0,
                  theta1=0, theta2=180, edgecolor=color, linewidth=1.5, zorder=6)
    ax.add_patch(shackle)


def draw_group(ax, x, y, w, h, title, border_color, badge_color=None, badge_symbol="",
               badge_lock=None, fill="none", lw=1.8, ls="-", title_color=None,
               center_title=False, fontsize=10.2):
    rect = Rectangle((x, y), w, h, facecolor=fill, edgecolor=border_color,
                     linewidth=lw, linestyle=ls, zorder=2)
    ax.add_patch(rect)
    tc = title_color or border_color
    if badge_color is not None:
        bs = 0.36
        badge = Rectangle((x, y + h - bs), bs, bs, facecolor=badge_color,
                          edgecolor=badge_color, zorder=4)
        ax.add_patch(badge)
        if badge_lock is not None:
            draw_padlock(ax, x + bs / 2, y + bs * 0.0 + h - bs / 2, "white", open_shackle=(badge_lock == "open"))
        else:
            fs = 8.5 if len(badge_symbol) > 2 else 11
            ax.text(x + bs / 2, y + h - bs / 2, badge_symbol, color="white",
                    ha="center", va="center", fontsize=fs, fontweight="bold", zorder=5)
        ax.text(x + bs + 0.12, y + h - bs / 2, title, color=tc,
                ha="left", va="center", fontsize=fontsize, fontweight="bold", zorder=5)
    elif center_title:
        ax.text(x + w / 2, y + h - 0.16, title, color=tc,
                ha="center", va="top", fontsize=fontsize, fontweight="bold", zorder=5)
    elif title:
        ax.text(x + 0.14, y + h - 0.16, title, color=tc,
                ha="left", va="top", fontsize=fontsize, fontweight="bold", zorder=5)


def draw_icon(ax, cx, cy, color, shape, glyph, label, sublabel="", fontsize=8.6):
    r = 0.24
    if shape == "circle":
        c = Circle((cx, cy), r, facecolor="white", edgecolor=color, linewidth=2.2, zorder=6)
        ax.add_patch(c)
        ax.text(cx, cy, glyph, color=color, ha="center", va="center",
                fontsize=9.5 if len(glyph) > 3 else 10.5, fontweight="bold", zorder=7)
    else:
        box = FancyBboxPatch((cx - r, cy - r), 2 * r, 2 * r,
                             boxstyle="round,pad=0.02,rounding_size=0.06",
                             facecolor=color, edgecolor="white", linewidth=1.2, zorder=6)
        ax.add_patch(box)
        ax.text(cx, cy, glyph, color="white", ha="center", va="center",
                fontsize=10.2, fontweight="bold", zorder=7)
    ax.text(cx, cy - r - 0.07, label, color="#232F3E", ha="center", va="top",
            fontsize=fontsize, fontweight="bold", linespacing=1.12, zorder=7)
    if sublabel:
        n_lines = label.count("\n") + 1
        ax.text(cx, cy - r - 0.09 - 0.18 * n_lines, sublabel, color="#545B64",
                ha="center", va="top", fontsize=7.4, linespacing=1.12, zorder=7)


def arrow(ax, pts, color="#315777", lw=1.6, ls="-", label="", lx=None, ly=None):
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    if len(pts) > 2:
        ax.plot(xs[:-1], ys[:-1], color=color, linewidth=lw, linestyle=ls, zorder=5)
    ax.annotate("", xy=pts[-1], xytext=pts[-2],
                arrowprops=dict(arrowstyle="-|>,head_length=0.52,head_width=0.28",
                                color=color, lw=lw, ls=ls, shrinkA=0, shrinkB=0),
                zorder=5)
    if label:
        mx = lx if lx is not None else (pts[0][0] + pts[-1][0]) / 2
        my = ly if ly is not None else (pts[0][1] + pts[-1][1]) / 2
        ax.text(mx, my, label, fontsize=7.4, fontweight="bold", color=color,
                ha="center", va="center",
                bbox=dict(boxstyle="round,pad=0.14", fc="white", ec="none", alpha=0.92),
                zorder=8)


def build_diagram(out_paths):
    fig, ax = plt.subplots(figsize=(16.8, 10.2), dpi=220)
    ax.set_xlim(0, 16.8)
    ax.set_ylim(0, 10.2)
    ax.set_aspect("equal")
    ax.axis("off")
    fig.patch.set_facecolor("white")

    # External actors on the left
    ext_user = FancyBboxPatch((0.18, 7.05), 1.52, 1.05, boxstyle="round,pad=0.04,rounding_size=0.08",
                              facecolor="#F8FAFC", edgecolor="#232F3E", linewidth=1.6, zorder=3)
    ax.add_patch(ext_user)
    ax.text(0.94, 7.76, "Operator / TA", ha="center", va="center", fontsize=9.4, fontweight="bold", color="#232F3E")
    ax.text(0.94, 7.36, "Web Browser &\nREST Client", ha="center", va="center", fontsize=7.9, color="#545B64")

    ext_bb = FancyBboxPatch((0.18, 1.45), 1.52, 1.15, boxstyle="round,pad=0.04,rounding_size=0.08",
                            facecolor="#F8FAFC", edgecolor="#545B64", linewidth=1.6, zorder=3)
    ax.add_patch(ext_bb)
    ax.text(0.94, 2.24, "Backblaze Data", ha="center", va="center", fontsize=9.2, fontweight="bold", color="#232F3E")
    ax.text(0.94, 1.80, "8 Quarterly ZIPs\n(7.46 GB SMART)", ha="center", va="center", fontsize=7.8, color="#545B64")

    # 1. AWS Cloud outer container
    draw_group(ax, 2.02, 0.22, 14.55, 9.75, "AWS Cloud", "#232F3E",
               badge_color="#232F3E", badge_symbol="☁", lw=1.8, title_color="#232F3E", fontsize=12)

    # 2. Region container
    draw_group(ax, 2.32, 0.46, 14.02, 9.02, "Region: us-east-1 (N. Virginia)", "#147EBA",
               badge_color="#147EBA", badge_symbol="⚑", lw=1.5, ls="--", fontsize=11)

    # 3. Availability Zones A & B
    draw_group(ax, 2.72, 0.90, 4.10, 7.90, "Availability Zone A (us-east-1a)", "#147EBA",
               lw=1.3, ls="--", center_title=True, fontsize=10.0)
    draw_group(ax, 8.32, 0.90, 3.80, 7.90, "Availability Zone B (us-east-1b)", "#147EBA",
               lw=1.3, ls="--", center_title=True, fontsize=10.0)

    # 4. Custom VPC spanning AZ A and AZ B
    draw_group(ax, 2.52, 1.08, 9.80, 7.22, "VPC: 10.0.0.0/16 (cs489-phase2-vpc)", "#248814",
               badge_color="#248814", badge_symbol="VPC", lw=1.8, fontsize=10.2)

    # Internet Gateway on VPC top border
    draw_icon(ax, 7.56, 8.30, "#8C4FFF", "circle", "IGW", "Internet gateway", fontsize=8.4)

    # Public Subnet 1 (AZ A) & Public Subnet 2 (AZ B)
    draw_group(ax, 2.90, 6.08, 3.74, 1.66, "Public subnet 1: 10.0.0.0/24", "#7AA116",
               badge_color="#248814", badge_lock="open", fill="#EFF6E8", lw=0.9, title_color="#248814", fontsize=9.1)
    draw_icon(ax, 4.77, 6.84, "#8C4FFF", "circle", "NAT", "NAT gateway", "(Outbound routing)", fontsize=8.4)

    draw_group(ax, 8.50, 6.08, 3.44, 1.66, "Public subnet 2: 10.0.2.0/24", "#7AA116",
               badge_color="#248814", badge_lock="open", fill="#EFF6E8", lw=0.9, title_color="#248814", fontsize=9.1)

    # ALB inside Security Group between Public Subnets 1 & 2
    draw_group(ax, 6.76, 5.76, 1.60, 1.72, "Security group", "#DD344C",
               fill="white", lw=1.4, center_title=True, fontsize=8.8)
    draw_icon(ax, 7.56, 6.74, "#8C4FFF", "circle", "ALB", "Application\nLoad Balancer", "HTTP :80", fontsize=8.2)

    # Private Subnet 1 (AZ A) & Private Subnet 2 (AZ B)
    draw_group(ax, 2.90, 1.26, 3.74, 4.52, "Private subnet 1: 10.0.1.0/24", "#00A4A6",
               badge_color="#147EBA", badge_lock="closed", fill="#E9F4FA", lw=0.9, title_color="#147EBA", fontsize=9.1)
    draw_group(ax, 8.50, 1.26, 3.44, 4.52, "Private subnet 2: 10.0.3.0/24", "#00A4A6",
               badge_color="#147EBA", badge_lock="closed", fill="#E9F4FA", lw=0.9, title_color="#147EBA", fontsize=9.1)

    # Auto Scaling Group across Private Subnet 1 and Private Subnet 2
    draw_group(ax, 3.06, 3.16, 8.72, 1.88, "", "#ED7100", lw=1.5, ls="--")
    asg_badge = FancyBboxPatch((7.38, 4.52), 0.36, 0.36, boxstyle="round,pad=0.01,rounding_size=0.04",
                               facecolor="#ED7100", edgecolor="white", zorder=6)
    ax.add_patch(asg_badge)
    ax.text(7.56, 4.70, "ASG", color="white", ha="center", va="center", fontsize=8.2, fontweight="bold", zorder=7)
    ax.text(7.56, 4.40, "Auto Scaling group\n(Min 2, Max 4 · CPU 50%)", color="#D45B07",
            ha="center", va="top", fontsize=8.3, fontweight="bold", zorder=7)

    # EC2 Predictor A inside Security Group
    draw_group(ax, 3.22, 3.30, 3.26, 1.56, "Security group (TCP 8080 from ALB)", "#DD344C",
               fill="white", lw=1.3, center_title=True, fontsize=8.1)
    draw_icon(ax, 4.85, 4.12, "#ED7100", "box", "EC2", "Predictor Node A", "AL2023 · LightGBM + boto3", fontsize=8.2)

    # EC2 Predictor B inside Security Group
    draw_group(ax, 8.68, 3.30, 2.96, 1.56, "Security group (TCP 8080 from ALB)", "#DD344C",
               fill="white", lw=1.3, center_title=True, fontsize=8.1)
    draw_icon(ax, 10.16, 4.12, "#ED7100", "box", "EC2", "Predictor Node B", "AL2023 · LightGBM + boto3", fontsize=8.2)

    # Batch Training EC2 + Encrypted EBS inside Security Group in Private Subnet 1
    draw_group(ax, 3.22, 1.42, 3.26, 1.58, "Security group (Lab SG · No SSH)", "#DD344C",
               fill="white", lw=1.3, center_title=True, fontsize=8.1)
    draw_icon(ax, 4.14, 2.24, "#ED7100", "box", "EC2", "Batch Trainer", "t3.medium (7d & 30d)", fontsize=8.1)
    draw_icon(ax, 5.62, 2.24, "#248814", "box", "EBS", "Encrypted EBS", "30 GiB gp3", fontsize=8.1)
    arrow(ax, [(4.42, 2.24), (5.34, 2.24)], color="#248814", lw=1.4)

    # S3 Gateway VPC Endpoint on right border of VPC
    draw_icon(ax, 12.32, 3.92, "#8C4FFF", "circle", "VPCE", "S3 Gateway\nVPC Endpoint", fontsize=8.0)

    # Managed Regional Services Column (Right side inside us-east-1)
    draw_group(ax, 12.96, 0.90, 3.16, 7.90, "Managed AWS Services", "#545B64",
               fill="#FAFAFC", lw=1.1, ls=":", center_title=True, fontsize=9.5)

    draw_icon(ax, 13.76, 7.82, "#E7157B", "box", "CFN", "CloudFormation", "IaC Stack (Bonus C3)", fontsize=8.0)
    draw_icon(ax, 15.32, 7.82, "#DD344C", "box", "IAM", "IAM Role & SSM", "IMDSv2 · LabRole", fontsize=8.0)
    draw_icon(ax, 14.54, 6.12, "#E7157B", "box", "CW", "Amazon CloudWatch", "Dashboard · Logs · 2 Alarms", fontsize=8.3)
    draw_icon(ax, 14.54, 4.30, "#248814", "box", "S3", "Private Amazon S3", "SSE-S3 · Versioning · Lifecycle\nraw/ · processed/ · results/", fontsize=8.3)
    draw_icon(ax, 14.54, 2.62, "#ED7100", "box", "λ", "AWS Lambda", "SMART Batch Alerts (Bonus C2)", fontsize=8.3)
    draw_icon(ax, 14.54, 1.44, "#8C4FFF", "box", ">_", "AWS CloudShell", "Stages Raw ZIPs & Stack", fontsize=8.2)

    # Clean Orthogonal Arrows showing exact Data & Control Flows
    arrow(ax, [(1.70, 7.58), (2.16, 7.58), (2.16, 8.98), (7.56, 8.98), (7.56, 8.58)],
          color="#232F3E", lw=1.7, label="HTTP :80", lx=4.85, ly=9.12)
    arrow(ax, [(7.56, 7.72), (7.56, 7.02)], color="#232F3E", lw=1.7)
    arrow(ax, [(7.18, 5.76), (7.18, 5.18), (4.85, 5.18), (4.85, 4.86)],
          color="#147EBA", lw=1.6, label="TCP :8080", lx=6.02, ly=5.29)
    arrow(ax, [(7.94, 5.76), (7.94, 5.18), (10.16, 5.18), (10.16, 4.86)],
          color="#147EBA", lw=1.6, label="TCP :8080", lx=9.05, ly=5.29)

    # EC2 ASG & Batch Trainer -> S3 VPC Endpoint -> S3 Bucket
    arrow(ax, [(11.78, 4.05), (12.06, 3.96)], color="#248814", lw=1.7)
    arrow(ax, [(6.48, 2.22), (12.32, 2.22), (12.32, 3.64)],
          color="#248814", lw=1.6, label="Train & Score I/O (boto3)", lx=9.45, ly=2.36)
    arrow(ax, [(12.58, 3.96), (14.26, 4.24)],
          color="#248814", lw=1.8, label="Private S3 Route", lx=13.42, ly=4.34)

    # Backblaze -> CloudShell -> S3
    arrow(ax, [(1.70, 1.98), (2.16, 1.98), (2.16, 0.66), (13.38, 0.66), (13.38, 1.44), (14.26, 1.44)],
          color="#545B64", lw=1.5, label="HTTPS Stream 8 ZIPs (7.46 GB)", lx=7.8, ly=0.55)
    arrow(ax, [(13.48, 1.56), (13.48, 3.72), (14.26, 4.12)],
          color="#248814", lw=1.5, label="Stage raw/", lx=13.48, ly=2.92)

    # S3 <-> Lambda
    arrow(ax, [(14.54, 3.52), (14.54, 2.90)],
          color="#ED7100", lw=1.6, label="Read Models &\nWrite Alerts", lx=15.32, ly=3.22)

    # Telemetry -> CloudWatch
    arrow(ax, [(10.16, 5.04), (10.16, 6.12), (14.26, 6.12)],
          color="#E7157B", lw=1.4, ls="--", label="Logs, Alarms & Custom Metrics", lx=12.18, ly=6.28)
    arrow(ax, [(15.86, 2.62), (15.96, 2.62), (15.96, 6.12), (14.82, 6.12)],
          color="#E7157B", lw=1.3, ls="--")

    for p in out_paths:
        Path(p).parent.mkdir(parents=True, exist_ok=True)
        fig.savefig(p, dpi=220, bbox_inches="tight", pad_inches=0.08, facecolor="white")
    plt.close(fig)


if __name__ == "__main__":
    root = Path(__file__).resolve().parent
    build_diagram([
        root / "aws_architecture.png",
        root / "runs/report-build/architecture.png",
    ])
    print("Generated clean aws_architecture.png")
