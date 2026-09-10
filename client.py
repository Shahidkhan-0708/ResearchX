# client.py
import requests
import json
import argparse
import time
# replace this URL with your exposed URL from the API builder. The URL looks like this
SERVER_URL = 'http://127.0.0.1:8000'

def main():
    parser = argparse.ArgumentParser(description="Send a query to the LitServe server.")
    parser.add_argument("--query", type=str, required=True, help="The query text to send to the server.")
    args = parser.parse_args()
    payload = {
        "query": args.query
    }
    try:
        response = requests.post(f"{SERVER_URL}/predict", json=payload)
        response.raise_for_status()  # Raise an exception for bad status codes
        output_data = response.json().get('output', '')
        if isinstance(output_data, dict):
            result = output_data.get('raw', str(output_data))
        else:
            result = str(output_data)
        for token in result.split():
            print(token, end=" ", flush=True)
            time.sleep(0.02)
        print()
    except requests.exceptions.RequestException as e:
        print(f"Error sending request: {e}")

if __name__ == "__main__":
    main()