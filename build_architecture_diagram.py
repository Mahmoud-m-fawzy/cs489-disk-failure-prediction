#!/usr/bin/env python3
"""
Renders a crisp, overlap-free AWS Architecture Diagram PNG (aws_architecture.png)
matching aws_architecture.drawio and AWS Architecture Icons visual guidelines.
"""

from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Rectangle, Circle, Arc


def draw_padlock(ax, cx, cy, color="white", open_shackle=False):
    body = FancyBboxPatch((cx - 0.072, cy - 0.092), 0.144, 0.112,
                          boxstyle="round,pad=0.01,rounding_size=0.02",
                          facecolor="none", edgecolor=color, linewidth=1.45, zorder=6)
    ax.add_patch(body)
    arc_x = cx + (0.04 if open_shackle else 0.0)
    shackle = Arc((arc_x, cy + 0.024), 0.096, 0.105, angle=0,
                  theta1=0, theta2=180, edgecolor=color, linewidth=1.45, zorder=6)
    ax.add_patch(shackle)


def draw_group(ax, x, y, w, h, title, border_color, badge_color=None, badge_symbol="",
               badge_lock=None, fill="none", lw=1.7, ls="-", title_color=None,
               center_title=False, fontsize=9.8, title_pad_y=0.14):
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
            draw_padlock(ax, x + bs / 2, y + h - bs / 2, "white", open_shackle=(badge_lock == "open"))
        else:
            fs = 7.8 if len(badge_symbol) > 2 else 10.5
            ax.text(x + bs / 2, y + h - bs / 2, badge_symbol, color="white",
                    ha="center", va="center", fontsize=fs, fontweight="bold", zorder=5)
        ax.text(x + bs + 0.11, y + h - bs / 2, title, color=tc,
                ha="left", va="center", fontsize=fontsize, fontweight="bold", zorder=5)
    elif center_title:
        ax.text(x + w / 2, y + h - title_pad_y, title, color=tc,
                ha="center", va="top", fontsize=fontsize, fontweight="bold",
                bbox=dict(boxstyle="round,pad=0.10", fc="white" if fill != "none" else "none", ec="none", alpha=0.9),
                zorder=5)
    elif title:
        ax.text(x + 0.14, y + h - title_pad_y, title, color=tc,
                ha="left", va="top", fontsize=fontsize, fontweight="bold", zorder=5)


def draw_icon(ax, cx, cy, color, shape, glyph, label, sublabel="", fontsize=8.3, sub_fs=7.1):
    r = 0.24
    if shape == "circle":
        c = Circle((cx, cy), r, facecolor="white", edgecolor=color, linewidth=2.2, zorder=6)
        ax.add_patch(c)
        ax.text(cx, cy, glyph, color=color, ha="center", va="center",
                fontsize=8.2 if len(glyph) > 3 else 9.6, fontweight="bold", zorder=7)
    else:
        box = FancyBboxPatch((cx - r, cy - r), 2 * r, 2 * r,
                             boxstyle="round,pad=0.02,rounding_size=0.06",
                             facecolor=color, edgecolor="white", linewidth=1.2, zorder=6)
        ax.add_patch(box)
        ax.text(cx, cy, glyph, color="white", ha="center", va="center",
                fontsize=9.6, fontweight="bold", zorder=7)
    if label:
        ax.text(cx, cy - r - 0.08, label, color="#232F3E", ha="center", va="top",
                fontsize=fontsize, fontweight="bold", linespacing=1.12,
                bbox=dict(boxstyle="round,pad=0.05", fc="white", ec="none", alpha=0.85), zorder=7)
    if sublabel:
        n_lines = label.count("\n") + 1 if label else 0
        ax.text(cx, cy - r - 0.10 - 0.20 * n_lines, sublabel, color="#545B64",
                ha="center", va="top", fontsize=sub_fs, linespacing=1.15,
                bbox=dict(boxstyle="round,pad=0.05", fc="white", ec="none", alpha=0.85), zorder=7)


def arrow(ax, pts, color="#315777", lw=1.6, ls="-", label="", lx=None, ly=None, fs=7.2):
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    if len(pts) > 2:
        ax.plot(xs[:-1], ys[:-1], color=color, linewidth=lw, linestyle=ls, zorder=5)
    ax.annotate("", xy=pts[-1], xytext=pts[-2],
                arrowprops=dict(arrowstyle="-|>,head_length=0.50,head_width=0.26",
                                color=color, lw=lw, ls=ls, shrinkA=0, shrinkB=0),
                zorder=5)
    if label:
        mx = lx if lx is not None else (pts[0][0] + pts[-1][0]) / 2
        my = ly if ly is not None else (pts[0][1] + pts[-1][1]) / 2
        ax.text(mx, my, label, fontsize=fs, fontweight="bold", color=color,
                ha="center", va="center",
                bbox=dict(boxstyle="round,pad=0.14", fc="white", ec="none", alpha=0.96),
                zorder=8)


