from pathlib import Path

from srebench import host


def fake_docker(tmp_path, monkeypatch, body):
    """Stand in for `docker exec ... bash -l`: a script that receives the same stdin."""
    exe = tmp_path / "docker"
    exe.write_text("#!/bin/sh\n" + body)
    exe.chmod(0o755)
    monkeypatch.setattr(host, "DOCKER", str(exe))
    return host.Host()


def test_timed_out_command_returns_plain_text(tmp_path, monkeypatch):
    h = fake_docker(tmp_path, monkeypatch, "exec bash\n")
    code, out = h.sh("echo partial; echo warn >&2; exec sleep 5", timeout=1)
    assert code == 124
    assert out == "partial\nwarn\n\n[timed out after 1s]"  # not "b'partial\\n'..."


def test_health_is_graded_with_the_graders_own_copy(tmp_path, monkeypatch):
    seen = tmp_path / "stdin"
    h = fake_docker(tmp_path, monkeypatch, f'cat > "{seen}"\n')
    assert h.healthy()
    assert seen.read_text() == host.HEALTHCHECK  # not the agent-writable /usr/local/bin/healthcheck
    shipped = (Path(__file__).parent.parent / "image" / "healthcheck.sh").read_text().splitlines()
    assert host.HEALTHCHECK.splitlines() == [line for line in shipped if not line.startswith("#")]
