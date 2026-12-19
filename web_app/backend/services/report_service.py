from sqlalchemy.orm import Session
from models.models import User, Report, JournalEntry
from datetime import datetime, timedelta, timezone
from pathlib import Path
import json
import logging
from api.analytics import get_sentiment, get_emotions, get_stress_analytics, get_topic_analytics, get_insights
from services.assistant_service import AssistantService
from dateutil import parser
from reportlab.lib.pagesizes import letter
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from xml.sax.saxutils import escape
from reportlab.graphics.shapes import Drawing
from reportlab.graphics.charts.piecharts import Pie
from reportlab.graphics.charts.barcharts import VerticalBarChart
from reportlab.lib import colors

REPORT_STORAGE_DIR = Path(__file__).resolve().parent.parent / "reports_storage"
logger = logging.getLogger(__name__)

class ReportService:
    @staticmethod
    def calculate_date_range(period: str, start_date_str: str = None, end_date_str: str = None):
        end_date = datetime.now(timezone.utc).replace(tzinfo=None)
        if period == "7d":
            start_date = end_date - timedelta(days=7)
        elif period == "30d":
            start_date = end_date - timedelta(days=30)
        elif period == "90d":
            start_date = end_date - timedelta(days=90)
        elif period == "custom":
            if not start_date_str or not end_date_str:
                raise ValueError("Custom period requires start_date and end_date")
            start_date = parser.isoparse(start_date_str)
            end_date = parser.isoparse(end_date_str)
            if start_date.tzinfo is not None:
                start_date = start_date.astimezone(timezone.utc).replace(tzinfo=None)
            if end_date.tzinfo is not None:
                end_date = end_date.astimezone(timezone.utc).replace(tzinfo=None)
            if start_date >= end_date:
                raise ValueError("Start date must be before end date")
        else:
            raise ValueError("Invalid period")
        return start_date, end_date

    @staticmethod
    def generate_report_data(db: Session, user: User, period: str, start_date_str: str = None, end_date_str: str = None, include_ai: bool = False, source: str = "all"):
        start_date, end_date = ReportService.calculate_date_range(period, start_date_str, end_date_str)
        
        # Pass the resolved range explicitly so custom reports use the dates the
        # user selected rather than being approximated by a fixed period.
        sentiment = get_sentiment(period, source, db, user, start_date, end_date)
        emotions = get_emotions(period, source, db, user, start_date, end_date)
        stress = get_stress_analytics(period, source, db, user, start_date, end_date)
        topics = get_topic_analytics(period, source, db, user, start_date, end_date)
        insights = get_insights(period, source, db, user, start_date, end_date)
        
        curr_sentiment = sentiment.get("current", {})
        total_analyzed = curr_sentiment.get("total", 0)
        sources = curr_sentiment.get("sources", {"journal": 0, "assistant_chat": 0})
        
        if total_analyzed == 0:
            raise ValueError("Not enough data to generate a report.")

        report_data = {
            "product": "MindWatch AI",
            "report_period": {
                "start": start_date.isoformat(),
                "end": end_date.isoformat(),
                "type": period
            },
            "data_sources": {
                "total": total_analyzed,
                "journal": sources.get("journal", 0),
                "assistant_chat": sources.get("assistant_chat", 0)
            },
            "sentiment": sentiment.get("current", {}),
            "emotions": emotions.get("emotions", []),
            "stress_signals": stress,
            "topics": topics.get("topics", []),
            "insights": insights.get("insights", [])
        }

        if include_ai:
            assistant = AssistantService()
            prompt = f"Please provide a short reflection on my wellness report for the period starting {start_date.strftime('%b %d')}. Be concise and supportive. Do not diagnose."
            # Report reflections use the same safety/provider seam as chat and
            # receive only the aggregated report context.
            from services.context_service import ContextService
            context = ContextService.build_analytics_context(db, user, period, start_date, end_date)
            try:
                report_data["ai_reflection"] = assistant.generate_reflection(prompt, context)
            except Exception:
                logger.error("AI report reflection failed")
                report_data["ai_reflection"] = "AI reflection unavailable."

        return report_data, start_date, end_date

    @staticmethod
    def generate_pdf(report_data: dict, output_path: str):
        doc = SimpleDocTemplate(output_path, pagesize=letter)
        styles = getSampleStyleSheet()
        elements = []
        
        title_style = styles['Title']
        h2_style = styles['Heading2']
        normal_style = styles['Normal']
        
        elements.append(Paragraph("MINDWATCH AI - Personal Wellness Report", title_style))
        elements.append(Spacer(1, 12))
        
        period = report_data.get("report_period", {})
        start = period.get('start', '')[:10]
        end = period.get('end', '')[:10]
        elements.append(Paragraph(f"Period: {start} to {end}", normal_style))
        elements.append(Spacer(1, 24))
        
        elements.append(Paragraph("1. Data Sources", h2_style))
        data_src = report_data.get("data_sources", {})
        elements.append(Paragraph(f"Journal entries analyzed: {data_src.get('journal', 0)}", normal_style))
        elements.append(Paragraph(f"Assistant messages analyzed: {data_src.get('assistant_chat', 0)}", normal_style))
        elements.append(Paragraph(f"Total user-authored texts: {data_src.get('total', 0)}", normal_style))
        
        if data_src.get('assistant_chat', 0) > 0:
            elements.append(Spacer(1, 6))
            elements.append(Paragraph("Note: This report includes analytics from your AI Assistant conversations based on your wellness settings.", normal_style))
            
        elements.append(Spacer(1, 12))
        
        elements.append(Paragraph("2. Overview (Sentiment)", h2_style))
        
        sent = report_data.get("sentiment", {})
        avg_sent = sent.get("average_score", 0)
        elements.append(Paragraph(f"Average Sentiment Score: {avg_sent:.2f} (-1 to 1)", normal_style))
        
        # Sentiment Bar Chart
        pos = sent.get('positive', 0)
        neu = sent.get('neutral', 0)
        neg = sent.get('negative', 0)
        if pos + neu + neg > 0:
            d = Drawing(400, 200)
            bc = VerticalBarChart()
            bc.x = 50
            bc.y = 50
            bc.height = 125
            bc.width = 300
            bc.data = [[pos, neu, neg]]
            bc.categoryAxis.categoryNames = ['Positive', 'Neutral', 'Negative']
            bc.bars[0].fillColor = colors.HexColor('#22c55e') # Green
            bc.bars[1].fillColor = colors.HexColor('#94a3b8') # Gray
            bc.bars[2].fillColor = colors.HexColor('#ef4444') # Red
            bc.valueAxis.valueMin = 0
            d.add(bc)
            elements.append(d)
        
        elements.append(Spacer(1, 12))
        
        elements.append(Paragraph("3. Emotional Landscape", h2_style))
        
        emotions_list = report_data.get("emotions", [])
        if emotions_list:
            # Add Pie Chart
            d2 = Drawing(400, 200)
            pie = Pie()
            pie.x = 100
            pie.y = 20
            pie.width = 150
            pie.height = 150
            pie.data = [em.get('count', 0) for em in emotions_list[:6]] # Top 6
            pie.labels = [escape(str(em.get('emotion', 'unknown')).capitalize()) for em in emotions_list[:6]]
            
            # Simple color palette for pie
            pie_colors = [colors.HexColor('#3b82f6'), colors.HexColor('#22c55e'), colors.HexColor('#f59e0b'), 
                          colors.HexColor('#ef4444'), colors.HexColor('#8b5cf6'), colors.HexColor('#14b8a6')]
            for i in range(len(pie.data)):
                pie.slices[i].fillColor = pie_colors[i % len(pie_colors)]
                
            d2.add(pie)
            elements.append(d2)
            
        for em in emotions_list:
            emotion_name = escape(str(em.get("emotion", "unknown")).capitalize())
            elements.append(Paragraph(f"{emotion_name}: {em.get('count', 0)} texts", normal_style))
        elements.append(Spacer(1, 12))
        
        elements.append(Paragraph("4. Stress-Related Language", h2_style))
        stress = report_data.get("stress_signals", {})
        elements.append(Paragraph(f"Average Stress Level: {stress.get('average_score', 0):.2f}", normal_style))
        elements.append(Spacer(1, 12))
        
        elements.append(Paragraph("5. Key Insights", h2_style))
        for ins in report_data.get("insights", []):
            elements.append(Paragraph(f"- {escape(str(ins))}", normal_style))
        elements.append(Spacer(1, 12))
        
        if "ai_reflection" in report_data:
            elements.append(Paragraph("6. AI-Assisted Reflection", h2_style))
            elements.append(Paragraph(escape(str(report_data["ai_reflection"])), normal_style))
            elements.append(Spacer(1, 12))
            
        elements.append(Paragraph("Methodology & Limitations", h2_style))
        elements.append(Paragraph("This report is an analytical summary based on NLP algorithms (e.g., distilroberta-base). It is not a medical or psychiatric diagnosis. Stress signals indicate language patterns, not clinical stress.", normal_style))

        doc.build(elements)

    @staticmethod
    def create_report(db: Session, user: User, period: str, start_date_str: str = None, end_date_str: str = None, include_ai: bool = False, source: str = "all"):
        report_data, start_date, end_date = ReportService.generate_report_data(db, user, period, start_date_str, end_date_str, include_ai, source)
        
        report_record = Report(
            user_id=user.id,
            report_type=period,
            start_date=start_date,
            end_date=end_date,
            metadata_json=json.dumps(report_data)
        )
        db.add(report_record)
        db.flush()
        
        REPORT_STORAGE_DIR.mkdir(parents=True, exist_ok=True)
        file_path = str(REPORT_STORAGE_DIR / f"report_{report_record.id}.pdf")
        
        try:
            ReportService.generate_pdf(report_data, file_path)
            report_record.file_path = file_path
        except Exception:
            # If PDF fails, we still have the JSON export.
            logger.exception("PDF generation failed for report %s", report_record.id)
            report_record.file_path = None
            
        db.commit()
        return report_record
