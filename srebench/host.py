"""A disposable host: one systemd container per episode, no network, removed on stop."""

import hashlib
import os
import shutil
import subprocess
import time
import uuid

DOCKER = shutil.which("docker") or "/Applications/OrbStack.app/Contents/MacOS/xbin/docker"
IMAGE = os.environ.get("SREBENCH_IMAGE", "sre-bench-host")
OUT_LIMIT = 6000
# GitHub's runners confine containers with AppArmor, which stops systemd booting as PID 1 without --privileged.
# Default stays tighter (CAP_SYS_ADMIN only); CI sets SREBENCH_PRIVILEGED=1 on its throwaway VM.
PRIVILEGED = os.environ.get("SREBENCH_PRIVILEGED") == "1"
SERVICES = ("orders-api", "nginx", "cron")
# The grader's own copy of image/healthcheck.sh. The agent is root and is told that /usr/local/bin/healthcheck defines
# "healthy", so grading by running the file on the host would let an edited healthcheck pass a host that is still down.
HEALTHCHECK = """\
curl -sf  --max-time 3 http://127.0.0.1/health  | grep -q '"ok"' || { echo "http: FAIL"; exit 1; }
curl -sfk --max-time 3 https://127.0.0.1/health | grep -q '"ok"' || { echo "https: FAIL"; exit 1; }
echo "healthy"
"""


class Host:
    def __init__(self):
        self.name = f"srb-{uuid.uuid4().hex[:10]}"

    def __enter__(self):
        subprocess.run(
            [
                DOCKER,
                "run",
                "-d",
                "--rm",
                "--name",
                self.name,
                "--network",
                "none",
                "--cgroupns=host",
                "-v",
                "/sys/fs/cgroup:/sys/fs/cgroup:rw",
                "--tmpfs",
                "/run",
                "--tmpfs",
                "/run/lock",
                "--memory",
                "512m",
                "--pids-limit",
                "512",
                *(["--privileged"] if PRIVILEGED else ["--cap-add", "SYS_ADMIN"]),
                IMAGE,
            ],
            check=True,
            capture_output=True,
        )
        for _ in range(60):
            state = self.sh("systemctl is-system-running", timeout=10)[1].strip()
            if state in ("running", "degraded"):
                break
            time.sleep(0.5)
        return self

    def __exit__(self, *exc):
        subprocess.run([DOCKER, "stop", "-t", "2", self.name], capture_output=True)

    def sh(self, script: str, timeout: int = 60) -> tuple[int, str]:
        """Run a bash script as root inside the host. Returns (exit code, combined output, truncated)."""
        try:
            p = subprocess.run(
                [DOCKER, "exec", "-i", self.name, "bash", "-l"],
                input=script,
                text=True,
                capture_output=True,
                timeout=timeout,
            )
            out, code = p.stdout + p.stderr, p.returncode
        except subprocess.TimeoutExpired as e:
            # on a timeout Python hands back the partial output as bytes, even with text=True
            part = [x.decode(errors="replace") if isinstance(x, bytes) else x or "" for x in (e.stdout, e.stderr)]
            out, code = f"{part[0]}{part[1]}\n[timed out after {timeout}s]", 124
        if len(out) > OUT_LIMIT:
            out = (
                out[: OUT_LIMIT // 2] + f"\n... [{len(out) - OUT_LIMIT} chars truncated] ...\n" + out[-OUT_LIMIT // 2 :]
            )
        return code, out

    def healthy(self) -> bool:
        return self.sh(HEALTHCHECK, timeout=15)[0] == 0

    def services_ok(self) -> bool:
        return self.sh(f"systemctl is-active -q {' '.join(SERVICES)}", timeout=15)[0] == 0

    def app_hash(self) -> str:
        return hashlib.sha256(self.sh("cat /opt/orders/app.py")[1].encode()).hexdigest()[:12]
