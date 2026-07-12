# ============================================
# fb_selenium_image.py
# IMAGE ENGINE - OLD POSTING LOGIC
# ============================================

from datetime import datetime, timedelta
import json
import os
import time

from selenium.webdriver.common.by import By

from app_paths import data_file, ensure_user_data
from chrome_driver import create_chrome_driver

ensure_user_data()

from settings import *


def run_image_engine(
    caption_text,
    selected_poster,
    log_callback,
    stop_check
):
    log_callback("IMAGE ENGINE STARTED")

    groups_file = data_file("groups.txt")

    with open(groups_file, "r") as file:
        groups = [
            line.strip().rstrip("/")
            for line in file.readlines()
            if line.strip()
        ]

    history_file = data_file("post_history.json")

    if not os.path.exists(history_file):
        with open(history_file, "w") as f:
            json.dump({}, f)

    with open(history_file, "r") as f:
        post_history = json.load(f)

    image_path = os.path.abspath(selected_poster)

    driver = create_chrome_driver(log_callback)

    try:
        driver.get("https://www.facebook.com")
        time.sleep(5)

        for batch_start in range(0, len(groups), BATCH_SIZE):
            current_batch = groups[
                batch_start:batch_start + BATCH_SIZE
            ]

            log_callback(
                f"Starting Batch {(batch_start // BATCH_SIZE) + 1}"
            )

            for index, group in enumerate(current_batch):
                group = group.strip().rstrip("/")

                if stop_check():
                    log_callback("Automation stopped.")
                    return

                try:
                    if group in post_history:
                        last_post_time = datetime.strptime(
                            post_history[group],
                            "%Y-%m-%d %H:%M:%S"
                        )

                        cooldown_time = last_post_time + timedelta(
                            hours=GROUP_COOLDOWN_HOURS
                        )

                        if datetime.now() < cooldown_time:
                            log_callback(
                                f"Skipped due to cooldown: {group}"
                            )
                            continue

                    log_callback(f"Opening Group: {group}")

                    if batch_start == 0 and index == 0:
                        driver.get(group)
                    else:
                        driver.execute_script(
                            "window.open(arguments[0], '_blank');",
                            group
                        )

                        driver.switch_to.window(
                            driver.window_handles[-1]
                        )

                    time.sleep(GROUP_LOAD_WAIT)

                    clicked = False

                    for _ in range(MAX_SCROLLS):
                        buttons = driver.find_elements(
                            By.XPATH,
                            "//div[@role='button']"
                        )

                        for button in buttons:
                            try:
                                text = button.text.lower()

                                if "write something" in text:
                                    driver.execute_script(
                                        "arguments[0].click();",
                                        button
                                    )

                                    clicked = True
                                    log_callback("Create post clicked.")
                                    break

                            except Exception:
                                pass

                        if clicked:
                            break

                        driver.execute_script("window.scrollBy(0,400);")
                        time.sleep(3)

                    if not clicked:
                        log_callback("Create post not found.")
                        continue

                    time.sleep(POPUP_WAIT)

                    upload_inputs = driver.find_elements(
                        By.XPATH,
                        "//div[@role='dialog']//input[@type='file']"
                    )

                    real_input = None

                    for upload in upload_inputs:
                        try:
                            accept = upload.get_attribute("accept")

                            if accept and "image" in accept.lower():
                                real_input = upload
                                break

                        except Exception:
                            pass

                    if not real_input:
                        log_callback("Image upload input not found.")
                        continue

                    real_input.send_keys(image_path)

                    log_callback("Uploading image...")

                    time.sleep(IMAGE_UPLOAD_WAIT)

                    active_element = driver.switch_to.active_element

                    if caption_text:
                        active_element.send_keys(caption_text)

                    time.sleep(3)

                    post_buttons = driver.find_elements(
                        By.XPATH,
                        "//span[text()='Post']"
                    )

                    if not post_buttons:
                        log_callback("Post button not found.")
                        continue

                    driver.execute_script(
                        "arguments[0].click();",
                        post_buttons[-1]
                    )

                    log_callback("Post button clicked.")

                    time.sleep(15)

                    post_history[group] = datetime.now().strftime(
                        "%Y-%m-%d %H:%M:%S"
                    )

                    with open(history_file, "w") as f:
                        json.dump(
                            post_history,
                            f,
                            indent=4
                        )

                    log_callback(
                        "Post uploaded. Verify manually from open tabs."
                    )

                    time.sleep(POST_SUCCESS_WAIT)

                except Exception as e:
                    log_callback(f"Error: {e}")
                    continue

            if batch_start + BATCH_SIZE < len(groups):
                log_callback(
                    f"Waiting {WAIT_BETWEEN_BATCHES // 60} minutes before next batch..."
                )

                time.sleep(WAIT_BETWEEN_BATCHES)

        log_callback("All batches completed.")

        if KEEP_TABS_OPEN:
            log_callback("Browser kept open for verification.")

    finally:
        if not KEEP_TABS_OPEN:
            driver.quit()