def build_diagram(out_paths):
    fig, ax = plt.subplots(figsize=(18.0, 10.6), dpi=220)
    ax.set_xlim(0, 18.0)
    ax.set_ylim(0, 10.6)
    ax.set_aspect("equal")
    ax.axis("off")
    fig.patch.set_facecolor("white")

    # External actors on the left
    ext_user = FancyBboxPatch((0.20, 7.60), 1.56, 1.05, boxstyle="round,pad=0.04,rounding_size=0.08",
                              facecolor="#F8FAFC", edgecolor="#232F3E", linewidth=1.6, zorder=3)
    ax.add_patch(ext_user)
    ax.text(0.98, 8.30, "Operator / TA", ha="center", va="center", fontsize=9.4, fontweight="bold", color="#232F3E")
    ax.text(0.98, 7.90, "Web Browser &\nREST Client", ha="center", va="center", fontsize=7.9, color="#545B64")

    ext_bb = FancyBboxPatch((0.20, 1.18), 1.56, 1.15, boxstyle="round,pad=0.04,rounding_size=0.08",
                            facecolor="#F8FAFC", edgecolor="#545B64", linewidth=1.6, zorder=3)
    ax.add_patch(ext_bb)
    ax.text(0.98, 1.96, "Backblaze Data", ha="center", va="center", fontsize=9.2, fontweight="bold", color="#232F3E")
    ax.text(0.98, 1.52, "8 Quarterly ZIPs\n(7.46 GB SMART)", ha="center", va="center", fontsize=7.8, color="#545B64")

    # 1. AWS Cloud outer container
    draw_group(ax, 2.08, 0.24, 15.66, 10.12, "AWS Cloud  (Account 851725168010)", "#232F3E",
               badge_color="#232F3E", badge_symbol="AWS", lw=1.8, title_color="#232F3E", fontsize=11.5)

    # 2. Region container
    draw_group(ax, 2.38, 0.56, 15.08, 9.26, "Region: us-east-1 (N. Virginia)", "#147EBA",
               badge_color="#147EBA", badge_symbol="US", lw=1.5, ls="--", fontsize=10.8)

    # 3. Availability Zones A & B
    draw_group(ax, 2.74, 0.96, 4.18, 8.20, "Availability Zone A (us-east-1a)", "#147EBA",
               lw=1.3, ls="--", center_title=True, fontsize=9.8, title_pad_y=0.14)
    draw_group(ax, 9.08, 0.96, 3.88, 8.20, "Availability Zone B (us-east-1b)", "#147EBA",
               lw=1.3, ls="--", center_title=True, fontsize=9.8, title_pad_y=0.14)

    # 4. Custom VPC spanning AZ A and AZ B
    draw_group(ax, 2.58, 2.92, 10.58, 5.80, "VPC: 10.0.0.0/16 (cs489-phase2-vpc)", "#248814",
               badge_color="#248814", badge_symbol="VPC", lw=1.8, fontsize=9.8)

    # Internet Gateway on VPC top border (centered cleanly in the gap between AZ A and AZ B)
    draw_icon(ax, 8.00, 8.72, "#8C4FFF", "circle", "IGW", "Internet gateway", fontsize=8.1)

    # Public Subnet 1 (AZ A) & Public Subnet 2 (AZ B)
    draw_group(ax, 2.94, 6.26, 3.78, 1.72, "Public subnet 1: 10.0.0.0/24", "#7AA116",
               badge_color="#248814", badge_lock="open", fill="#EFF6E8", lw=0.9, title_color="#248814", fontsize=8.9)
    draw_icon(ax, 4.83, 7.06, "#8C4FFF", "circle", "NAT", "NAT gateway", "Outbound updates", fontsize=8.2)

    draw_group(ax, 9.26, 6.26, 3.52, 1.72, "Public subnet 2: 10.0.2.0/24", "#7AA116",
               badge_color="#248814", badge_lock="open", fill="#EFF6E8", lw=0.9, title_color="#248814", fontsize=8.9)
    ax.text(11.02, 6.96, "Multi-AZ ALB\nPublic Subnet B", ha="center", va="center",
            fontsize=8.0, color="#248814", fontweight="bold", alpha=0.8)

    # ALB inside Security Group in the wide center corridor between AZ A and AZ B
    draw_group(ax, 7.12, 6.08, 1.76, 1.88, "ALB Security Group", "#DD344C",
               fill="white", lw=1.4, center_title=True, fontsize=8.4, title_pad_y=0.12)
    ax.text(8.00, 7.56, "Inbound: TCP 80", ha="center", va="top", fontsize=7.0, color="#DD344C")
    draw_icon(ax, 8.00, 6.98, "#8C4FFF", "circle", "ALB", "Application\nLoad Balancer", "HTTP :80", fontsize=8.0)

    # Private Subnet 1 (AZ A) & Private Subnet 2 (AZ B)
    draw_group(ax, 2.94, 3.10, 3.78, 2.86, "Private subnet 1: 10.0.1.0/24", "#00A4A6",
               badge_color="#147EBA", badge_lock="closed", fill="#E9F4FA", lw=0.9, title_color="#147EBA", fontsize=8.9)
    draw_group(ax, 9.26, 3.10, 3.52, 2.86, "Private subnet 2: 10.0.3.0/24", "#00A4A6",
               badge_color="#147EBA", badge_lock="closed", fill="#E9F4FA", lw=0.9, title_color="#147EBA", fontsize=8.9)

    # Auto Scaling Group spanning Private Subnet 1 and Private Subnet 2
    draw_group(ax, 3.10, 3.30, 9.52, 1.98, "", "#ED7100", lw=1.5, ls="--")
    asg_badge = FancyBboxPatch((7.82, 4.68), 0.38, 0.36, boxstyle="round,pad=0.01,rounding_size=0.04",
                               facecolor="#ED7100", edgecolor="white", zorder=6)
    ax.add_patch(asg_badge)
    ax.text(8.01, 4.86, "ASG", color="white", ha="center", va="center", fontsize=8.0, fontweight="bold", zorder=7)
    ax.text(8.01, 4.54, "Auto Scaling group\n(Min 2, Max 4)\nTarget CPU: 50%", color="#D45B07",
            ha="center", va="top", fontsize=7.9, fontweight="bold", linespacing=1.2,
            bbox=dict(boxstyle="round,pad=0.10", fc="white", ec="none", alpha=0.9), zorder=7)

    # EC2 Predictor A inside Security Group
    draw_group(ax, 3.28, 3.46, 3.24, 1.62, "SG: TCP 8080 from ALB (No SSH)", "#DD344C",
               fill="white", lw=1.3, center_title=True, fontsize=7.9, title_pad_y=0.10)
    draw_icon(ax, 4.90, 4.30, "#ED7100", "box", "EC2", "Predictor Node A (t3.micro)", "i-00cc49a7bb52eaee3 · LightGBM", fontsize=8.0)

    # EC2 Predictor B inside Security Group
    draw_group(ax, 9.44, 3.46, 3.00, 1.62, "SG: TCP 8080 from ALB (No SSH)", "#DD344C",
               fill="white", lw=1.3, center_title=True, fontsize=7.9, title_pad_y=0.10)
    draw_icon(ax, 10.94, 4.30, "#ED7100", "box", "EC2", "Predictor Node B (t3.micro)", "i-0f93ce5ed43e3753a · LightGBM", fontsize=8.0)

    # Batch Training EC2 + Encrypted EBS inside Security Group in Private Subnet 1
    draw_group(ax, 2.74, 1.10, 6.20, 1.66, "AWS Academy Lab VPC vpc-024f524657b7d7fd7 (separate, pre-provisioned)", "#248814",
               badge_color="#248814", badge_symbol="VPC", lw=1.5, ls="--", fontsize=8.4)
    draw_group(ax, 2.98, 1.20, 5.70, 1.12, "Lab Instance SG (SSM only · No SSH)", "#DD344C",
               fill="white", lw=1.3, center_title=True, fontsize=7.6, title_pad_y=0.08)
    draw_icon(ax, 4.20, 1.68, "#ED7100", "box", "EC2", "", "", fontsize=7.6)
    ax.text(4.20, 1.30, "Batch Trainer t3.medium", ha="center", va="center", fontsize=7.4, fontweight="bold", color="#232F3E")
    draw_icon(ax, 6.90, 1.68, "#248814", "box", "EBS", "", "", fontsize=7.6)
    ax.text(6.90, 1.30, "30 GiB gp3 (encrypted)", ha="center", va="center", fontsize=7.4, fontweight="bold", color="#232F3E")
    arrow(ax, [(4.46, 1.68), (6.62, 1.68)], color="#248814", lw=1.4)

    # S3 Gateway VPC Endpoint on right border of VPC
    draw_icon(ax, 13.16, 4.02, "#8C4FFF", "circle", "VPCE", "S3 Gateway\nVPC Endpoint", fontsize=7.8)

    # Managed Regional Services Column (Right side inside us-east-1)
    draw_group(ax, 13.94, 0.96, 3.26, 8.20, "Managed AWS Services", "#545B64",
               fill="#FAFAFC", lw=1.1, ls=":", center_title=True, fontsize=9.4, title_pad_y=0.14)

    draw_icon(ax, 14.78, 8.10, "#E7157B", "box", "CFN", "CloudFormation", "cs489-phase2-stack", fontsize=7.9)
    draw_icon(ax, 16.34, 8.10, "#DD344C", "box", "IAM", "IAM & SSM", "IMDSv2 · LabRole", fontsize=7.9)
    draw_icon(ax, 15.56, 6.26, "#E7157B", "box", "CW", "Amazon CloudWatch", "Dashboard · Logs · 2 Alarms", fontsize=8.1)
    draw_icon(ax, 15.56, 4.30, "#248814", "box", "S3", "Private Amazon S3", "SSE-S3 · Versioning · IA Rule\nraw/ · processed/ · results/", fontsize=8.1)
    draw_icon(ax, 15.56, 2.52, "#ED7100", "box", "λ", "AWS Lambda", "Python 3.12 · SMART Alerts", fontsize=8.1)
    draw_icon(ax, 15.56, 1.54, "#8C4FFF", "box", ">_", "AWS CloudShell", "Stages ZIPs & Deploys Stack", fontsize=7.9)

    # Fix overlap on CloudShell sublabel (give it a touch more room above bottom border)
    # Clean Orthogonal Arrows showing exact Data & Control Flows
    arrow(ax, [(1.76, 8.12), (2.22, 8.12), (2.22, 9.35), (8.00, 9.35), (8.00, 8.99)],
          color="#232F3E", lw=1.7, label="HTTP :80  (Operator / Live Demo)", lx=5.10, ly=9.35)
    arrow(ax, [(8.00, 8.22), (8.00, 7.98)], color="#232F3E", lw=1.7)
    arrow(ax, [(7.52, 6.08), (7.52, 5.56), (4.90, 5.56), (4.90, 5.10)],
          color="#147EBA", lw=1.6, label="TCP :8080", lx=6.20, ly=5.56)
    arrow(ax, [(8.48, 6.08), (8.48, 5.56), (10.94, 5.56), (10.94, 5.10)],
          color="#147EBA", lw=1.6, label="TCP :8080", lx=9.70, ly=5.56)

    # EC2 ASG & Batch Trainer -> S3 VPC Endpoint -> S3 Bucket
    arrow(ax, [(12.44, 4.18), (12.88, 4.06)], color="#248814", lw=1.7)
    arrow(ax, [(8.94, 1.86), (13.62, 1.86), (13.62, 4.10), (15.26, 4.20)],
          color="#248814", lw=1.6, label="Batch train: boto3 S3 I/O (Lab IAM role)", lx=11.30, ly=1.86)
    arrow(ax, [(13.44, 4.06), (15.26, 4.28)],
          color="#248814", lw=1.8, label="Private S3\nRoute", lx=14.34, ly=4.44)

    # Backblaze -> CloudShell -> S3
    arrow(ax, [(1.76, 1.76), (2.22, 1.76), (2.22, 0.72), (14.48, 0.72), (14.48, 1.48), (15.26, 1.48)],
          color="#545B64", lw=1.5, label="HTTPS Stream 8 Backblaze ZIPs (7.46 GB)", lx=8.35, ly=0.72)
    arrow(ax, [(14.62, 1.66), (14.62, 3.72), (15.26, 4.14)],
          color="#248814", lw=1.4, label="Stage\nraw/", lx=14.62, ly=3.18, fs=6.8)

    # S3 <-> Lambda (clean vertical arrow with label offset right)
    arrow(ax, [(15.56, 3.44), (15.56, 2.82)],
          color="#ED7100", lw=1.6, label="Read Models &\nWrite Alerts", lx=16.36, ly=3.14, fs=6.9)

    # Telemetry -> CloudWatch (routed cleanly above VPC Private Subnet 2!)
    arrow(ax, [(10.94, 5.10), (10.94, 6.26), (15.26, 6.26)],
          color="#E7157B", lw=1.4, ls="--", label="Logs, Alarms & Custom Metrics", lx=13.38, ly=6.44, fs=7.0)
    arrow(ax, [(15.86, 2.52), (16.98, 2.52), (16.98, 6.26), (15.86, 6.26)],
          color="#E7157B", lw=1.3, ls="--")

    for p in out_paths:
        Path(p).parent.mkdir(parents=True, exist_ok=True)
        fig.savefig(p, dpi=220, bbox_inches="tight", pad_inches=0.06, facecolor="white")
    plt.close(fig)


if __name__ == "__main__":
    root = Path(__file__).resolve().parent
    build_diagram([
        root / "aws_architecture.png",
        root / "runs/report-build/architecture.png",
    ])
    print("Generated crisp overlap-free aws_architecture.png")
