import threading
import time

from flask import Flask, request

from server.cgroup_monitor import CgroupMonitor
from server.resource_health import load_thresholds, evaluate_resources

app = Flask(__name__)

monitor = CgroupMonitor()
thresholds = load_thresholds()

busy_lock = threading.Lock()
busy = False


def consume_cpu(seconds: int):
    global busy
    deadline = time.monotonic() + seconds
    try:
        while time.monotonic() < deadline:
            pass
    finally:
        with busy_lock:
            busy = False


@app.get("/health")
def health():
    return {"status": "UP"}


@app.get("/metrics")
def metrics():
    return monitor.collect()


@app.get("/test")
def resources_health():
    result = evaluate_resources(monitor.collect(), thresholds)
    status_code = 200 if result["status"] == "OK" else 503
    return result, status_code


@app.post("/busy")
def make_server_busy():
    global busy
    seconds = request.args.get("seconds", default=10, type=int)
    if seconds < 1 or seconds > 60: return {"error": "seconds must be between 1 and 60"}, 400

    with busy_lock:
        if busy: return {"status": "ALREADY_BUSY"}, 409
        busy = True

    worker = threading.Thread(
        target=consume_cpu,
        args=(seconds,),
        daemon=True,
    )
    worker.start()

    return {
        "status": "BUSY",
        "duration_seconds": seconds,
    }, 202


if __name__ == "__main__":
    app.run(
        host="0.0.0.0",
        port=8080,
        threaded=True,
    )
