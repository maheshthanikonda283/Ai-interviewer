"""PDF Interview Report generator using ReportLab."""

from io import BytesIO
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer


def generate_interview_pdf(report_data: dict) -> bytes:
    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=letter, rightMargin=48, leftMargin=48, topMargin=48, bottomMargin=48)
    styles = getSampleStyleSheet()
    story = []

    story.append(Paragraph("InterviewGenius AI - Performance Report", styles["Title"]))
    story.append(Spacer(1, 12))

    candidate = report_data.get("candidate_name", "Candidate")
    story.append(Paragraph(f"<b>Candidate:</b> {candidate}", styles["Normal"]))
    story.append(Paragraph(f"<b>Role:</b> {report_data.get('job_role', '')} ({report_data.get('category', '')})", styles["Normal"]))
    story.append(Paragraph(f"<b>Overall Score:</b> {report_data.get('overall_score', 0)}/100 | <b>Technical:</b> {report_data.get('technical_score', 0)}/100 | <b>Communication:</b> {report_data.get('communication_score', 0)}/100", styles["Normal"]))
    story.append(Spacer(1, 10))
    story.append(Paragraph("<i>Note: LLM-generated scores are structured practice guidance and not objective measurements of candidate ability.</i>", styles["Italic"]))
    story.append(Spacer(1, 16))

    story.append(Paragraph("Question-by-Question Evaluations", styles["Heading2"]))
    story.append(Spacer(1, 8))

    for idx, q in enumerate(report_data.get("questions", []), start=1):
        story.append(Paragraph(f"<b>Q{idx} [{q.get('topic', 'General')}]:</b> {q.get('question_text', '')}", styles["Normal"]))
        ans = q.get("answer") or {}
        ev = q.get("evaluation") or {}
        if ans:
            story.append(Paragraph(f"<b>Your Answer:</b> {ans.get('answer_text', '')[:500]}", styles["Normal"]))
        if ev:
            story.append(Paragraph(f"<b>Score:</b> {ev.get('score', 0)}/100", styles["Normal"]))
            if ev.get("strengths"):
                story.append(Paragraph(f"<b>Strengths:</b> {'; '.join(ev['strengths'][:3])}", styles["Normal"]))
            if ev.get("weaknesses"):
                story.append(Paragraph(f"<b>Weaknesses:</b> {'; '.join(ev['weaknesses'][:3])}", styles["Normal"]))
            if ev.get("improved_sample_answer"):
                story.append(Paragraph(f"<b>Suggested Sample Answer:</b> {ev['improved_sample_answer'][:500]}", styles["Normal"]))
        story.append(Spacer(1, 12))

    doc.build(story)
    return buffer.getvalue()
