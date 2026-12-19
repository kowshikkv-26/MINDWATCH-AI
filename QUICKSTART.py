#!/usr/bin/env python3
"""Short setup guide for the current MINDWATCH AI project."""

from pathlib import Path

ROOT = Path(__file__).resolve().parent


def main():
    print("MINDWATCH AI - QUICK START")
    print("=" * 60)
    print("1. Install dependencies:")
    print("   python -m pip install -r requirements.txt")
    print("\n2. Configure the application:")
    print("   Copy .env.example to .env")
    print("   Set a long random SECRET_KEY and optional social API keys.")
    print("\n3. Prepare the web database:")
    print("   cd web_app\\backend")
    print("   python -m alembic upgrade head")
    print("\n4. Start the web application (two terminals):")
    print("   Terminal 1: python -m uvicorn main:app --host 127.0.0.1 --port 8000")
    print("   Terminal 2: cd web_app\\frontend && python -m http.server 8080")
    print("   Open http://127.0.0.1:8080")
    print("\n5. Optional Streamlit interface:")
    print("   streamlit run app\\main.py")
    print("\n6. Verify the backend:")
    print("   python -m pytest -q")
    print("\nModel files are downloaded/cached automatically on first analysis.")
    print("See README.md for deployment, privacy, and optional integrations.")


if __name__ == "__main__":
    main()
