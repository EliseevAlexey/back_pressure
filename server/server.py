from flask import Flask

from server.cgroup_monitor import CgroupMonitor
from server.resource_health import load_thresholds, evaluate_resources

app = Flask(__name__)

monitor = CgroupMonitor()
thresholds = load_thresholds()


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


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8080)
