#!/usr/bin/env python3
"""
Diagnostic script — verifies your AI provider key and connection.

Usage:
    python check_key.py
"""

import os
import sys


def main():
    from dotenv import load_dotenv
    load_dotenv(override=True)

    provider = os.getenv("AI_PROVIDER", "openrouter").strip().lower()
    print(f"\n=== AI Provider Diagnostic ===")
    print(f"  Provider: {provider}\n")

    if provider == "openrouter":
        check_openrouter()
    elif provider == "groq":
        check_groq()
    else:
        check_gemini()


def check_openrouter():
    from config import OPENROUTER_API_KEY, OPENROUTER_MODEL, OPENROUTER_API_URL

    if not OPENROUTER_API_KEY or OPENROUTER_API_KEY == "your_openrouter_api_key_here":
        print("  [FAIL] OPENROUTER_API_KEY is not set.")
        print("  1. Sign up free at https://openrouter.ai")
        print("  2. Go to Keys > Create Key")
        print("  3. Paste the key (starts with sk-or-v1-) into .env\n")
        sys.exit(1)

    masked = f"{OPENROUTER_API_KEY[:10]}...{OPENROUTER_API_KEY[-4:]}"
    print(f"  Key:    {masked}")
    print(f"  Model:  {OPENROUTER_MODEL}")

    print("  Making a test API call...")
    try:
        import requests
        resp = requests.post(
            OPENROUTER_API_URL,
            headers={
                "Authorization": f"Bearer {OPENROUTER_API_KEY}",
                "Content-Type": "application/json",
            },
            json={
                "model": OPENROUTER_MODEL,
                "messages": [{"role": "user", "content": "Reply with the single word: OK"}],
                "max_tokens": 10,
            },
            timeout=30,
        )
        resp.raise_for_status()
        text = resp.json()["choices"][0]["message"]["content"].strip()
        print(f"  [OK] API responded: {text!r}")
        print(f"\n  Your key works! Run: python main.py research\n")
    except Exception as exc:
        print(f"  [FAIL] API call failed:\n    {exc}")
        if hasattr(exc, "response") and exc.response is not None:
            print(f"    Response: {exc.response.text[:300]}")
        print()
        sys.exit(1)


def check_groq():
    from config import GROQ_API_KEY, GROQ_MODEL, GROQ_API_URL

    if not GROQ_API_KEY or GROQ_API_KEY == "your_groq_api_key_here":
        print("  [FAIL] GROQ_API_KEY is not set.")
        print("  Get a free key at https://console.groq.com\n")
        sys.exit(1)

    masked = f"{GROQ_API_KEY[:6]}...{GROQ_API_KEY[-4:]}"
    print(f"  Key:    {masked}")
    print(f"  Model:  {GROQ_MODEL}")

    print("  Making a test API call...")
    try:
        import requests
        resp = requests.post(
            GROQ_API_URL,
            headers={
                "Authorization": f"Bearer {GROQ_API_KEY}",
                "Content-Type": "application/json",
            },
            json={
                "model": GROQ_MODEL,
                "messages": [{"role": "user", "content": "Reply with the single word: OK"}],
                "max_tokens": 10,
            },
            timeout=15,
        )
        resp.raise_for_status()
        text = resp.json()["choices"][0]["message"]["content"].strip()
        print(f"  [OK] API responded: {text!r}")
        print(f"\n  Your key works! Run: python main.py research\n")
    except Exception as exc:
        print(f"  [FAIL] API call failed:\n    {exc}\n")
        sys.exit(1)


def check_gemini():
    from config import GEMINI_API_KEY, GEMINI_MODEL

    if not GEMINI_API_KEY or GEMINI_API_KEY == "your_gemini_api_key_here":
        print("  [FAIL] GEMINI_API_KEY is not set.\n")
        sys.exit(1)

    if GEMINI_API_KEY.startswith("AQ."):
        print("  [FAIL] Key starts with 'AQ.' — not usable.")
        print("  Switch to OpenRouter: set AI_PROVIDER=openrouter in .env\n")
        sys.exit(1)

    masked = f"{GEMINI_API_KEY[:6]}...{GEMINI_API_KEY[-4:]}"
    print(f"  Key:    {masked}")
    print(f"  Model:  {GEMINI_MODEL}")

    print("  Making a test API call...")
    try:
        import google.generativeai as genai
        genai.configure(api_key=GEMINI_API_KEY)
        model = genai.GenerativeModel(GEMINI_MODEL)
        resp = model.generate_content("Reply with the single word: OK")
        print(f"  [OK] API responded: {resp.text.strip()[:40]!r}")
        print(f"\n  Your key works! Run: python main.py research\n")
    except Exception as exc:
        print(f"  [FAIL] API call failed:\n    {exc}\n")
        sys.exit(1)


if __name__ == "__main__":
    main()
