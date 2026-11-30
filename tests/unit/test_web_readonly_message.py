"""Dashboard: read-only viewer refuses execution and SAYS WHY."""

import threading
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer

import pytest

from agent_eval_harness.web.server import DashboardHandler


@pytest.fixture()
def server(tmp_path):
    (tmp_path / "runs").mkdir()
    (tmp_path / "baselines").mkdir()
    DashboardHandler.runs_dir = str(tmp_path / "runs")
    DashboardHandler.baselines_dir = str(tmp_path / "baselines")
    srv = ThreadingHTTPServer(("127.0.0.1", 0), DashboardHandler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{srv.server_address[1]}", tmp_path
    srv.shutdown()


def test_readonly_refusal_names_mode(server):
    """A missing runs dir (the read-only deployment stand-in — NOT a chmod,
    which Windows ACLs do not map for directories, the INC-9/10 lesson)
    refuses POST /api/run with 503 and names the mode in the error."""
    url, tmp = server
    DashboardHandler.runs_dir = str(tmp / "does-not-exist-readonly")
    req = urllib.request.Request(
        f"{url}/api/run",
        data=b'{"benchmark": "react_basic", "limit": 2}',
        headers={"Content-Type": "application/json"},
    )
    with pytest.raises(urllib.error.HTTPError) as exc:
        urllib.request.urlopen(req, timeout=10)
    assert exc.value.code == 503
    assert "READ-ONLY" in exc.value.read().decode("utf-8")
