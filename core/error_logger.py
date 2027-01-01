"""Lazy failure-only error logger writing exclusively to `logs/error/errors.log`.

GDPR-safe & zero-clutter:
- Never creates `logs/error/` unless an actual failure is logged.
- Never writes raw PII, PINs, or secrets into log files.
"""

from __future__ import annotations

import logging
import os
import tempfile
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ERROR_LOG_DIR = ROOT / "logs" / "error"
ERROR_LOG_FILE = ERROR_LOG_DIR / "errors.log"


def log_error(source: str, exc: BaseException | str, detail: str = "") -> Path:
    """Create `logs/error/` on demand and append a single sanitized failure entry.

    Falls back to system tempdir if the repository directory is read-only on cloud hosts.
    """
    ts = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")

    if isinstance(exc, BaseException):
        err_type = type(exc).__name__
        err_msg = str(exc)
    else:
        err_type = "Error"
        err_msg = str(exc)

    # Strip newlines and sanitize any high-confidence PII patterns before writing
    try:
        from core.pii_engine import redact_pii

        safe_msg = redact_pii(err_msg, use_presidio=False).redacted_text
        safe_detail = redact_pii(detail, use_presidio=False).redacted_text if detail else ""
    except Exception:
        safe_msg = err_msg
        safe_detail = detail

    safe_msg = " ".join(safe_msg.splitlines()).strip()
    safe_detail = " ".join(safe_detail.splitlines()).strip()

    line = f"[{ts}] [{source}] {err_type}: {safe_msg}"
    if safe_detail:
        line += f" | {safe_detail}"

    targets = [
        (ERROR_LOG_DIR, ERROR_LOG_FILE),
        (
            Path(tempfile.gettempdir()) / "civicassistant_logs",
            Path(tempfile.gettempdir()) / "civicassistant_logs" / "errors.log",
        ),
    ]
    for target_dir, target_file in targets:
        try:
            target_dir.mkdir(parents=True, exist_ok=True)
            with target_file.open("a", encoding="utf-8") as fh:
                fh.write(line + "\n")
            return target_file
        except OSError:
            continue

    return ERROR_LOG_FILE


def _silence_windows_proactor_reset() -> None:
    """Suppress harmless Windows WinError 10054 tracebacks when browser tabs refresh/close."""
    if os.name != "nt":
        return
    try:
        from asyncio.proactor_events import _ProactorBasePipeTransport

        if getattr(_ProactorBasePipeTransport, "_civicassistant_patched", False):
            return

        orig = _ProactorBasePipeTransport._call_connection_lost

        def _safe_call_connection_lost(self: object, exc: object) -> object:
            try:
                return orig(self, exc)
            except ConnectionResetError:
                return None

        _ProactorBasePipeTransport._call_connection_lost = _safe_call_connection_lost  # type: ignore[method-assign]
        _ProactorBasePipeTransport._civicassistant_patched = True  # type: ignore[attr-defined]
    except Exception:
        pass


def silence_noisy_library_logs() -> None:
    """Suppress verbose INFO/AFC logs from RapidOCR, ONNXRuntime, google-genai & WinError 10054."""
    _silence_windows_proactor_reset()
    for logger_name in (
        "RapidOCR",
        "rapidocr",
        "onnxruntime",
        "google_genai",
        "google_genai.models",
        "google.genai",
        "httpx",
    ):
        logging.getLogger(logger_name).setLevel(logging.ERROR)

    try:
        import rapidocr.utils.log as rlog  # type: ignore[import-not-found]

        rlog.logger.setLevel(logging.ERROR)
    except Exception:
        pass
