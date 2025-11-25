import uvicorn
import os
import sys

if __name__ == "__main__":
    # Add the current directory to sys.path to ensure 'app' module is found
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    
    print("🚀 Starting Polymarket Bot Backend...")
    uvicorn.run("app.main:app", host="127.0.0.1", port=8000, reload=True)
