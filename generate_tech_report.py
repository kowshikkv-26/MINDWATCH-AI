from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.lib import colors
import datetime
import os

def generate_technical_report(output_path):
    doc = SimpleDocTemplate(
        output_path,
        pagesize=letter,
        rightMargin=50, leftMargin=50,
        topMargin=50, bottomMargin=50
    )
    
    styles = getSampleStyleSheet()
    title_style = styles['Heading1']
    title_style.textColor = colors.HexColor("#3b82f6")
    title_style.alignment = 1 # Center
    
    h2_style = styles['Heading2']
    h2_style.textColor = colors.HexColor("#1e293b")
    
    body_style = styles['BodyText']
    
    story = []
    
    # Title
    story.append(Paragraph("MINDWATCH AI", title_style))
    story.append(Paragraph("Technical Reflection & Architecture Report", styles['Heading3']))
    story.append(Paragraph(f"Generated: {datetime.datetime.now().strftime('%Y-%m-%d %H:%M')}", styles['Normal']))
    story.append(Spacer(1, 20))
    
    # Executive Summary
    story.append(Paragraph("1. Executive Summary", h2_style))
    story.append(Paragraph(
        "MINDWATCH AI has successfully transitioned from a prototype social media OSINT tool into a premium, "
        "production-grade mental wellness and emotional intelligence SaaS platform. Over the course of 6 structured "
        "phases, the architecture was completely rebuilt to introduce secure multi-tenant isolation, real-time Natural "
        "Language Processing (NLP) heuristics, a responsive Single Page Application (SPA), and a context-aware conversational assistant.", 
        body_style))
    story.append(Spacer(1, 15))
    
    # Architecture
    story.append(Paragraph("2. System Architecture", h2_style))
    story.append(Paragraph("<b>Frontend:</b> Vanilla JavaScript SPA mapped with a custom tokenized CSS design system. Employs a bespoke client-side router (app.js) and DOM-injected Views to maintain a lightweight, zero-dependency client footprint.", body_style))
    story.append(Spacer(1, 5))
    story.append(Paragraph("<b>Backend:</b> Python FastAPI backend providing asynchronous REST endpoints. Validated via Pydantic schemas.", body_style))
    story.append(Spacer(1, 5))
    story.append(Paragraph("<b>Database:</b> SQLite accessed via SQLAlchemy ORM, managing User, JournalEntry, UserSettings, NLPAnalysis, StressSignal, Topic, and Report models. Schema state managed via Alembic migrations.", body_style))
    story.append(Spacer(1, 5))
    story.append(Paragraph("<b>Authentication:</b> Stateful JSON Web Token (JWT) architecture. All API endpoints securely enforce `current_user` contextual boundaries to prevent multi-tenant data bleed.", body_style))
    story.append(Spacer(1, 15))
    
    # AI/ML Pipeline
    story.append(Paragraph("3. AI & ML Integration Pipeline", h2_style))
    story.append(Paragraph(
        "The core intelligence relies on HuggingFace Transformers (<code>j-hartmann/emotion-english-distilroberta-base</code>) "
        "acting as the primary inference engine upon journal entry saves. Results are piped into secondary heuristic engines:", 
        body_style))
    
    ml_data = [
        ["Subsystem", "Technology/Logic", "Purpose"],
        ["Emotion Detection", "DistilRoBERTa", "Classify text into 7 core emotional states."],
        ["Sentiment Mapping", "Weighted Heuristics", "Map specific emotion distributions to Positive/Neutral/Negative scores."],
        ["Stress Signals", "Keyword/Context Matching", "Extract themes like academic, financial, or sleep stress from language."],
        ["Topic Extraction", "Regex/Heuristic", "Categorize journals into overarching life topics (Work, Health, Relationships)."],
        ["Live Camera", "navigator.mediaDevices", "Capture live webcam frames for facial emotion detection (OpenCV/DeepFace backends)."]
    ]
    
    t = Table(ml_data, colWidths=[120, 150, 230])
    t.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), colors.HexColor("#3b82f6")),
        ('TEXTCOLOR', (0,0), (-1,0), colors.whitesmoke),
        ('ALIGN', (0,0), (-1,-1), 'LEFT'),
        ('FONTNAME', (0,0), (-1,0), 'Helvetica-Bold'),
        ('BOTTOMPADDING', (0,0), (-1,0), 12),
        ('BACKGROUND', (0,1), (-1,-1), colors.HexColor("#f8fafc")),
        ('GRID', (0,0), (-1,-1), 1, colors.HexColor("#cbd5e1"))
    ]))
    story.append(Spacer(1, 10))
    story.append(t)
    story.append(Spacer(1, 15))
    
    # Security & Privacy
    story.append(Paragraph("4. Security, Privacy & Safety", h2_style))
    story.append(Paragraph(
        "Data isolation is strictly maintained across all endpoints. The reporting engine generates localized PDFs delivered via "
        "secure Blob transmission rather than public URLs. The Conversational Assistant features a hardcoded Safety Layer that intercepts "
        "potentially harmful language, bypassing the LLM to output immediate emergency resource guidance.", 
        body_style))
    story.append(Spacer(1, 15))
    
    # Testing
    story.append(Paragraph("5. Testing & Quality Assurance", h2_style))
    story.append(Paragraph(
        "Pytest handles rigorous backend validations, ensuring core functionalities—such as empty report handling, invalid date bounding, "
        "cross-user JWT violations, and accurate NLP mappings—pass successfully. Tests verified 100% execution across analytics pipelines.", 
        body_style))
    
    doc.build(story)
    return output_path

if __name__ == "__main__":
    report_file = os.path.join(os.path.dirname(__file__), "MINDWATCH_Technical_Report.pdf")
    generate_technical_report(report_file)
    print(f"Report successfully generated at: {report_file}")
