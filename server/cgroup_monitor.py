
import time
from pathlib import Path


class CgroupMonitor:

    def __init__(self, root="/sys/fs/cgroup"):
        self.root = Path(root)
        self.path = self._resolve_cgroup_path()

        self.previous_cpu = None
        self.previous_time = None

    def _resolve_cgroup_path(self):
        entries = Path("/proc/self/cgroup").read_text().splitlines()

        # First, try the normal cgroup namespace path.
        for entry in entries:
            hierarchy, controllers, relative_path = entry.split(":", 2)

            if hierarchy == "0" and not controllers:
                relative = relative_path.lstrip("/")

                # Do not select the mount root when the process reports "/".
                if relative:
                    candidate = self.root / relative

                    if (candidate / "cpu.stat").is_file():
                        return candidate

        # Docker Desktop fallback:
        # The mounted host cgroup hierarchy contains:
        # /sys/fs/cgroup/docker/<full-container-id>
        hostname = Path("/etc/hostname").read_text().strip()

        docker_root = self.root / "docker"

        if docker_root.is_dir():
            matches = [
                path
                for path in docker_root.iterdir()
                if path.is_dir() and path.name.startswith(hostname)
            ]

            if len(matches) == 1:
                return matches[0]

            if len(matches) > 1:
                raise RuntimeError(
                    f"Multiple cgroups match hostname {hostname}: {matches}"
                )

        raise RuntimeError(
            "Cannot locate current process cgroup. "
            f"Hostname: {hostname}, "
            f"Entries: {entries}, "
            f"Docker cgroup directory: {docker_root}"
        )

    def read(self, name):
        file = self.path / name

        if not file.is_file():
            return None

        return file.read_text().strip()

    def read_int(self, name):
        value = self.read(name)
        return int(value) if value is not None else None

    def read_cpu(self):
        raw = self.read("cpu.stat")

        if raw is None:
            return None

        stats = dict(
            line.split()
            for line in raw.splitlines()
        )

        current = int(stats["usage_usec"])
        now = time.monotonic()

        utilization = None

        if self.previous_cpu is not None:
            elapsed = now - self.previous_time

            if elapsed > 0:
                utilization = (
                    (current - self.previous_cpu)
                    / (elapsed * 1_000_000)
                    * 100
                )

        self.previous_cpu = current
        self.previous_time = now

        return {
            "usage_usec": current,
            "utilization_percent": utilization,
            "user_usec": int(stats["user_usec"]),
            "system_usec": int(stats["system_usec"]),
            "nr_throttled": int(stats.get("nr_throttled", 0)),
            "throttled_usec": int(stats.get("throttled_usec", 0)),
        }

    def read_memory(self):
        current = self.read_int("memory.current")
        maximum = self.read("memory.max")
        peak = self.read_int("memory.peak")

        limit = (
            int(maximum)
            if maximum is not None and maximum != "max"
            else None
        )

        return {
            "current_bytes": current,
            "limit_bytes": limit,
            "peak_bytes": peak,
            "utilization_percent": (
                current / limit * 100
                if current is not None and limit
                else None
            ),
        }

    def read_io(self):
        raw = self.read("io.stat")

        if raw is None:
            return []

        result = []

        for line in raw.splitlines():
            fields = line.split()

            stats = {
                key: int(value)
                for item in fields[1:]
                for key, value in [item.split("=")]
            }

            result.append({
                "device": fields[0],
                **stats,
            })

        return result

    def read_processes(self):
        current = self.read_int("pids.current")
        maximum = self.read("pids.max")

        return {
            "current": current,
            "limit": (
                int(maximum)
                if maximum is not None and maximum != "max"
                else None
            ),
        }

    def collect(self):
        return {
            "cgroup_path": str(self.path),
            "cpu": self.read_cpu(),
            "memory": self.read_memory(),
            "io": self.read_io(),
            "processes": self.read_processes(),
        }
