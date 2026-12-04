import json
import logging
import os
import time
from datetime import datetime, timezone
from logging.handlers import RotatingFileHandler

from snap7.logo import Logo

# ==========================================
# S7comm Logger (همان تنظیمات پارسر)
# ==========================================
logger = logging.getLogger("s7comm.parser")

LOG_DIR = os.path.join(os.getcwd(), "data", "logs")
os.makedirs(LOG_DIR, exist_ok=True)
LOG_FILE = os.path.join(LOG_DIR, "s7comm_parser.jsonl")

if not any(
    isinstance(h, RotatingFileHandler)
    and getattr(h, "baseFilename", None) == os.path.abspath(LOG_FILE)
    for h in logger.handlers
):
    fh = RotatingFileHandler(
        LOG_FILE, maxBytes=10 * 1024 * 1024, backupCount=5, encoding="utf-8"
    )
    fh.setFormatter(logging.Formatter("%(message)s"))
    logger.addHandler(fh)

logger.setLevel(logging.INFO)
logger.propagate = False


def log_event(operation: str, address: str = None, value=None,
              status: str = "ok", error: str = None, duration_ms: float = None,
              extra: dict = None) -> None:
    event = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "event_type": f"s7comm_logo_{operation}",
        "protocol": "S7comm",
        "operation": operation,
        "address": address,
        "value": value,
        "status": status,
        "error": error,
        "duration_ms": duration_ms,
        # فرمت سازگار با پارسر
        "raw_output": f"{address} = {value}" if address else operation,
    }
    if extra:
        event.update(extra)
    logger.info(json.dumps(event, ensure_ascii=False))


class LoggedLogo(Logo):
    """Logo client که همه‌ی ارتباطات با PLC را لاگ می‌کند."""

    def connect(self, ip_address, tsap_snap7, tsap_logo, tcpport=102):
        t0 = time.perf_counter()
        try:
            result = super().connect(ip_address, tsap_snap7, tsap_logo, tcpport)
            log_event("connect", status="ok",
                      duration_ms=round((time.perf_counter() - t0) * 1000, 3),
                      extra={"ip": ip_address, "port": tcpport,
                             "tsap_local": hex(tsap_snap7),
                             "tsap_remote": hex(tsap_logo)})
            return result
        except Exception as e:
            log_event("connect", status="error", error=str(e),
                      extra={"ip": ip_address, "port": tcpport})
            raise

    def read(self, vm_address):
        t0 = time.perf_counter()
        try:
            value = super().read(vm_address)
            log_event("read", vm_address, value,
                      duration_ms=round((time.perf_counter() - t0) * 1000, 3))
            return value
        except Exception as e:
            log_event("read", vm_address, status="error", error=str(e))
            raise

    def write(self, vm_address, value):
        t0 = time.perf_counter()
        try:
            result = super().write(vm_address, value)
            log_event("write", vm_address, value,
                      duration_ms=round((time.perf_counter() - t0) * 1000, 3))
            return result
        except Exception as e:
            log_event("write", vm_address, value, status="error", error=str(e))
            raise

    def disconnect(self):
        result = super().disconnect()
        log_event("disconnect")
        return result