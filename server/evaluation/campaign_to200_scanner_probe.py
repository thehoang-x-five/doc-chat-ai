"""Scanner-mode control with a local unreachable socket double, never EICAR."""
import argparse
import io
import json
from pathlib import Path
from unittest.mock import Mock, patch

from app.services.documents.malware_scanner import MalwareScanError, scan_upload


def run(output):
    output.mkdir(exist_ok=False)
    checks = []
    for mode in ("disabled", "optional", "required"):
        stream = io.BytesIO(b"safe plain test marker")
        stream.seek(4)
        connection = Mock(side_effect=ConnectionError("owned scanner unavailable control"))
        error = None
        result = None
        with patch("app.services.documents.malware_scanner.settings.MALWARE_SCAN_MODE", mode), \
             patch("app.services.documents.malware_scanner.socket.create_connection", connection):
            try:
                result = scan_upload(stream)
            except MalwareScanError:
                error = "MalwareScanError"
        okay = result == "disabled" and connection.call_count == 0 if mode == "disabled" else \
               result == "unavailable" and connection.call_count == 1 if mode == "optional" else \
               error == "MalwareScanError" and connection.call_count == 1
        checks.append({"mode": mode, "passed": okay and stream.tell() == 4,
                       "result": result, "error_type": error, "socket_calls": connection.call_count})
    result = {"passed": all(c["passed"] for c in checks), "checks": checks,
              "scope": "Actual scanner adapter/settings changed only inside this short-lived process; unavailable socket double, no external scanner or malware. Required mode fails closed, optional labels unavailable, disabled does not connect. Not production scanner/EICAR acceptance."}
    (output / "probe.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result))
    return 0 if result["passed"] else 1


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", required=True, type=Path)
    raise SystemExit(run(parser.parse_args().output_dir))
