import json
import requests

def test_pipeline():
    url = "http://localhost:8000/predict"
    
    # A technical day-to-day hybrid prompt to trigger both tools
    payload = {
        "query": "How to resolve 'concurrent map read and map write' panic in Go, and what are the best practices from the official Go blog?"
    }
    
    print("🚀 Sending complex multi-tool query to server...")
    try:
        response = requests.post(url, json=payload, timeout=90)
        response.raise_for_status()
        print("\n✨ --- Final Combined Response --- ✨\n")
        print(response.json().get("output"))
    except Exception as e:
        print(f"❌ Failed to reach server. Ensure server.py is running on port 8000. Error: {e}")

if __name__ == "__main__":
    test_pipeline()
