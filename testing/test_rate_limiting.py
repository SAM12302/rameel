#!/usr/bin/env python3
"""
Rate Limiting Test Script for SEAL API

This script tests rate limiting for various API endpoints:
1. Login endpoint rate limiting (10 attempts per 15 minutes)
2. Inference endpoint rate limiting (if implemented)
3. General API rate limiting

Usage:
    python test_rate_limiting.py [--endpoint <endpoint>] [--requests <num>] [--delay <seconds>]
"""

import requests
import time
import argparse
import json
from typing import Dict, List, Tuple
from datetime import datetime

# API Configuration
API_BASE_URL = "http://localhost:5000/api"
LOGIN_ENDPOINT = f"{API_BASE_URL}/login"
INFERENCE_ENDPOINT = f"{API_BASE_URL}/inference"
VERIFY_SESSION_ENDPOINT = f"{API_BASE_URL}/verify-session"

class RateLimitTester:
    def __init__(self, base_url: str = API_BASE_URL):
        self.base_url = base_url
        self.results = []
        
    def test_login_rate_limit(self, num_requests: int = 15, delay: float = 0.1) -> Dict:
        """Test login endpoint rate limiting (should limit at 10 attempts per 15 minutes)."""
        print(f"\n{'='*60}")
        print("Testing Login Rate Limiting")
        print(f"{'='*60}")
        print(f"Expected limit: 10 attempts per 15 minutes")
        print(f"Sending {num_requests} requests with {delay}s delay between requests...\n")
        
        results = {
            "endpoint": "login",
            "total_requests": num_requests,
            "successful": 0,
            "rate_limited": 0,
            "other_errors": 0,
            "responses": []
        }
        
        for i in range(1, num_requests + 1):
            try:
                response = requests.post(
                    LOGIN_ENDPOINT,
                    json={
                        "username": f"test_user_{i}",
                        "password": "wrong_password"
                    },
                    timeout=5
                )
                
                status = response.status_code
                timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
                
                if status == 200:
                    results["successful"] += 1
                    status_text = "SUCCESS"
                elif status == 429:
                    results["rate_limited"] += 1
                    status_text = "RATE LIMITED"
                elif status == 401:
                    status_text = "UNAUTHORIZED (expected)"
                elif status == 400:
                    status_text = "BAD REQUEST"
                else:
                    results["other_errors"] += 1
                    status_text = f"ERROR {status}"
                
                result_entry = {
                    "request": i,
                    "timestamp": timestamp,
                    "status_code": status,
                    "status": status_text,
                    "response": response.text[:100] if response.text else ""
                }
                results["responses"].append(result_entry)
                
                print(f"Request {i:2d}: {status_text:20s} | Status: {status:3d} | Time: {timestamp}")
                
                if delay > 0:
                    time.sleep(delay)
                    
            except requests.exceptions.RequestException as e:
                results["other_errors"] += 1
                print(f"Request {i:2d}: EXCEPTION | Error: {str(e)[:50]}")
                results["responses"].append({
                    "request": i,
                    "timestamp": datetime.now().strftime("%H:%M:%S.%f")[:-3],
                    "status_code": 0,
                    "status": "EXCEPTION",
                    "response": str(e)
                })
        
        return results
    
    def test_inference_rate_limit(self, num_requests: int = 20, delay: float = 0.1, 
                                   session_token: str = None) -> Dict:
        """Test inference endpoint rate limiting."""
        print(f"\n{'='*60}")
        print("Testing Inference Endpoint Rate Limiting")
        print(f"{'='*60}")
        print(f"Sending {num_requests} requests with {delay}s delay between requests...\n")
        
        results = {
            "endpoint": "inference",
            "total_requests": num_requests,
            "successful": 0,
            "rate_limited": 0,
            "unauthorized": 0,
            "other_errors": 0,
            "responses": []
        }
        
        headers = {}
        if session_token:
            headers["Cookie"] = f"session_token={session_token}"
        
        for i in range(1, num_requests + 1):
            try:
                response = requests.post(
                    INFERENCE_ENDPOINT,
                    json={
                        "visit_reason": f"test visit reason {i}",
                        "model": "base"
                    },
                    headers=headers,
                    timeout=30
                )
                
                status = response.status_code
                timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
                
                if status == 200:
                    results["successful"] += 1
                    status_text = "SUCCESS"
                elif status == 429:
                    results["rate_limited"] += 1
                    status_text = "RATE LIMITED"
                elif status == 401:
                    results["unauthorized"] += 1
                    status_text = "UNAUTHORIZED"
                elif status == 400:
                    status_text = "BAD REQUEST"
                else:
                    results["other_errors"] += 1
                    status_text = f"ERROR {status}"
                
                result_entry = {
                    "request": i,
                    "timestamp": timestamp,
                    "status_code": status,
                    "status": status_text,
                    "response": response.text[:100] if response.text else ""
                }
                results["responses"].append(result_entry)
                
                print(f"Request {i:2d}: {status_text:20s} | Status: {status:3d} | Time: {timestamp}")
                
                if delay > 0:
                    time.sleep(delay)
                    
            except requests.exceptions.RequestException as e:
                results["other_errors"] += 1
                print(f"Request {i:2d}: EXCEPTION | Error: {str(e)[:50]}")
                results["responses"].append({
                    "request": i,
                    "timestamp": datetime.now().strftime("%H:%M:%S.%f")[:-3],
                    "status_code": 0,
                    "status": "EXCEPTION",
                    "response": str(e)
                })
        
        return results
    
    def test_concurrent_requests(self, endpoint: str, num_requests: int = 20, 
                                  concurrent: int = 5) -> Dict:
        """Test rate limiting with concurrent requests."""
        import concurrent.futures
        
        print(f"\n{'='*60}")
        print(f"Testing Concurrent Requests: {endpoint}")
        print(f"{'='*60}")
        print(f"Sending {num_requests} requests with {concurrent} concurrent workers...\n")
        
        results = {
            "endpoint": endpoint,
            "total_requests": num_requests,
            "concurrent": concurrent,
            "successful": 0,
            "rate_limited": 0,
            "other_errors": 0,
            "responses": []
        }
        
        def make_request(request_num: int) -> Dict:
            try:
                if endpoint == "login":
                    response = requests.post(
                        LOGIN_ENDPOINT,
                        json={
                            "username": f"test_user_{request_num}",
                            "password": "wrong_password"
                        },
                        timeout=5
                    )
                elif endpoint == "inference":
                    response = requests.post(
                        INFERENCE_ENDPOINT,
                        json={
                            "visit_reason": f"test visit reason {request_num}",
                            "model": "base"
                        },
                        timeout=30
                    )
                else:
                    return {"error": "Unknown endpoint"}
                
                status = response.status_code
                timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
                
                return {
                    "request": request_num,
                    "timestamp": timestamp,
                    "status_code": status,
                    "status": "RATE LIMITED" if status == 429 else ("SUCCESS" if status == 200 else f"ERROR {status}"),
                    "response": response.text[:100] if response.text else ""
                }
            except Exception as e:
                return {
                    "request": request_num,
                    "timestamp": datetime.now().strftime("%H:%M:%S.%f")[:-3],
                    "status_code": 0,
                    "status": "EXCEPTION",
                    "response": str(e)
                }
        
        with concurrent.futures.ThreadPoolExecutor(max_workers=concurrent) as executor:
            futures = [executor.submit(make_request, i) for i in range(1, num_requests + 1)]
            
            for i, future in enumerate(concurrent.futures.as_completed(futures), 1):
                result = future.result()
                results["responses"].append(result)
                
                if result["status_code"] == 200:
                    results["successful"] += 1
                elif result["status_code"] == 429:
                    results["rate_limited"] += 1
                else:
                    results["other_errors"] += 1
                
                print(f"Request {result['request']:2d}: {result['status']:20s} | Status: {result['status_code']:3d} | Time: {result['timestamp']}")
        
        return results
    
    def print_summary(self, results: Dict):
        """Print summary of test results."""
        print(f"\n{'='*60}")
        print("Test Summary")
        print(f"{'='*60}")
        print(f"Endpoint: {results['endpoint']}")
        print(f"Total Requests: {results['total_requests']}")
        print(f"Successful: {results['successful']}")
        print(f"Rate Limited (429): {results.get('rate_limited', 0)}")
        if 'unauthorized' in results:
            print(f"Unauthorized (401): {results['unauthorized']}")
        print(f"Other Errors: {results['other_errors']}")
        print(f"{'='*60}\n")
        
        # Check if rate limiting is working
        if results.get('rate_limited', 0) > 0:
            print("✅ Rate limiting is ACTIVE - Some requests were rate limited")
        else:
            print("⚠️  Rate limiting may NOT be active - No 429 responses received")
            print("   (This could be normal if limit hasn't been reached)")

