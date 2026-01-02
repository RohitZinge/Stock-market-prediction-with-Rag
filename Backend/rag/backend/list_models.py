"""
List available Google GenAI models for the configured `GOOGLE_API_KEY`.

Usage:
    python list_models.py

This script will first try to use the `google.generativeai` Python client.
If that is not available or doesn't expose a list API, it will fall back to
calling the REST ListModels endpoint.
"""

import json
import sys
from typing import Any

try:
    # Local config file in the repo
    from config import GOOGLE_API_KEY
except Exception:
    GOOGLE_API_KEY = None


def print_models(obj: Any) -> None:
    try:
        print(json.dumps(obj, indent=2, ensure_ascii=False))
    except Exception:
        print(obj)


def list_with_client(api_key: str):
    try:
        import google.generativeai as genai

        # configure (some versions use `configure`, others accept direct env)
        if hasattr(genai, "configure"):
            genai.configure(api_key=api_key)

        # Try common method names
        if hasattr(genai, "list_models"):
            return genai.list_models()

        if hasattr(genai, "models") and hasattr(genai.models, "list"):
            return genai.models.list()

        # If client doesn't provide an obvious method, raise to fallback
        raise RuntimeError("google.generativeai client doesn't expose list_models API")

    except Exception as e:
        raise


def list_with_rest(api_key: str):
    import requests

    url = "https://generativelanguage.googleapis.com/v1beta/models"
    params = {"key": api_key}
    resp = requests.get(url, params=params, timeout=15)
    resp.raise_for_status()
    return resp.json()


def main():
    if not GOOGLE_API_KEY or "paste" in (GOOGLE_API_KEY or "").lower():
        print("GOOGLE_API_KEY is not set in config.py. Please set it and try again.")
        sys.exit(1)

    print("Listing models for provided GOOGLE_API_KEY...")

    # Try client first
    try:
        models = list_with_client(GOOGLE_API_KEY)
        print("Obtained models via google.generativeai client:")
        print_models(models)
        return
    except Exception as e:
        print(f"Client method failed: {e}")

    # Fallback to REST
    try:
        models = list_with_rest(GOOGLE_API_KEY)
        print("Obtained models via REST ListModels endpoint:")
        print_models(models)
        return
    except Exception as e:
        print(f"REST ListModels call failed: {e}")
        print("Could not list models. Verify your API key and network connectivity.")
        sys.exit(2)


if __name__ == "__main__":
    main()
