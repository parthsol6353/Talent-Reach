import hashlib
import json
import os
import platform
import socket
import traceback
import urllib.request
from datetime import datetime

from app_paths import ensure_user_data, logs_dir
from version import APP_VERSION

ensure_user_data()


def get_support_report_webhook_url():
    env_url = os.environ.get("TALENT_REACH_REPORT_URL", "").strip()

    if env_url:
        return env_url

    try:
        import settings

        return str(
            getattr(settings, "SUPPORT_REPORT_WEBHOOK_URL", "")
        ).strip().strip('"').strip("'")

    except Exception:
        return ""


def submit_error_report(report):
    webhook_url = get_support_report_webhook_url()

    if not webhook_url:
        return {
            "submitted": False,
            "message": "Google Sheets report URL is not configured."
        }

    payload = {
        "error_code": report.get("code", ""),
        "app_version": APP_VERSION,
        "report_path": report.get("path", ""),
        "report_text": report.get("text", "")
    }

    request = urllib.request.Request(
        webhook_url,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            "User-Agent": "Talent-Reach-Support"
        },
        method="POST"
    )

    try:
        with urllib.request.urlopen(request, timeout=8) as response:
            response_text = response.read().decode("utf-8", errors="replace")

        return {
            "submitted": True,
            "message": response_text or "Report submitted."
        }

    except Exception as e:
        return {
            "submitted": False,
            "message": str(e)
        }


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


def create_error_report(error=None, context="General", extra_details=None, submit=True):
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

    report = {
        "code": error_code,
        "path": report_path,
        "text": report_text
    }

    if submit:
        submission = submit_error_report(report)
        report["submitted"] = submission["submitted"]
        report["submission_message"] = submission["message"]
    else:
        report["submitted"] = False
        report["submission_message"] = "Not sent automatically."

    return report
