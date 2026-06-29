from fb_selenium import run_writeup_engine
from fb_selenium_image import run_image_engine

# =========================
# GLOBAL STOP FLAG
# =========================
stop_requested = False

# =========================
# STOP FUNCTION
# =========================
def stop_facebook_posting():

    global stop_requested

    stop_requested = True

# =========================
# START FUNCTION
# =========================
def start_facebook_posting(

    post_type,
    caption_text,
    selected_poster,
    log_callback

):

    global stop_requested

    stop_requested = False

    # =========================
    # DEBUG LOG
    # =========================
    log_callback(
        f"Selected Mode: {post_type}"
    )

    # Clean string
    post_type = post_type.strip()

    # =========================
    # WRITEUP ONLY
    # =========================
    if "Writeup" in post_type:

        log_callback(
            "Starting WRITEUP engine..."
        )

        run_writeup_engine(
            caption_text,
            log_callback,
            lambda: stop_requested
        )

    # =========================
    # IMAGE + CAPTION
    # =========================
    elif "Image + Caption" in post_type:

        log_callback(
            "Starting IMAGE + CAPTION engine..."
        )

        run_image_engine(
            caption_text,
            selected_poster,
            log_callback,
            lambda: stop_requested
        )

    # =========================
    # IMAGE ONLY
    # =========================
    elif "Image Only" in post_type:

        log_callback(
            "Starting IMAGE ONLY engine..."
        )

        run_image_engine(
            "",
            selected_poster,
            log_callback,
            lambda: stop_requested
        )

    # =========================
    # UNKNOWN MODE
    # =========================
    else:

        log_callback(
            f"Unknown mode selected: {post_type}"
        )
