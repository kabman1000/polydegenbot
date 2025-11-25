# Fix Summary: Build-TX Error Handling

## Issue
The `/api/build-tx` endpoint was returning a 500 Internal Server Error without showing the actual error details.

## Changes Made
1.  **Added Error Logging**: Added `traceback.print_exc()` to the exception handler in `/api/build-tx` so you can see the full error stack trace.
2.  **Fixed Import Organization**: Moved all imports to the top of `endpoints.py`:
    *   Added: `os`, `json`, `hmac`, `hashlib`, `base64`, `time`, `httpx`
    *   Removed duplicate imports from the middle of the file.

## Next Steps
1.  **Restart the backend**: `python run.py`
2.  **Try the bet again**: The error traceback will now show in the console.
3.  **Share the error**: If it still fails, send me the full traceback and I'll fix it.

## Likely Cause
The error is probably one of these:
*   Missing `token_id` (if the market doesn't have `clobTokenIds`)
*   Invalid EIP-712 structure in `build_order_tx`
*   Missing environment variable

The traceback will tell us exactly what's wrong.
