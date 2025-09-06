# File: backend/resume_analyzer.py
import fitz  # PyMuPDF
import re
import pandas as pd
from fpdf import FPDF

def analyze_resume(file_path):
    doc = fitz.open(file_path)
    text = ""
    for page in doc:
        text += page.get_text()

    suggestions = []
    good_points = []
    detailed_insights = []

    # Score logic
    score = 0

    # Basic checks
    if "project" in text.lower():
        score += 10
        good_points.append("Includes project experience.")
    else:
        suggestions.append("Mention at least 1-2 academic or personal projects.")

    if "internship" in text.lower() or "experience" in text.lower():
        score += 10
        good_points.append("Includes internship or work experience.")
    else:
        suggestions.append("Add internship or work experience for a stronger resume.")

    if "skills" in text.lower():
        score += 10
        good_points.append("Skills section is present.")
    else:
        suggestions.append("Add a skills section listing relevant tools or technologies.")

    if "education" in text.lower():
        score += 10
        good_points.append("Education section is present.")
    else:
        suggestions.append("Include an education section with clear qualification details.")

    if len(text.split()) >= 250:
        score += 10
        good_points.append("Good resume length.")
    else:
        suggestions.append("Add more content to reach a professional resume length (~300+ words).")

    # Font size/style analysis
    font_feedback = []
    for page in doc:
        blocks = page.get_text("dict")["blocks"]
        for b in blocks:
            for line in b.get("lines", []):
                for span in line.get("spans", []):
                    font = span.get("font", "")
                    size = span.get("size", 12)
                    text = span.get("text", "").strip()
                    if size < 8:
                        font_feedback.append(f"'{text}' is too small. Increase font size.")
                    elif size > 18:
                        font_feedback.append(f"'{text}' is unusually large. Consider reducing size.")
                    if font.lower() not in ["helvetica", "arial", "times new roman"]:
                        font_feedback.append(f"'{text}' is using uncommon font: {font}. Use standard fonts.")

    detailed_insights.extend(font_feedback)

    final_score = min(score + max(10 - len(suggestions), 0), 100)
    summary = f"Your resume covers {len(good_points)} strong sections. Improve {len(suggestions)} more areas."

    return {
        "score": final_score,
        "summary": summary,
        "details": good_points + detailed_insights,
        "suggestions": suggestions,
    }


# PDF Export
def export_analysis_to_pdf(analysis):
    pdf = FPDF()
    pdf.add_page()
    pdf.set_font("Arial", size=12)
    pdf.cell(0, 10, "Resume Analysis Report", ln=1, align="C")

    pdf.cell(0, 10, f"Score: {analysis['score']}/100", ln=1)
    pdf.multi_cell(0, 10, f"Summary: {analysis['summary']}")

    pdf.ln(5)
    pdf.set_font("Arial", "B", 12)
    pdf.cell(0, 10, "Details:", ln=1)
    pdf.set_font("Arial", size=12)
    for d in analysis["details"]:
        pdf.multi_cell(0, 8, f"- {d}")

    pdf.ln(5)
    pdf.set_font("Arial", "B", 12)
    pdf.cell(0, 10, "Suggestions:", ln=1)
    pdf.set_font("Arial", size=12)
    for s in analysis["suggestions"]:
        pdf.multi_cell(0, 8, f"- {s}")

    output_path = "resume_analysis.pdf"
    pdf.output(output_path)
    return output_path


# Excel Export
def export_analysis_to_excel(analysis):
    data = {
        "Score": [analysis["score"]],
        "Summary": [analysis["summary"]],
        "Details": [" | ".join(analysis["details"])],
        "Suggestions": [" | ".join(analysis["suggestions"])],
    }
    df = pd.DataFrame(data)
    excel_path = "resume_analysis.xlsx"
    df.to_excel(excel_path, index=False)
    return excel_path
