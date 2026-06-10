from pathlib import Path
import json
import os
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.request

from start_educore import PORTS, is_health_ok, is_port_open


ROOT = Path(__file__).resolve().parent
APP_HOST = "eduschool.test"


def api_base(port):
    return f"http://127.0.0.1:{port}/api/v1"


def page_url(port):
    host = APP_HOST if domain_ready(port) else "127.0.0.1"
    return f"http://{host}:{port}/index.html"


def domain_ready(port):
    try:
        return any(
            item[4][0] == "127.0.0.1"
            for item in socket.getaddrinfo(APP_HOST, port)
        )
    except OSError:
        return False


def start_temp_server(port):
    env = os.environ.copy()
    env["EDUCORE_PORT"] = str(port)
    env["OPEN_BROWSER"] = "0"
    env["PYTHONUNBUFFERED"] = "1"
    flags = subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0
    return subprocess.Popen(
        [sys.executable, str(ROOT / "server.py")],
        cwd=str(ROOT),
        env=env,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        creationflags=flags,
    )


def wait_for_health(port, process):
    for _ in range(50):
        if is_health_ok(port):
            return True
        if process.poll() is not None:
            return False
        time.sleep(0.3)
    return False


def find_or_start_server():
    for port in PORTS:
        if is_health_ok(port):
            return port, None

    for port in PORTS:
        if is_port_open(port):
            continue
        process = start_temp_server(port)
        if wait_for_health(port, process):
            return port, process
        if process.poll() is None:
            process.terminate()

    raise RuntimeError("Backend start nahi hua. Old server windows close karke dobara try karein.")


def request_json(port, method, path, payload=None, token=""):
    body = None
    headers = {"Content-Type": "application/json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    if payload is not None:
        body = json.dumps(payload).encode("utf-8")

    request = urllib.request.Request(
        f"{api_base(port)}{path}",
        data=body,
        headers=headers,
        method=method,
    )
    try:
        with urllib.request.urlopen(request, timeout=6) as response:
            data = json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="ignore")
        raise RuntimeError(f"{method} {path} failed: {exc.code} {detail}") from exc

    if not data.get("success"):
        raise RuntimeError(f"{method} {path} failed: {data}")
    return data.get("data")


def pass_line(name):
    print(f"PASS - {name}")


def run_checks(port):
    request_json(port, "POST", "/seed")
    pass_line("fresh database reset")

    with urllib.request.urlopen(page_url(port), timeout=6) as response:
        html = response.read().decode("utf-8", errors="ignore")
    if response.status != 200 or "app.js" not in html:
        raise RuntimeError("Frontend page load nahi hua.")
    pass_line("frontend page loads")

    login = request_json(
        port,
        "POST",
        "/auth/login",
        {"email": "admin@educore.test", "password": "admin123"},
    )
    token = login["token"]
    pass_line("admin login")

    profile = request_json(port, "GET", "/school-profile", token=token)
    if profile.get("email") == "rana@school.com" or profile.get("phone") == "03035600878":
        raise RuntimeError("Old personal school contact data abhi bhi database mein hai.")
    pass_line("personal contact removed")

    dashboard = request_json(port, "GET", "/dashboard", token=token)
    if dashboard["stats"]["students"] < 1 or dashboard["stats"]["classes"] < 1:
        raise RuntimeError("Dashboard counts sahi nahi aa rahe.")
    pass_line("dashboard data")

    students = request_json(port, "GET", "/students?page=1&limit=5", token=token)
    if not students["items"]:
        raise RuntimeError("Students table empty aa rahi hai.")
    pass_line("students API")

    created_user = request_json(
        port,
        "POST",
        "/users",
        {
            "name": "QA Admin",
            "email": f"qa.admin.{int(time.time())}@school.test",
            "password": "admin12345",
            "role": "admin",
            "phone": "",
        },
        token=token,
    )
    if created_user.get("role") != "admin":
        raise RuntimeError("Admin register API ne admin user create nahi kiya.")
    pass_line("admin register API")

    report = request_json(port, "GET", "/reports/attendance", token=token)
    if not isinstance(report, list):
        raise RuntimeError("Reports API response sahi nahi hai.")
    pass_line("reports API")

    request_json(port, "POST", "/seed")
    pass_line("test data removed/reset")


def main():
    print("")
    print("EduCore SMS project check")
    print("-------------------------")
    process = None
    try:
        port, process = find_or_start_server()
        print(f"Testing backend on port {port}...")
        run_checks(port)
        print("")
        print("ALL OK - project working hai.")
        print(f"Run app: {page_url(port)}")
        return 0
    except Exception as exc:
        print("")
        print("CHECK FAILED")
        print(str(exc))
        return 1
    finally:
        if process and process.poll() is None:
            process.terminate()


if __name__ == "__main__":
    raise SystemExit(main())
