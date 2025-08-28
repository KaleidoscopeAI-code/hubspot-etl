#!/usr/bin/env python3
"""
Test script to verify rate limiting is working correctly
"""

import time
from hubspot_loader import RateLimiter

def test_rate_limiter():
    """Test the rate limiter with different configurations"""
    
    print("🧪 Testing Rate Limiter...")
    
    # Test 1: 15 requests per second (HubSpot's limit)
    print("\n1️⃣ Testing 15 requests per second limit...")
    limiter = RateLimiter(max_requests_per_second=15)
    
    start_time = time.time()
    for i in range(20):
        limiter.wait_if_needed()
        if i % 5 == 0:
            print(f"   Request {i+1}")
    
    elapsed = time.time() - start_time
    print(f"   ✅ 20 requests completed in {elapsed:.2f}s")
    print(f"   Expected: ~1.33s, Actual: {elapsed:.2f}s")
    
    # Test 2: 5 requests per second (more conservative)
    print("\n2️⃣ Testing 5 requests per second limit...")
    limiter = RateLimiter(max_requests_per_second=5)
    
    start_time = time.time()
    for i in range(10):
        limiter.wait_if_needed()
        if i % 2 == 0:
            print(f"   Request {i+1}")
    
    elapsed = time.time() - start_time
    print(f"   ✅ 10 requests completed in {elapsed:.2f}s")
    print(f"   Expected: ~2.0s, Actual: {elapsed:.2f}s")
    
    # Test 3: 1 request per second (very conservative)
    print("\n3️⃣ Testing 1 request per second limit...")
    limiter = RateLimiter(max_requests_per_second=1)
    
    start_time = time.time()
    for i in range(5):
        limiter.wait_if_needed()
        print(f"   Request {i+1}")
    
    elapsed = time.time() - start_time
    print(f"   ✅ 5 requests completed in {elapsed:.2f}s")
    print(f"   Expected: ~4.0s, Actual: {elapsed:.2f}s")
    
    print("\n🎯 Rate limiter test complete!")
    print("\nRecommendations:")
    print("- Use 15 requests/second for maximum speed (HubSpot's limit)")
    print("- Use 10-12 requests/second for safety margin")
    print("- Use 5-8 requests/second if you're getting rate limit errors")

if __name__ == "__main__":
    test_rate_limiter() 