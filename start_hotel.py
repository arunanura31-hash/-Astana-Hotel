"""Start both components of the hotel system on the local computer."""
import os
from pathlib import Path
import socket
import subprocess
import sys
import time
from urllib.error import URLError
from urllib.request import urlopen
import webbrowser

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent
HOST = "127.0.0.1"


def available_port(preferred):
    for port in range(preferred, preferred + 25):
        with socket.socket() as listener:
            try:
                listener.bind((HOST, port))
            except OSError:
                continue
            return port
    raise RuntimeError(f"No free port from {preferred} to {preferred + 24}.")


def wait_for_server(process, url):
    for _ in range(120):
        if process.poll() is not None:
            raise RuntimeError(f"A server exited with code {process.returncode}.")
        try:
            with urlopen(url, timeout=1) as response:
                if response.status == 200:
                    return
        except (OSError, URLError):
            time.sleep(0.5)
    raise RuntimeError(f"The server did not respond: {url}")


def main():
    load_dotenv(ROOT / ".env")
    if os.getenv("DB_ENGINE", "sqlite").lower() == "sqlite" and not os.getenv("SQLITE_PATH"):
        state = Path(os.environ["HOTEL_STATE"])
        os.environ["SQLITE_PATH"] = str(state / "hotel.db")
    api_port = available_port(8000)
    ui_port = available_port(8501)
    api_url = f"http://{HOST}:{api_port}"
    ui_url = f"http://{HOST}:{ui_port}"
    os.environ["BACKEND_URL"] = api_url
    processes = []
    try:
        backend = subprocess.Popen(
            [sys.executable, "-B", "-m", "uvicorn", "app.main:app", "--host", HOST, "--port", str(api_port)],
            cwd=ROOT,
        )
        processes.append(backend)
        wait_for_server(backend, api_url + "/")

        frontend = subprocess.Popen(
            [sys.executable, "-B", "-m", "streamlit", "run", "app/frontend/ui.py",
             "--server.address", HOST, "--server.port", str(ui_port), "--server.headless", "true"],
            cwd=ROOT,
        )
        processes.append(frontend)
        wait_for_server(frontend, ui_url + "/_stcore/health")
        print(f"\nHotel website: {ui_url}\nAPI documentation: {api_url}/docs\n", flush=True)
        webbrowser.open(ui_url)
        while all(process.poll() is None for process in processes):
            time.sleep(1)
        return 1
    except KeyboardInterrupt:
        return 0
    finally:
        for process in reversed(processes):
            if process.poll() is None:
                process.terminate()
                try:
                    process.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    process.kill()
                    process.wait()


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, RuntimeError) as error:
        print(error, file=sys.stderr)
        sys.exit(1)
