# ============================================
# chrome_driver.py
# Shared Chrome setup for Selenium engines
# ============================================

import os

from selenium import webdriver
from selenium.common.exceptions import NoSuchDriverException, WebDriverException
from selenium.webdriver.chrome.service import Service


CHROME_PROFILE_DIR = os.environ.get(
    "TALENT_REACH_CHROME_PROFILE",
    r"C:\selenium_profile"
)


def build_chrome_options():
    options = webdriver.ChromeOptions()

    options.add_argument("--start-maximized")
    options.add_argument(fr"--user-data-dir={CHROME_PROFILE_DIR}")

    options.add_experimental_option(
        "excludeSwitches",
        ["enable-automation"]
    )

    options.add_experimental_option(
        "useAutomationExtension",
        False
    )

    return options


def create_chrome_driver(log_callback=None):
    try:
        return webdriver.Chrome(
            service=Service(),
            options=build_chrome_options()
        )

    except (NoSuchDriverException, WebDriverException) as e:
        message = (
            "Unable to start Chrome automatically. Please make sure Google "
            "Chrome is installed and updated. This app uses Selenium Manager "
            "to fetch the matching ChromeDriver, so the first run may need "
            "internet access if the correct driver is not already cached."
        )

        if log_callback:
            log_callback(message)
            log_callback(f"Chrome error details: {e}")

        raise RuntimeError(message) from e
