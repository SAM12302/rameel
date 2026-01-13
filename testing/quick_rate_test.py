#!/usr/bin/env python3
"""
Quick Rate Limiting Test - Simple version for quick testing
"""
import requests
import time

API_URL = "http://localhost:5000/api/login"

print("Testing Login Rate Limiting...")
print("Expected: 10 attempts per 15 minutes")
print("Sending 15 requests...\n")

for i in range(1, 16):
    response = requests.post(
        API_URL,
        json={"username": f"test_{i}", "password": "wrong"},
        timeout=5
    )
    status = response.status_code
    status_text = "RATE LIMITED" if status == 429 else ("SUCCESS" if status == 200 else f"ERROR {status}")
    print(f"Request {i:2d}: {status_text:15s} | Status: {status}")
    time.sleep(0.1)

print("\nDone! Check if requests 11-15 are rate limited (429).")

