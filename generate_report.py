import os
from fpdf import FPDF

class PDF(FPDF):
    def header(self):
        self.set_font("helvetica", "B", 15)
        self.set_text_color(41, 128, 185)
        self.cell(0, 10, "Multimodal Emotion Analysis Project Report", border=False, align="C")
        self.ln(15)

    def footer(self):
        self.set_y(-15)
        self.set_font("helvetica", "I", 8)
        self.set_text_color(128, 128, 128)
        self.cell(0, 10, f"Page {self.page_no()}", align="C")

    def chapter_title(self, title):
        self.set_font("helvetica", "B", 14)
        self.set_text_color(44, 62, 80)
        self.cell(0, 10, title, border=False, align="L", fill=False)
        self.ln(10)

    def chapter_body(self, text):
        self.set_font("helvetica", "", 11)
        self.set_text_color(51, 51, 51)
        self.multi_cell(0, 7, text)
        self.ln(5)

def create_report():
    pdf = PDF()
    pdf.add_page()
    
    # Overview
    pdf.chapter_title("1. Project Overview")
    pdf.chapter_body(
        "This project is a comprehensive Multimodal Emotion Analysis platform designed to evaluate human emotion "
        "across various mediums: Text, Audio, Images/Video, and Social Media streams. "
        "The application provides a unified dashboard where users can input disparate data types and receive "
        "standardized emotional insights (Happy, Sad, Angry, Fear, Surprise, Disgust, Neutral)."
    )

    # Tech Stack
    pdf.chapter_title("2. Technology Stack")
    pdf.chapter_body(
        "FRONTEND:\n"
        "- Framework: Streamlit (Python-based web framework)\n"
        "- Styling: Responsive token-based CSS with authenticated dashboard views.\n"
        "- Visualizations: Chart.js in the web SPA and Plotly in Streamlit.\n\n"
        "BACKEND:\n"
        "- Language: Python 3\n"
        "- Application Logic: Modular service-oriented architecture (Services, Utils, Views).\n"
        "- API Integrations: YouTube Data API, Reddit API (PRAW), Tweepy (Twitter API).\n\n"
        "DATABASE / STATE MANAGEMENT:\n"
        "- Core Storage: Streamlit Session State & Pandas DataFrames.\n"
        "- Rationale: Since the application processes real-time analysis, session states combined with in-memory "
        "DataFrames allow for ultra-fast manipulation and comparison without the latency overhead of a traditional SQL DB."
    )

    # Algorithms & Machine Learning
    pdf.chapter_title("3. Machine Learning Models & Algorithms")
    pdf.chapter_body(
        "TEXT & AUDIO ANALYSIS (NLP):\n"
        "- Model: j-hartmann/emotion-english-distilroberta-base\n"
        "- Architecture: DistilRoBERTa (Transformer-based LLM).\n"
        "- Mechanism: Text (or transcribed audio using SpeechRecognition) is tokenized and passed through "
        "the transformer network, outputting probability scores across 7 emotions.\n\n"
        "IMAGE & VIDEO ANALYSIS (Computer Vision):\n"
        "- Framework: DeepFace with the PyTorch backend\n"
        "- Face Detection Algorithm: YuNet (lightweight ONNX detector) for uploaded images and camera captures.\n"
        "- Emotion Extraction Model: DeepFace's pretrained facial emotion model."
    )

    # Features
    pdf.chapter_title("4. Application Features")
    pdf.chapter_body(
        "1. Manual Text Analysis: Analyze paragraphs for emotional undertones. Includes batch processing.\n"
        "2. Audio Analysis: Upload MP3/WAV files. Extracts text via Google Speech Recognition and processes the transcript.\n"
        "3. Image Analysis: Upload photos or use webcam. Uses MTCNN to find faces and CNNs to extract expressions.\n"
        "4. Live Chat: Simulates a real-time stream of messages with instant emotional feedback.\n"
        "5. Social Media Integration: Scrapes YouTube comments, Reddit threads, and Twitter accounts to gauge "
        "public sentiment on specific topics.\n"
        "6. Comparison Tool: Allows users to contrast emotional baselines across different sessions."
    )

    # Pictorial Analysis
    pdf.chapter_title("5. Pictorial Analyses & Visualizations")
    pdf.chapter_body(
        "A major component of the project is translating raw numerical data from the ML models into digestible metrics:\n"
        "- Radar Charts: Used for overall emotional footprint mapping.\n"
        "- Time-Series Line Graphs: Tracks how emotions evolve throughout a video or chat stream.\n"
        "- Donut / Pie Charts: Highlights the dominant emotion percentage.\n"
        "All visual logic is encapsulated within the 'ChartBuilder' utility, using Plotly to render interactive HTML components."
    )

    # Output
    output_path = "Project_Report.pdf"
    pdf.output(output_path)
    print(f"Report generated at {output_path}")

if __name__ == "__main__":
    create_report()
