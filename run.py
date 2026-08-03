#!/usr/bin/env python3
"""
IntelliMac.ai Launcher Script
Guarantees clean port binding, frees stale uvicorn reloaders, and starts the platform server.
"""
import sys
import os
import time
import socket
import subprocess

from dotenv import load_dotenv
import uvicorn

load_dotenv()  # Load OPENAI_API_KEY / GROQ_API_KEY / GEMINI_API_KEY etc. from .env

def is_port_in_use(port: int) -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        return s.connect_ex(('127.0.0.1', port)) == 0

def cleanup_stale_processes(port=8000):
    """Kills any previous uvicorn or python processes running IntelliMacAI."""
    try:
        subprocess.run(["pkill", "-9", "-f", "uvicorn"], stderr=subprocess.DEVNULL, stdout=subprocess.DEVNULL)
        subprocess.run(["fuser", "-k", "-9", f"{port}/tcp"], stderr=subprocess.DEVNULL, stdout=subprocess.DEVNULL)
        time.sleep(1.0)
    except Exception:
        pass

def find_available_port(start_port=8000) -> int:
    port = start_port
    while is_port_in_use(port) and port < 8100:
        port += 1
    return port

if __name__ == "__main__":
    cleanup_stale_processes(8000)
    target_port = find_available_port(8000)
    
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

    print("=" * 75)
    print("🚀 Launching IntelliMac.ai Platform - SDLC Automation System")
    print("=" * 75)
    print(f"📍 Dashboard URL: http://localhost:{target_port}")
    print(f"📍 API Docs:      http://localhost:{target_port}/docs")
    print("=" * 75)
    
    uvicorn.run("backend.app.main:app", host="0.0.0.0", port=target_port, reload=False)
