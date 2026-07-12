import hashlib
import os
import platform
import socket
import traceback
from datetime import datetime

from app_paths import logs_dir
from version import APP_VERSION


def _format_exception(error):
    if error is None:
        return "No exception attached."

    return "".join(
        traceback.format_exception(
            type(error),
            error,
            error.__traceback__
        )
    )


def create_error_report(error=None, context="General", extra_details=None):
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    exception_text = _format_exception(error)
    extra_details = extra_details or {}

    seed = f"{timestamp}|{context}|{exception_text}"
    error_code = "TR-" + hashlib.sha1(seed.encode("utf-8", errors="replace")).hexdigest()[:8].upper()

    lines = [
        f"Error Code: {error_code}",
        f"Time: {timestamp}",
        f"App Version: {APP_VERSION}",
        f"Context: {context}",
        f"Computer: {socket.gethostname()}",
        f"Windows User: {os.environ.get('USERNAME', 'Unknown')}",
        f"OS: {platform.platform()}",
        f"Python: {platform.python_version()}",
        ""
    ]

    if extra_details:
        lines.append("Details:")

        for key, value in extra_details.items():
            lines.append(f"- {key}: {value}")

        lines.append("")

    lines.extend(
        [
            "Traceback:",
            exception_text
        ]
    )

    report_text = "\n".join(lines)
    os.makedirs(logs_dir(), exist_ok=True)

    filename = f"error_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{error_code}.txt"
    report_path = os.path.join(logs_dir(), filename)

    with open(report_path, "w", encoding="utf-8") as file:
        file.write(report_text)

    return {
        "code": error_code,
        "path": report_path,
        "text": report_text
    }
