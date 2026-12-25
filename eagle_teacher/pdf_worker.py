"""Resource-limited PDF extraction worker."""

import json
import sys
import resource

from .pdf_reader import extract_pdf, MAX_BYTES


def main():
    try:
        baseline = None

        with open("/proc/self/status") as f:
            for line in f:
                if line.startswith("VmSize:"):
                    baseline = int(line.split()[1]) * 1024
                    break

        if baseline is None or baseline <= 0:
            raise ValueError("Memory baseline unavailable")

        memory = baseline + 384 * 1024 * 1024

        _, hard = resource.getrlimit(resource.RLIMIT_AS)
        if hard != resource.RLIM_INFINITY:
            memory = min(memory, hard)

        resource.setrlimit(
            resource.RLIMIT_AS, (memory, memory)
        )
        resource.setrlimit(
            resource.RLIMIT_CPU, (4, 5)
        )
    except (OSError, ValueError, AttributeError, OverflowError):
        print(json.dumps({
            "status": "isolation_unavailable",
            "text": ""
        }))
        return

    data = sys.stdin.buffer.read(MAX_BYTES + 1)
    result = extract_pdf(data)
    print(json.dumps(result, ensure_ascii=False))


if __name__ == "__main__":
    main()
