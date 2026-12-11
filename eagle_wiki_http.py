"""Shared bounded retry policy for knowledge ingestion."""
import time
import urllib.request
from urllib.error import HTTPError
from email.utils import parsedate_to_datetime

def open_wiki(req, timeout=20, *, opener=urllib.request.urlopen, sleep=time.sleep):
    for attempt in range(3):
        try:
            return opener(req, timeout=timeout)
        except HTTPError as exc:
            if exc.code not in (429,503) or attempt==2:
                raise
            delay = 60 * (2 ** attempt)
            raw = exc.headers.get("Retry-After") if exc.headers else None
            if raw:
                try:
                    seconds = int(raw)
                except ValueError:
                    try:
                        seconds = parsedate_to_datetime(raw).timestamp()-time.time()
                    except (ValueError,TypeError,OverflowError):
                        seconds = delay
                delay = max(delay,seconds)
            if delay > 300:
                raise
            exc.close()
            print(f"Wikipedia rate limit: waiting {delay:.0f}s",flush=True)
            sleep(delay)
