"""Time-bounded PDF download interface."""

import json
import subprocess
import sys
import os
import signal
import math

from .pdf_provider import pdf_group
from .pdf_reader import MAX_TEXT


def download_pdf(url, *, timeout=12):
    def fail(status):
        return {"status": status, "text": ""}

    if not pdf_group(url):
        return fail("policy_rejected")

    process = None

    try:
        timeout = float(timeout)

        if not math.isfinite(timeout) or timeout <= 0:
            return fail("budget_exhausted")

        timeout = min(12, timeout)

        process = subprocess.Popen(
            [sys.executable, "-m",
             "eagle_teacher.pdf_download_worker"],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            start_new_session=True
        )

        stdout, _ = process.communicate(
            input=url.encode(),
            timeout=timeout
        )

        if process.returncode != 0:
            return fail("worker_failed")

        result = json.loads(stdout)

        if not isinstance(result, dict):
            return fail("invalid_response")

        text = result.get("text", "")

        if not isinstance(text, str) or len(text) > MAX_TEXT:
            return fail("invalid_response")

        if result.get("status") == "read":
            source = result.get("source_url")
            if pdf_group(source) != pdf_group(url):
                return fail("policy_rejected")

        return result

    except subprocess.TimeoutExpired:
        return fail("timeout")

    except Exception:
        return fail("worker_error")

    finally:
        if process is not None and process.poll() is None:
            try:
                os.killpg(process.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            finally:
                process.communicate()
