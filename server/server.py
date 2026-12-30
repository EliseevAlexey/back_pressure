from flask import Flask

from server.cgroup_monitor import CgroupMonitor

app = Flask(__name__)

monitor = CgroupMonitor()


@app.get("/health")
def health():
    return {"status": "UP"}


@app.get("/metrics")
def metrics():
    return monitor.collect()


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8080)
