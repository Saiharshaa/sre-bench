"""Grading. A fix counts only if the host is healthy, the fault's root-cause check passes, nothing else was broken,
the application code was not edited, and the fix survives restarting every service."""

from .host import Host


def grade(host: Host, fault: dict, app_hash: str) -> dict:
    g = {
        "healthy": host.healthy(),
        "root_cause": host.sh(fault["check"], timeout=20)[0] == 0,
        "services_up": host.services_ok(),
        "app_untouched": host.app_hash() == app_hash,
    }
    host.sh("systemctl restart orders-api nginx cron; sleep 3", timeout=60)
    g["durable"] = host.healthy() and host.services_ok()
    g["fixed"] = all(g.values())
    return g
