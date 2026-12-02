"""
Module 09: PDF Report Generator using ReportLab.
"""

from pathlib import Path
from typing import Any

from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer

from config.settings import REPORTS_DIR


def export_weekly_report_pdf(report_data: dict[str, Any], filename: str | None = None) -> Path:
    """Render a weekly study report dictionary to a PDF file and return its path."""
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    out_name = filename or f"weekly_report_{report_data['week_start']}_to_{report_data['week_end']}.pdf"
    pdf_path = REPORTS_DIR / out_name

    doc = SimpleDocTemplate(str(pdf_path), pagesize=A4)
    styles = getSampleStyleSheet()
    story = []

    story.append(Paragraph("Student Study Planner - Weekly Report", styles["Title"]))
    story.append(
        Paragraph(
            f"Period: {report_data['week_start']} to {report_data['week_end']}",
            styles["Heading2"],
        )
    )
    story.append(Spacer(1, 12))

    summary = report_data["summary"]
    story.append(Paragraph("Summary", styles["Heading3"]))
    story.append(Paragraph(f"Total Sessions: {summary['total_sessions']}", styles["Normal"]))
    story.append(Paragraph(f"Completed Sessions: {summary['completed_sessions']}", styles["Normal"]))
    story.append(Paragraph(f"Planned Minutes: {summary['planned_minutes']}", styles["Normal"]))
    story.append(Paragraph(f"Actual Minutes Studied: {summary['actual_minutes']}", styles["Normal"]))
    story.append(Spacer(1, 12))

    story.append(Paragraph("Sessions", styles["Heading3"]))
    if not report_data["sessions"]:
        story.append(Paragraph("No study sessions recorded for this week.", styles["Normal"]))
    else:
        for s in report_data["sessions"]:
            line = f"- {s['scheduled_start']} | {s['subject_code']} | {s['title']} ({s['status']}, {s['duration_minutes']} min)"
            story.append(Paragraph(line, styles["Normal"]))

    doc.build(story)
    return pdf_path
