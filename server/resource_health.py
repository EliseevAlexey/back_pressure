import json
import os

SUPPORTED_THRESHOLDS = {
    "cpu_utilization_percent": ("cpu", "utilization_percent"),
    "memory_current_bytes": ("memory", "current_bytes"),
    "processes_current": ("processes", "current"),
}


def load_thresholds():
    raw = os.environ.get("RESOURCE_THRESHOLDS")

    if not raw:
        raise RuntimeError("RESOURCE_THRESHOLDS environment variable is required")

    thresholds = json.loads(raw)

    if not isinstance(thresholds, dict) or not thresholds:
        raise ValueError("RESOURCE_THRESHOLDS must be a non-empty JSON object")

    for name, value in thresholds.items():
        if name not in SUPPORTED_THRESHOLDS:
            raise ValueError(f"Unsupported resource threshold: {name}")

        if (
            isinstance(value, bool)
            or not isinstance(value, (int, float))
            or value < 0
        ):
            raise ValueError(f"Threshold {name} must be a non-negative number")

    return thresholds


def evaluate_resources(metrics: dict, thresholds: dict):
    checks = {}

    for name, threshold in thresholds.items():
        section, metric = SUPPORTED_THRESHOLDS[name]
        actual = metrics.get(section, {}).get(metric)

        passed = actual is not None and actual <= threshold

        checks[name] = {
            "actual": actual,
            "threshold": threshold,
            "status": "OK" if passed else "NOT_OK",
        }

    healthy = all(
        check["status"] == "OK"
        for check in checks.values()
    )

    return {
        "status": "OK" if healthy else "NOT_OK",
        "checks": checks,
    }


def evaluate_resources(metrics: dict, thresholds: dict):
    checks = {}

    for name, threshold in thresholds.items():
        section, metric = SUPPORTED_THRESHOLDS[name]
        actual = metrics.get(section, {}).get(metric)

        if actual is None and name == "cpu_utilization_percent":
            status = "WARMING_UP"
        else:
            status = (
                "OK"
                if actual is not None and actual <= threshold
                else "NOT_OK"
            )

        checks[name] = {
            "actual": actual,
            "threshold": threshold,
            "status": status,
        }

    healthy = all(
        check["status"] != "NOT_OK"
        for check in checks.values()
    )

    return {
        "status": "OK" if healthy else "NOT_OK",
        "checks": checks,
    }
