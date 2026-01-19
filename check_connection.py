import requests
import sys

url = "http://192.168.1.2:8080/status.json" # IP Webcam status page

try:
    print(f"Attempting to connect to {url}...")
    response = requests.get(url, timeout=5)
    print(f"Success! Status Code: {response.status_code}")
    print(f"Response: {response.text[:100]}...")
except Exception as e:
    print(f"Failed to connect: {e}")
    sys.exit(1)
