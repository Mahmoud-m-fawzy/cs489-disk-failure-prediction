#!/usr/bin/env python3
"""
Fills CS489 Rubric Sheet.docx with Team 53 / Project 7 student information,
leaving all grading cells blank for the instructor/TA to fill during discussion.
"""

from pathlib import Path
from docx import Document


def main():
    root = Path(__file__).resolve().parent
    src = root / "CS489 Rubric Sheet.docx"
    dst = root / "CS489_Rubric_Sheet_Team53_Filled.docx"

    doc = Document(src)

    # Fill Project Name, Project Number (7), and Team Number (53)
    p_name = doc.paragraphs[22]
    p_name.clear()
    r1 = p_name.add_run("Project Name: ")
    r1.bold = True
    p_name.add_run("Disk Failure Prediction in Cloud Data Centres Under Extreme Class Imbalance")

    p_info = doc.paragraphs[23]
    p_info.clear()
    b1 = p_info.add_run("Project / Topic Number: ")
    b1.bold = True
    p_info.add_run("7      ")
    b2 = p_info.add_run("Team / Group Number: ")
    b2.bold = True
    p_info.add_run("53      ")
    b3 = p_info.add_run("Team Name: ")
    b3.bold = True
    p_info.add_run("Team 53 (N/A)")

    # Fill Student Names & IDs in Table 0 (leaving marks & comments empty for grading)
    members = [
        ("Ali Ahmed Nouraldahr Ibrahim Elsayed Alshawil", "248971"),
        ("Mahmoud Mohamed Mahmoud Fawzy Ali", "241805"),
    ]
    score_table = doc.tables[0]
    for idx, (full_name, student_id) in enumerate(members, start=1):
        row = score_table.rows[idx]
        row.cells[0].paragraphs[0].text = full_name
        row.cells[1].paragraphs[0].text = student_id

    doc.save(dst)
    print(f"Saved filled printable rubric: {dst}")


if __name__ == "__main__":
    main()
