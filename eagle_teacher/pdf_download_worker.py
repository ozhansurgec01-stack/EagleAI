"""PDF download worker."""

import json
import sys

from .pdf_provider import fetch_pdf


def main():
    url = sys.stdin.read(301)
    result = fetch_pdf(url)
    print(json.dumps(result, ensure_ascii=False))


if __name__ == "__main__":
    main()
