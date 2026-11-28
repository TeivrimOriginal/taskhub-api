"""Vercel serverless entry point for TaskHub API."""
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

# Demo defaults: the full stack needs managed PostgreSQL + Redis. These keep
# docs/root endpoints available on Vercel; set real values in Vercel project env.
os.environ.setdefault("ENVIRONMENT", "production")
os.environ.setdefault("SECRET_KEY", "d1f9c2a7e4b85d306fa1c9e72b4d8f6350a7cd91e4b2f8063d5a9c1e7b4f2036")
os.environ.setdefault("CACHE_ENABLED", "false")
os.environ.setdefault("RATE_LIMIT_ENABLED", "false")
os.environ.setdefault("CORS_ORIGINS", "*")
os.environ.setdefault("ALLOWED_HOSTS", "*")

from mangum import Mangum  # noqa: E402
from app.main import app  # noqa: E402

handler = Mangum(app)
