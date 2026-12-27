"""Run: python backend/check_env.py"""
from importlib import import_module

missing = []
for name in ["fastapi", "uvicorn", "sqlalchemy", "pydantic", "dotenv",
             "sklearn", "pandas", "numpy", "joblib"]:
    try:
        import_module(name)
        print("OK     ", name)
    except ImportError:
        print("MISSING", name)
        missing.append(name)
raise SystemExit(1 if missing else 0)
