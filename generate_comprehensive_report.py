from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, ListFlowable, ListItem
from reportlab.lib import colors
import datetime
import os

def create_comprehensive_report(output_path):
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
    title_style.fontSize = 22
    title_style.spaceAfter = 20
    
    h2_style = styles['Heading2']
    h2_style.textColor = colors.HexColor("#1e293b")
    h2_style.fontSize = 14
    h2_style.spaceAfter = 10
    h2_style.spaceBefore = 15
    
    h3_style = styles['Heading3']
    h3_style.textColor = colors.HexColor("#475569")
    h3_style.fontSize = 12
    h3_style.spaceAfter = 8
    
    body_style = styles['BodyText']
    body_style.fontSize = 10
    body_style.leading = 14
    body_style.spaceAfter = 10
    
    story = []
    
    # Title
    story.append(Paragraph("MINDWATCH AI", title_style))
    story.append(Paragraph("Comprehensive Project & Architecture Summary", h2_style))
    story.append(Paragraph(f"Generated: {datetime.datetime.now().strftime('%Y-%m-%d %H:%M')}", body_style))
    story.append(Spacer(1, 15))
    
    # 1. Project Overview
    story.append(Paragraph("1. Project Overview", h2_style))
    story.append(Paragraph(
        "MINDWATCH AI is a premium, AI-powered mental wellness monitoring and emotional intelligence platform. "
        "It empowers users to track their emotional patterns securely through an encrypted personal journal. "
        "The system instantly analyzes linguistic inputs to extract emotional states, detect stress signals, "
        "and associate findings with overarching life topics. All analysis happens within isolated local "
        "boundaries, ensuring complete user privacy.", body_style))
    
    # 2. Technology Stack
    story.append(Paragraph("2. Technology Stack", h2_style))
    story.append(Paragraph("The platform is built using a modern, decoupled architecture:", body_style))
    
    tech_stack = [
        ListItem(Paragraph("<b>Frontend UI:</b> Pure Vanilla JavaScript configured as a Single Page Application (SPA). Styled using a custom CSS Token System to achieve a premium 'SaaS' aesthetic without relying on bulky frameworks.", body_style)),
        ListItem(Paragraph("<b>Backend API:</b> Python 3 running FastAPI for asynchronous, high-performance RESTful routing.", body_style)),
        ListItem(Paragraph("<b>Database:</b> SQLite accessed via the SQLAlchemy ORM. Migrations are strictly handled by Alembic.", body_style)),
        ListItem(Paragraph("<b>Authentication:</b> JSON Web Tokens (JWT) mapped to secure password hashes (bcrypt), preventing cross-tenant data bleed.", body_style)),
        ListItem(Paragraph("<b>Data Visualization:</b> Chart.js for rendering dynamic emotional trends over time.", body_style)),
        ListItem(Paragraph("<b>PDF Generation:</b> ReportLab dynamically builds customizable wellness reports directly on the server.", body_style))
    ]
    story.append(ListFlowable(tech_stack, bulletType='bullet', spaceAfter=10))
    
    # 3. System Architecture
    story.append(Paragraph("3. System Architecture", h2_style))
    story.append(Paragraph(
        "MINDWATCH operates on a 3-tier architecture. The <b>Presentation Layer</b> operates purely in the browser, "
        "managing views (Dashboard, Journal, Trends, Insights, AI Assistant) via a lightweight client-side router (`app.js`). "
        "It communicates asynchronously with the <b>Application Layer</b> (FastAPI), which validates all requests through "
        "Pydantic schemas and enforces strict `current_user` JWT filters. Finally, the <b>Data & Intelligence Layer</b> "
        "handles data persistence (SQLAlchemy) alongside the heavy Machine Learning inference execution.", body_style))
    
    # 4. Machine Learning & Models
    story.append(Paragraph("4. Core Machine Learning Models", h2_style))
    story.append(Paragraph("<b>Primary NLP Model: <code>j-hartmann/emotion-english-distilroberta-base</code></b>", h3_style))
    story.append(Paragraph(
        "For the core textual emotion analysis, MINDWATCH leverages a pre-trained transformer model deployed via the "
        "HuggingFace pipeline. ", body_style))
    
    story.append(Paragraph("<b>How The Model Was Trained & Fine-Tuned:</b>", h3_style))
    training_details = [
        ListItem(Paragraph("<b>Base Architecture:</b> DistilRoBERTa is a compressed ('distilled') version of the RoBERTa model. It was pre-trained by researchers on massive open-source English text corpora (such as English Wikipedia and BookCorpus) using self-supervised learning.", body_style)),
        ListItem(Paragraph("<b>Fine-Tuning Dataset:</b> Researcher J. Hartmann fine-tuned this specific model on 6 diverse, publicly available emotion datasets (including GoEmotions, DailyDialog, and Emotion Stimulus).", body_style)),
        ListItem(Paragraph("<b>Output Distribution:</b> The fine-tuning specialized the model to perform multi-class classification predicting 7 Ekman-style emotions: <i>Anger, Disgust, Fear, Joy, Neutral, Sadness, and Surprise</i>.", body_style)),
        ListItem(Paragraph("<b>Integration:</b> Within MINDWATCH, this model is downloaded locally and executed offline. When a user submits a journal, the text is tokenized, passed through the DistilRoBERTa attention layers, and outputs a normalized probability array for the 7 emotions.", body_style))
    ]
    story.append(ListFlowable(training_details, bulletType='bullet', spaceAfter=10))

    story.append(Paragraph("<b>Computer Vision & Audio Pipelines:</b>", h3_style))
    cv_audio = [
        ListItem(Paragraph("<b>Image/Live Camera:</b> The system utilizes <code>DeepFace</code> backed by OpenCV to capture live webcam streams via `navigator.mediaDevices` and detect facial structures and emotions.", body_style)),
        ListItem(Paragraph("<b>Audio:</b> Legacy integration via <code>SpeechRecognition</code> and <code>pydub</code> maps speech-to-text before feeding the transcriptions back into the DistilRoBERTa NLP pipeline.", body_style))
    ]
    story.append(ListFlowable(cv_audio, bulletType='bullet', spaceAfter=10))

    # 5. Applied Heuristics
    story.append(Paragraph("5. Applied Heuristic Expansions", h2_style))
    story.append(Paragraph(
        "Instead of training multiple heavy models, MINDWATCH applies smart lexical and rule-based heuristics on top of the "
        "core NLP output to derive highly complex insights:", body_style))
    heuristics = [
        ListItem(Paragraph("<b>Sentiment Derivation:</b> Aggregates raw emotion scores (Joy vs Anger/Sadness/Fear) to calculate a macro Positive/Neutral/Negative percentage.", body_style)),
        ListItem(Paragraph("<b>Stress Signals:</b> A lexical scanning engine parses the journal to identify stress anchors (e.g., 'exams', 'deadlines', 'bills'). It maps these keywords to the underlying emotion scores to categorize stress into Academic, Financial, Work, or Relational buckets.", body_style)),
        ListItem(Paragraph("<b>Topic Extraction:</b> The system clusters frequent vocabulary against semantic lists to surface recurring life themes, providing the user with 'Aspect Level' emotional intelligence.", body_style))
    ]
    story.append(ListFlowable(heuristics, bulletType='bullet', spaceAfter=10))
    
    # 6. Conclusion
    story.append(Paragraph("6. Conclusion", h2_style))
    story.append(Paragraph(
        "MINDWATCH AI represents a highly efficient blend of state-of-the-art Natural Language Processing combined with "
        "lightweight programmatic heuristics. By leveraging a distilled transformer network, the application maintains fast "
        "inference times entirely offline. Coupled with strict local SQLite database architectures and JWT protection, the "
        "platform guarantees privacy while delivering professional, clinical-grade emotional monitoring.", body_style))

    doc.build(story)
    return output_path

if __name__ == "__main__":
    report_file = os.path.join(os.path.dirname(__file__), "MINDWATCH_Comprehensive_Project_Summary.pdf")
    create_comprehensive_report(report_file)
    print(f"Summary successfully generated at: {report_file}")