def main():
    parser = argparse.ArgumentParser(description="Test rate limiting for SEAL API")
    parser.add_argument("--endpoint", choices=["login", "inference", "both"], 
                        default="both", help="Endpoint to test")
    parser.add_argument("--requests", type=int, default=15, 
                        help="Number of requests to send")
    parser.add_argument("--delay", type=float, default=0.1, 
                        help="Delay between requests in seconds")
    parser.add_argument("--concurrent", type=int, default=0,
                        help="Number of concurrent requests (0 = sequential)")
    parser.add_argument("--session-token", type=str, default=None,
                        help="Session token for authenticated endpoints")
    
    args = parser.parse_args()
    
    tester = RateLimitTester()
    
    if args.endpoint in ["login", "both"]:
        if args.concurrent > 0:
            results = tester.test_concurrent_requests("login", args.requests, args.concurrent)
        else:
            results = tester.test_login_rate_limit(args.requests, args.delay)
        tester.print_summary(results)
        tester.results.append(results)
    
    if args.endpoint in ["inference", "both"]:
        if args.concurrent > 0:
            results = tester.test_concurrent_requests("inference", args.requests, args.concurrent)
        else:
            results = tester.test_inference_rate_limit(args.requests, args.delay, args.session_token)
        tester.print_summary(results)
        tester.results.append(results)
    
    # Save results to file
    output_file = f"rate_limit_test_results_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
    with open(output_file, 'w') as f:
        json.dump(tester.results, f, indent=2)
    print(f"\nResults saved to: {output_file}")

if __name__ == "__main__":
    main()

