# Rate Limiting Testing Guide

## Overview

Your API has rate limiting implemented for:
- **Login endpoint**: 10 attempts per 15 minutes per IP/username
- **Account lockout**: 5 failed attempts = 30 minute lockout

## Quick Test

### Simple Test (Login Rate Limiting)
```bash
cd frontend/testing
python quick_rate_test.py
```

This will send 15 login requests and show which ones get rate limited.

### Comprehensive Test

```bash
cd frontend/testing
python test_rate_limiting.py --endpoint login --requests 15
```

### Test Options

```bash
# From frontend/testing directory:
cd frontend/testing

# Test login endpoint with 20 requests
python test_rate_limiting.py --endpoint login --requests 20 --delay 0.1

# Test inference endpoint (requires session token)
python test_rate_limiting.py --endpoint inference --requests 20 --session-token YOUR_TOKEN

# Test both endpoints
python test_rate_limiting.py --endpoint both --requests 15

# Test with concurrent requests (simulates multiple users)
python test_rate_limiting.py --endpoint login --requests 20 --concurrent 5
```

## Manual Testing with curl

### Test Login Rate Limiting
```bash
# Send multiple login requests
for i in {1..15}; do
  echo "Request $i:"
  curl -X POST http://localhost:5000/api/login \
    -H "Content-Type: application/json" \
    -d '{"username":"test_user","password":"wrong"}' \
    -w "\nStatus: %{http_code}\n\n"
  sleep 0.1
done
```

### Test with Different IPs (if using IP-based limiting)
```bash
# Use different IP addresses via X-Forwarded-For header
for i in {1..15}; do
  curl -X POST http://localhost:5000/api/login \
    -H "Content-Type: application/json" \
    -H "X-Forwarded-For: 192.168.1.$i" \
    -d '{"username":"test_user","password":"wrong"}' \
    -w "\nStatus: %{http_code}\n\n"
done
```

## Expected Behavior

### Login Endpoint
- **First 10 requests**: Should return 401 (Unauthorized) - normal failed login
- **Requests 11+**: Should return 429 (Too Many Requests) - rate limited
- **After 15 minutes**: Rate limit resets, can try again

### Account Lockout
- **5 failed attempts**: Account locked for 30 minutes
- **During lockout**: All login attempts return 401 with "Account locked" message

## Checking Rate Limit Status

You can check the database to see login attempts:

```bash
sqlite3 frontend/seal.db "SELECT * FROM login_attempts ORDER BY timestamp DESC LIMIT 20;"
```

## Testing Different Scenarios

### 1. Test IP-based Rate Limiting
```bash
cd frontend/testing
# Simulate requests from different IPs
python test_rate_limiting.py --endpoint login --requests 5
# Then change your IP (or use proxy) and test again
```

### 2. Test Username-based Rate Limiting
```bash
# Test with same username, different IPs
for i in {1..15}; do
  curl -X POST http://localhost:5000/api/login \
    -H "Content-Type: application/json" \
    -d "{\"username\":\"same_user\",\"password\":\"wrong$i\"}" \
    -w "\nStatus: %{http_code}\n\n"
done
```

### 3. Test Rate Limit Reset
```bash
cd frontend/testing
# Send 15 requests (should hit limit)
python test_rate_limiting.py --endpoint login --requests 15

# Wait 15 minutes, then test again
# Rate limit should be reset
python test_rate_limiting.py --endpoint login --requests 5
```

## Interpreting Results

### ✅ Rate Limiting Working
- You see HTTP 429 responses after the limit is reached
- Response includes rate limit information
- Requests resume after the time window expires

### ❌ Rate Limiting Not Working
- All requests return same status (usually 401)
- No 429 responses
- No time-based blocking

## Current Rate Limit Configuration

Located in `auth_utils_async.py`:
- `RATE_LIMIT_ATTEMPTS = 10` (attempts allowed)
- `RATE_LIMIT_WINDOW_MINUTES = 15` (time window)
- `MAX_LOGIN_ATTEMPTS = 5` (lockout threshold)
- `LOCKOUT_DURATION_MINUTES = 30` (lockout duration)

## Troubleshooting

1. **No rate limiting detected?**
   - Check if rate limiting is actually implemented for the endpoint
   - Verify database is recording login attempts
   - Check server logs for rate limit checks

2. **Rate limiting too strict?**
   - Adjust `RATE_LIMIT_ATTEMPTS` in `auth_utils_async.py`
   - Adjust `RATE_LIMIT_WINDOW_MINUTES` for time window

3. **Rate limiting not resetting?**
   - Check database cleanup jobs
   - Verify time window calculation
   - Check if old attempts are being deleted

## Advanced Testing

### Load Testing with Apache Bench (ab)
```bash
# Install apache2-utils first
sudo apt-get install apache2-utils

# Test login endpoint
ab -n 100 -c 10 -p login.json -T application/json http://localhost:5000/api/login
```

### Load Testing with wrk
```bash
# Install wrk first
# Test with 100 connections, 10 threads, 30 seconds
wrk -t10 -c100 -d30s -s login.lua http://localhost:5000/api/login
```

## Notes

- Rate limiting is currently only implemented for login endpoint
- Inference endpoints may not have rate limiting yet
- Rate limits are per IP/username combination
- Database tracks all login attempts for rate limiting
- Test results JSON files are saved in the `frontend/testing/` directory
- All scripts should be run from the `frontend/testing/` directory

