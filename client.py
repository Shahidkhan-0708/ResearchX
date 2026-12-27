import argparse
import os
import sys

import requests

SERVER_URL = os.getenv("RESEARCHX_URL", "http://127.0.0.1:8000").rstrip("/")
TIMEOUT_SECONDS = float(os.getenv("RESEARCHX_TIMEOUT", "120"))


def main():
    parser = argparse.ArgumentParser(description="Send a query to the ResearchX server.")
    parser.add_argument("--query", type=str, required=True, help="The query text to send to the server.")
    args = parser.parse_args()

    headers = {}
    if os.getenv("API_KEY"):
        headers["X-API-Key"] = os.environ["API_KEY"]

    try:
        response = requests.post(
            f"{SERVER_URL}/predict",
            json={"query": args.query},
            headers=headers,
            timeout=TIMEOUT_SECONDS,
        )
        response.raise_for_status()
        output_data = response.json().get("output", "")
        if isinstance(output_data, dict):
            result = output_data.get("raw", str(output_data))
        else:
            result = str(output_data)
        print(result)
    except requests.exceptions.Timeout:
        print(f"Request timed out after {TIMEOUT_SECONDS:.0f}s", file=sys.stderr)
        sys.exit(1)
    except requests.exceptions.RequestException as e:
        print(f"Error sending request: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
