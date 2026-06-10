from pathlib import Path
import os
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.request
import webbrowser


ROOT = Path(__file__).resolve().parent
PORTS = [8080, 8787, 8899]
APP_HOST = "eduschool.test"


def app_url(port):
    return f"http://{APP_HOST}:{port}/index.html"


def health_url(port):
    return f"http://127.0.0.1:{port}/api/v1/health"


def is_health_ok(port, timeout=1.0):
    try:
        with urllib.request.urlopen(health_url(port), timeout=timeout) as response:
            return response.status == 200 and b'"success": true' in response.read()
    except (OSError, urllib.error.URLError):
        return False


def is_port_open(port):
    try:
        with socket.create_connection(("127.0.0.1", port), timeout=0.5):
            return True
    except OSError:
        return False


def start_server(port):
    env = os.environ.copy()
    env["EDUCORE_PORT"] = str(port)
    env["OPEN_BROWSER"] = "0"
    env["PYTHONUNBUFFERED"] = "1"
    flags = subprocess.CREATE_NEW_CONSOLE if os.name == "nt" else 0
    return subprocess.Popen(
        [sys.executable, str(ROOT / "server.py")],
        cwd=str(ROOT),
        env=env,
        creationflags=flags,
    )


def wait_for_server(port, process):
    for _ in range(50):
        if is_health_ok(port, timeout=1.0):
            return True
        if process.poll() is not None:
            return False
        time.sleep(0.4)
    return False


def main():
    print("")
    print("EduCore SMS launcher")
    print("--------------------")

    for port in PORTS:
        print(f"Checking port {port}...")
        if is_health_ok(port):
            print(f"Backend already running on port {port}.")
            webbrowser.open(app_url(port))
            print(f"Opened: {app_url(port)}")
            return 0

        if is_port_open(port):
            print(f"Port {port} busy hai. Next port try kar raha hoon.")
            continue

        print(f"Starting backend on port {port}...")
        process = start_server(port)
        if wait_for_server(port, process):
            webbrowser.open(app_url(port))
            print("")
            print("Ready. App browser mein open ho gayi.")
            print(f"URL: {app_url(port)}")
            print("Server wali black window open rakhein.")
            return 0

        if process.poll() is None:
            process.terminate()
        print(f"Port {port} par server start nahi hua. Next port try kar raha hoon.")

    print("")
    print("Server start nahi hua.")
    print("Old server windows close karke OPEN_SCHOOL_DOMAIN.bat dobara run karein.")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
