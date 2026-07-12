# ============================================
# app_paths.py
# Centralized app/user data paths
# ============================================

import os
import shutil
import sys


APP_NAME = "Talent Reach"


def get_app_dir():
    if getattr(sys, "frozen", False):
        return os.path.dirname(sys.executable)

    return os.path.dirname(os.path.abspath(__file__))


def get_user_data_dir():
    local_app_data = os.environ.get("LOCALAPPDATA")

    if local_app_data:
        return os.path.join(local_app_data, APP_NAME)

    return os.path.join(
        os.path.expanduser("~"),
        "AppData",
        "Local",
        APP_NAME
    )


APP_DIR = get_app_dir()
USER_DATA_DIR = get_user_data_dir()

DEFAULT_SETTINGS = """# =========================
# FACEBOOK AUTOMATION SETTINGS
# =========================

BATCH_SIZE = 100
WAIT_BETWEEN_BATCHES = 10

GROUP_COOLDOWN_HOURS = 24
MAX_SCROLLS = 2

POST_SUCCESS_WAIT = 10
IMAGE_UPLOAD_WAIT = 10
POPUP_WAIT = 5
GROUP_LOAD_WAIT = 5

KEEP_TABS_OPEN = True

ENABLE_RANDOM_DELAYS = False
RANDOM_DELAY_MIN = 2
RANDOM_DELAY_MAX = 5

SUPPORT_REPORT_WEBHOOK_URL = ""
UPDATE_GITHUB_REPO = "parthsol6353/Talent-Reach-Downloads"
"""


def data_file(filename):
    return os.path.join(USER_DATA_DIR, filename)


def posters_dir():
    return os.path.join(USER_DATA_DIR, "posters")


def logs_dir():
    return os.path.join(USER_DATA_DIR, "logs")


def updates_dir():
    return os.path.join(USER_DATA_DIR, "updates")


def ensure_user_data():
    os.makedirs(USER_DATA_DIR, exist_ok=True)
    os.makedirs(posters_dir(), exist_ok=True)
    os.makedirs(logs_dir(), exist_ok=True)
    os.makedirs(updates_dir(), exist_ok=True)

    for filename in [
        "groups.txt",
        "settings.py",
        "post_history.json",
        "app_state.json"
    ]:
        source = os.path.join(APP_DIR, filename)
        destination = data_file(filename)

        if os.path.exists(source) and not os.path.exists(destination):
            shutil.copy2(source, destination)

    if not os.path.exists(data_file("groups.txt")):
        open(data_file("groups.txt"), "w").close()

    if not os.path.exists(data_file("settings.py")):
        with open(data_file("settings.py"), "w") as file:
            file.write(DEFAULT_SETTINGS)

    if not os.path.exists(data_file("post_history.json")):
        with open(data_file("post_history.json"), "w") as file:
            file.write("{}")

    if not os.path.exists(data_file("app_state.json")):
        with open(data_file("app_state.json"), "w") as file:
            file.write("{}")

    source_posters = os.path.join(APP_DIR, "posters")

    if os.path.isdir(source_posters):
        for poster in os.listdir(source_posters):
            source = os.path.join(source_posters, poster)
            destination = os.path.join(posters_dir(), poster)

            if os.path.isfile(source) and not os.path.exists(destination):
                shutil.copy2(source, destination)

    if USER_DATA_DIR not in sys.path:
        sys.path.insert(0, USER_DATA_DIR)

    return USER_DATA_DIR
