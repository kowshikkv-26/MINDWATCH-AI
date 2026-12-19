"""Verify the current MINDWATCH AI installation and entry points."""

from importlib.util import find_spec
from pathlib import Path


ROOT = Path(__file__).resolve().parent


def check_files():
    required = [
        ("Web API", ROOT / "web_app/backend/main.py"),
        ("Web frontend", ROOT / "web_app/frontend/index.html"),
        ("Streamlit entry point", ROOT / "app/main.py"),
        ("Emotion analyzer", ROOT / "app/services/emotion_analyzer.py"),
        ("Requirements", ROOT / "requirements.txt"),
        ("Environment template", ROOT / ".env.example"),
    ]
    print("Project files")
    print("-" * 60)
    all_present = True
    for label, path in required:
        present = path.exists()
        print(f"{'OK' if present else 'MISSING':7} {label:24} {path.relative_to(ROOT)}")
        all_present &= present
    return all_present


def check_imports():
    packages = {
        "fastapi": "FastAPI",
        "uvicorn": "Uvicorn",
        "sqlalchemy": "SQLAlchemy",
        "streamlit": "Streamlit",
        "transformers": "Transformers",
        "torch": "PyTorch",
        "reportlab": "ReportLab",
        "deepface": "DeepFace",
    }
    print("\nPython dependencies")
    print("-" * 60)
    missing = []
    for module, label in packages.items():
        present = find_spec(module) is not None
        print(f"{'OK' if present else 'MISSING':7} {label}")
        if not present:
            missing.append(label)
    return missing


def main():
    files_ok = check_files()
    missing = check_imports()
    print("\nNext steps")
    print("-" * 60)
    print("1. pip install -r requirements.txt")
    print("2. Copy .env.example to .env and set SECRET_KEY")
    print("3. cd web_app\\backend && python -m alembic upgrade head")
    print("4. Start the API and frontend using README.md")
    print("5. Optionally run: streamlit run app\\main.py")
    if files_ok and not missing:
        print("\nSetup check passed.")
        return 0
    print("\nSetup is incomplete; resolve the missing items above.")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
