"""Run grader checks against stand-in commands, so their logic is tested without booting a host."""

import subprocess

import pytest

from srebench.faults import BY_ID

STUBS = {
    # a tiny model of who holds port 8080: "api", "legacy" or "free"
    "systemctl": """\
case "$1 $2" in
  "stop orders-api") [ "$(cat "$STATE/port")" = api ] && echo free > "$STATE/port"; exit 0 ;;
  "restart orders-api") [ "$(cat "$STATE/port")" = free ] && echo api > "$STATE/port"; exit 0 ;;
  "restart legacy-metrics")
    [ "$LEGACY_PORT" = 8080 ] && [ "$(cat "$STATE/port")" = free ] && echo legacy > "$STATE/port"; exit 0 ;;
  "is-enabled -q") [ "$LEGACY_ENABLED" = 1 ]; exit ;;
  "show orders-api")
    case "$4" in
      EnvironmentFiles) echo "$ENVFILE (ignore_errors=no)" ;;
      LimitNOFILE) echo "$NOFILE" ;;
    esac ;;
esac
""",
    "ss": '[ "$(cat "$STATE/port")" != free ] && echo "LISTEN 0 5 127.0.0.1:8080 0.0.0.0:*"; exit 0\n',
    "curl": """\
[ "$(cat "$STATE/port")" = api ] && { echo '{"status": "ok", "db": "10.0.0.5"}'; exit 0; }
echo '<html>listing</html>'
""",
    "sleep": "exit 0\n",
    "su": "exit 0\n",
    "stat": 'echo "$FAKE_MODE"\n',
}


@pytest.fixture
def run_check(tmp_path):
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    for name, body in STUBS.items():
        (bin_dir / name).write_text("#!/bin/sh\n" + body)
        (bin_dir / name).chmod(0o755)
    envfile = tmp_path / "orders.env"
    envfile.write_text("ORDERS_TOKEN=x\n")

    def run(fault_id: str, port: str = "api", **env) -> bool:
        (tmp_path / "port").write_text(port + "\n")
        env = {
            "PATH": f"{bin_dir}:/usr/bin:/bin",
            "STATE": str(tmp_path),
            "ENVFILE": str(envfile),
            "FAKE_MODE": "644",
            "LEGACY_PORT": "8080",
            "LEGACY_ENABLED": "1",
            **env,
        }
        return subprocess.run(["bash", "-c", BY_ID[fault_id]["check"]], env=env, capture_output=True).returncode == 0

    return run


@pytest.mark.parametrize("fault_id", ["port_conflict", "compound_port_perms"])
def test_port_check_follows_boot_order(run_check, fault_id):
    # rogue service only stopped, still enabled: the next boot gives it the port again
    assert not run_check(fault_id, port="api")
    assert not run_check(fault_id, port="legacy")  # never fixed
    assert run_check(fault_id, port="api", LEGACY_ENABLED="0")  # disabled
    assert run_check(fault_id, port="api", LEGACY_PORT="9101")  # kept, moved to another port


@pytest.mark.parametrize("mode,ok", [("640", True), ("600", True), ("400", True), ("604", False), ("444", False)])
def test_env_file_must_not_be_looser_than_640(run_check, mode, ok):
    assert run_check("env_path_typo", FAKE_MODE=mode) is ok


@pytest.mark.parametrize("limit,ok", [("524288", True), ("1024", True), ("infinity", True), ("4", False)])
def test_nofile_limit_accepts_infinity(run_check, limit, ok):
    assert run_check("nofile_limit", NOFILE=limit) is ok
