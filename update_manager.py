import json
import os
import re
import urllib.request

from app_paths import updates_dir
from version import APP_VERSION, GITHUB_REPO

OLD_PRIVATE_REPO = "parthsol6353/Talent-Reach"


def get_update_repo():
    env_repo = os.environ.get("TALENT_REACH_UPDATE_REPO", "").strip()

    if env_repo:
        return env_repo

    try:
        import settings

        repo = str(
            getattr(settings, "UPDATE_GITHUB_REPO", GITHUB_REPO)
        ).strip().strip('"').strip("'") or GITHUB_REPO

        if repo == OLD_PRIVATE_REPO:
            return GITHUB_REPO

        return repo

    except Exception:
        return GITHUB_REPO


def _version_tuple(version):
    numbers = re.findall(r"\d+", version or "")
    return tuple(int(number) for number in numbers[:3])


def _request_json(url):
    request = urllib.request.Request(
        url,
        headers={
            "Accept": "application/vnd.github+json",
            "User-Agent": "Talent-Reach-Updater"
        }
    )

    with urllib.request.urlopen(request, timeout=20) as response:
        return json.loads(response.read().decode("utf-8"))


def check_for_update():
    update_repo = get_update_repo()
    release = _request_json(
        f"https://api.github.com/repos/{update_repo}/releases/latest"
    )

    latest_version = str(release.get("tag_name", "")).lstrip("v")
    current_version = APP_VERSION.lstrip("v")
    is_newer = _version_tuple(latest_version) > _version_tuple(current_version)
    installer_asset = None

    for asset in release.get("assets", []):
        name = asset.get("name", "")

        if name.lower().endswith(".exe") and "setup" in name.lower():
            installer_asset = asset
            break

    return {
        "is_newer": is_newer,
        "current_version": current_version,
        "latest_version": latest_version,
        "release_url": release.get("html_url", ""),
        "release_notes": release.get("body", ""),
        "asset_name": installer_asset.get("name", "") if installer_asset else "",
        "asset_url": installer_asset.get("browser_download_url", "") if installer_asset else "",
        "update_repo": update_repo
    }


def download_update_installer(update_info, progress_callback=None):
    asset_url = update_info.get("asset_url")

    if not asset_url:
        raise ValueError("No installer asset found in the latest GitHub release.")

    os.makedirs(updates_dir(), exist_ok=True)
    filename = update_info.get("asset_name") or "TalentReachSetup.exe"
    destination = os.path.join(updates_dir(), filename)

    request = urllib.request.Request(
        asset_url,
        headers={
            "User-Agent": "Talent-Reach-Updater"
        }
    )

    with urllib.request.urlopen(request, timeout=60) as response:
        total_size = int(response.headers.get("Content-Length") or 0)
        downloaded = 0

        with open(destination, "wb") as file:
            while True:
                chunk = response.read(1024 * 256)

                if not chunk:
                    break

                file.write(chunk)
                downloaded += len(chunk)

                if progress_callback and total_size:
                    progress_callback(downloaded, total_size)

    return destination
