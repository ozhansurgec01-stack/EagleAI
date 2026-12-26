"""Bounded subprocess interface for PDF extraction."""

import json
import subprocess
import sys

from .pdf_reader import MAX_BYTES, MAX_TEXT


def extract_isolated(data):
    if not isinstance(data, bytes):
        return {"status": "invalid_document", "text": ""}

    if len(data) > MAX_BYTES:
        return {"status": "size_limit", "text": ""}

    try:
        process = subprocess.run(
            [sys.executable, "-m", "eagle_teacher.pdf_worker"],
            input=data,
            capture_output=True,
            timeout=8,
            check=False
        )

        if process.returncode != 0:
            return {"status": "worker_failed", "text": ""}

        result = json.loads(process.stdout)

        if not isinstance(result, dict):
            raise ValueError("Invalid worker response")

        text = result.get("text", "")

        if not isinstance(text, str) or len(text) > MAX_TEXT:
            raise ValueError("Invalid worker text")

        return result

    except subprocess.TimeoutExpired:
        return {"status": "timeout", "text": ""}

    except Exception:
        return {"status": "worker_error", "text": ""}
