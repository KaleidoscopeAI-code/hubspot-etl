# Rate Limiting Improvements for HubSpot ETL

## Problem Solved
The original script was hitting HubSpot's rate limit of 15 requests per second, causing HTTP 429 errors and preventing successful data extraction.

## What Was Fixed

### 1. **Proper Rate Limiting**
- Added a `RateLimiter` class that enforces the 15 requests/second limit
- Thread-safe implementation using locks
- Automatic waiting between requests to respect limits

### 2. **Optimized Configuration**
- Reduced `max_workers` from 5 to 2 to avoid overwhelming the API
- Removed manual `rate_limit_delay` in favor of automatic rate limiting
- Added command-line option to configure rate limits

### 3. **Better Error Handling**
- Retry logic with exponential backoff for rate limit errors
- Progress logging every 100 contacts
- Estimated processing time calculation

## How to Use

### Basic Usage (15 requests/second - HubSpot's limit)
```bash
python hubspot_loader.py --token 'your_token_here'
```

### Conservative Usage (10 requests/second - safety margin)
```bash
python hubspot_loader.py --token 'your_token_here' --rate-limit 10
```

### Very Conservative (5 requests/second - if still getting errors)
```bash
python hubspot_loader.py --token 'your_token_here' --rate-limit 5
```

### Custom Parallel Processing
```bash
python hubspot_loader.py --token 'your_token_here' --max-workers 1 --rate-limit 8
```

## Expected Results

### Before (with rate limiting issues):
- Many HTTP 429 errors
- Failed history extraction
- Only current values extracted (no history)
- Processing time: Unpredictable due to errors

### After (with proper rate limiting):
- No rate limit errors
- Successful history extraction
- Both current values AND history extracted
- Processing time: Predictable based on rate limit

## Processing Time Estimates

Based on 1,051 contacts (from your last run):

- **15 requests/second**: ~1.2 minutes
- **10 requests/second**: ~1.8 minutes  
- **5 requests/second**: ~3.5 minutes
- **1 request/second**: ~17.5 minutes

## Testing the Rate Limiter

Run the test script to verify rate limiting is working:
```bash
python test_rate_limiting.py
```

## Monitoring Progress

The script now shows:
- Estimated processing time before starting
- Progress updates every 100 contacts
- Real-time API call rate
- Final statistics with actual vs expected performance

## Troubleshooting

### Still getting rate limit errors?
1. Reduce the `--rate-limit` value
2. Reduce `--max-workers` to 1
3. Check if HubSpot has changed their limits

### Processing too slow?
1. Increase `--rate-limit` (but stay under 15)
2. Increase `--max-workers` (but keep total requests/second under limit)

### Memory issues?
1. Reduce `--chunk-size` from 1000 to 500 or 250
2. Reduce `--max-workers` to 1

## Next Steps

1. **Test with a small batch first**:
   ```bash
   python hubspot_loader.py --token 'your_token' --batch-size 50 --rate-limit 10
   ```

2. **Run the full extraction**:
   ```bash
   python hubspot_loader.py --token 'your_token' --rate-limit 12
   ```

3. **Monitor the logs** for progress and any remaining issues

The script should now successfully extract user status history without rate limiting errors! 