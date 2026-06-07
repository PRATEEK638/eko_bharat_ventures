"""
Configuration module for Eko Claws.

Supports AI providers:
  - openrouter (default) — free models, no credit card
  - gemini               — requires AIza API key
  - groq                 — free tier

Set AI_PROVIDER in .env to select.
"""

import os
import sys
from pathlib import Path
from dotenv import load_dotenv

load_dotenv(override=True)


def _clean_key(raw: str) -> str:
    """Strip whitespace and surrounding straight or curly quotes."""
    k = raw.strip()
    quote_chars = "\"'\u201c\u201d\u2018\u2019"
    while k and k[0] in quote_chars:
        k = k[1:]
    while k and k[-1] in quote_chars:
        k = k[:-1]
    return k.strip()


# --- Provider selection ---
AI_PROVIDER = os.getenv("AI_PROVIDER", "openrouter").strip().lower()

# --- OpenRouter settings ---
OPENROUTER_API_KEY = _clean_key(os.getenv("OPENROUTER_API_KEY", ""))
OPENROUTER_MODEL = os.getenv("OPENROUTER_MODEL", "nvidia/nemotron-3-ultra-550b-a55b:free").strip()
OPENROUTER_API_URL = "https://openrouter.ai/api/v1/chat/completions"

# --- Gemini settings ---
GEMINI_API_KEY = _clean_key(os.getenv("GEMINI_API_KEY", ""))
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.5-flash").strip()

# --- Groq settings ---
GROQ_API_KEY = _clean_key(os.getenv("GROQ_API_KEY", ""))
GROQ_MODEL = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile").strip()
GROQ_API_URL = "https://api.groq.com/openai/v1/chat/completions"

# --- Output ---
OUTPUT_DIR = Path(os.getenv("OUTPUT_DIR", "./outputs").strip())
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


def get_gemini_model():
    """Return a configured Gemini GenerativeModel instance."""
    if not GEMINI_API_KEY or GEMINI_API_KEY == "your_gemini_api_key_here":
        print(
            "\n[FATAL] GEMINI_API_KEY is not set.\n"
            "  Tip: use OpenRouter instead (free, no credit card):\n"
            "    AI_PROVIDER=openrouter\n"
            "    OPENROUTER_API_KEY=sk-or-v1-...\n"
        )
        sys.exit(1)
    if GEMINI_API_KEY.startswith("AQ."):
        print(
            "\n[FATAL] Your GEMINI_API_KEY starts with 'AQ.' — not usable.\n"
            "  Switch to OpenRouter: set AI_PROVIDER=openrouter in .env\n"
        )
        sys.exit(1)
    import google.generativeai as genai
    genai.configure(api_key=GEMINI_API_KEY)
    return genai.GenerativeModel(GEMINI_MODEL)


def validate_openrouter_key():
    """Check OPENROUTER_API_KEY is present."""
    if not OPENROUTER_API_KEY or OPENROUTER_API_KEY == "your_openrouter_api_key_here":
        print(
            "\n[FATAL] OPENROUTER_API_KEY is not set.\n"
            "  1. Sign up free at https://openrouter.ai (no credit card)\n"
            "  2. Go to Keys > Create Key\n"
            "  3. Paste the key (starts with sk-or-v1-) into .env\n"
        )
        sys.exit(1)


def validate_groq_key():
    """Check GROQ_API_KEY is present."""
    if not GROQ_API_KEY or GROQ_API_KEY == "your_groq_api_key_here":
        print(
            "\n[FATAL] GROQ_API_KEY is not set.\n"
            "  1. Sign up free at https://console.groq.com\n"
            "  2. Go to API Keys > Create\n"
            "  3. Paste the key (starts with gsk_) into .env\n"
        )
        sys.exit(1)
