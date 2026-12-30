
import time
from pathlib import Path


class CgroupMonitor:

    def __init__(self):
        self.cgroup_path = self._resolve_cgroup_path()
        self.previous_cpu = None
        self.previous_time = None

    def _resolve_cgroup_path(self) -> Path:
        """
        Resolve the current process's cgroup directory.
        Supports cgroup v2.
        """

        with open("/proc/self/cgroup") as file:
            entries = file.readlines()

        for entry in entries:
            hierarchy, controllers, relative_path = entry.strip().split(":", 2)

            if hierarchy == "0" and not controllers:
                root = Path("/sys/fs/cgroup")
                path = root / relative_path.lstrip("/")

                if path.is_dir():
                    return path

        raise RuntimeError(
            "Unable to resolve cgroup v2 directory. "
            "Check /proc/self/cgroup and /sys/fs/cgroup mounts."
        )

    def _read(self, name):
        path = self.cgroup_path / name

        if not path.exists():
            return None

        return path.read_text().strip()

    def _read_cpu(self):
        raw = self._read("cpu.stat")

        if raw is None:
            return None

        stats = dict(
            line.split()
            for line in raw.splitlines()
        )

        return int(stats["usage_usec"])

    def read_cpu(self):
        current_cpu = self._read_cpu()
        now = time.monotonic()

        cpu_percent = None

        if current_cpu is not None and self.previous_cpu is not None:
            elapsed = now - self.previous_time

            if elapsed > 0:
                cpu_percent = (
                    (current_cpu - self.previous_cpu)
                    / (elapsed * 1_000_000)
                    * 100
                )

        self.previous_cpu = current_cpu
        self.previous_time = now

        return {
            "usage_usec": current_cpu,
            "utilization_percent": cpu_percent,
        }

    def read_memory(self):
        current = self._read("memory.current")
        maximum = self._read("memory.max")
        peak = self._read("memory.peak")

        current = int(current) if current is not None else None
        maximum = (
            int(maximum)
            if maximum is not None and maximum != "max"
            else None
        )

        return {
            "current_bytes": current,
            "limit_bytes": maximum,
            "peak_bytes": int(peak) if peak else None,
            "utilization_percent": (
                current / maximum * 100
                if current is not None and maximum
                else None
            ),
        }

    def read_io(self):
        raw = self._read("io.stat")

        if raw is None:
            return []

        result = []

        for line in raw.splitlines():
            fields = line.split()
            device = fields[0]

            stats = {
                key: int(value)
                for item in fields[1:]
                for key, value in [item.split("=")]
            }

            result.append({
                "device": device,
                **stats,
            })

        return result

    def read_processes(self):
        current = self._read("pids.current")
        maximum = self._read("pids.max")

        return {
            "current": int(current) if current is not None else None,
            "limit": (
                int(maximum)
                if maximum is not None and maximum != "max"
                else None
            ),
        }

    def collect(self):
        return {
            "cgroup_path": str(self.cgroup_path),
            "cpu": self.read_cpu(),
            "memory": self.read_memory(),
            "io": self.read_io(),
            "processes": self.read_processes(),
        }
