"""Dashboard: unknown API routes and malformed paths stay 404, not 500."""

import urllib.error
from http.server import ThreadingHTTPServer
import threading

from agent_eval_harness.web.server import DashboardHandler


def test_unknown_api_404(tmp_path):
    (tmp_path / "runs").mkdir()
    DashboardHandler.runs_dir = str(tmp_path / "runs")
    DashboardHandler.baselines_dir = str(tmp_path / "baselines")
    srv = ThreadingHTTPServer(("127.0.0.1", 0), DashboardHandler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    url = f"http://127.0.0.1:{srv.server_address[1]}"
    try:
        for path in ("/api/unknown", "/api/runs/%2e%2e/etc", "/api/runs/a/b/c"):
            try:
                urllib.request.urlopen(f"{url}{path}", timeout=10)
                raised = False
            except urllib.error.HTTPError as exc:
                raised = exc.code == 404
            assert raised, path
    finally:
        srv.shutdown()
