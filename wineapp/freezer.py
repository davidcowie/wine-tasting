"""

Freezer needs the paths to end with a trailing /
otherwise won't create a route/index.html page
"""
import os
import pandas as pd
from flask_frozen import Freezer

from app import app
from app import BASE_DIR, DATA_DIR, slugify


# -------------------------------------------------------------------
# Paths
# -------------------------------------------------------------------
# BASE_DIR = os.path.dirname(os.path.abspath(__file__))
# DATA_DIR = os.path.join(BASE_DIR, "data", "test")
BUILD_DIR = os.path.join(BASE_DIR, "build")


# -------------------------------------------------------------------
# Flask-Frozen configuration
# -------------------------------------------------------------------
app.config["FREEZER_DESTINATION"] = BUILD_DIR
app.config["FREEZER_REMOVE_EXTRA_FILES"] = True

# Optional but helpful
app.config["FREEZER_RELATIVE_URLS"] = True  # better for double-clicking index.html

# Can do this to ignore certain endpoints
# These both don't work
# app.config["FREEZER_IGNORE_ENDPOINTS"] = ["manage_reveal", "submit_form_blank", "submit_for_user", "submit_form"]
app.config['FREEZER_IGNORE'] = [
    '/submit',
    '/submit_user',
    '/thanks',
    '/manage_reveal',
]

freezer = Freezer(app, with_no_argument_rules=False, log_url_for=False)


@freezer.register_generator
def index():
    yield "/"


@freezer.register_generator
def static_pages():
    yield "/awards/"

# -------------------------------------------------------------------
# URL generators for dynamic routes
# -------------------------------------------------------------------


@freezer.register_generator
def taster_page():
    """
    Generates /taster/<taster_name>/index.html for every taster
    """
    responses_path = os.path.join(DATA_DIR, "responses.csv")
    responses = pd.read_csv(responses_path)

    for name in responses["name"].dropna().unique():
        # yield {"taster_name": name}
        yield {"taster_slug": slugify(name)}


@freezer.register_generator
def wine_page():
    """
    Generates /wine/<letter>/index.html for every wine letter
    """
    details_path = os.path.join(DATA_DIR, "wine_details.csv")
    details = pd.read_csv(details_path)

    for letter in details["Letter"].dropna().unique():
        yield {"letter": letter}


# -------------------------------------------------------------------
# Run freezer
# -------------------------------------------------------------------
if __name__ == "__main__":
    print("Freezing site...")
    freezer.freeze()
    print(f"Static site generated in: {BUILD_DIR}")

    from pathlib import Path
    with open("combined.html", "w", encoding="utf-8") as outfile:
        directory_path = Path(BUILD_DIR)

        files_list = list(directory_path.rglob(f'*.html'))

        for file_path in files_list:
            if file_path.is_file():
                with open(file_path, encoding="utf-8") as infile:
                    outfile.write(infile.read())
                    outfile.write("<hr>")  # separate pages

