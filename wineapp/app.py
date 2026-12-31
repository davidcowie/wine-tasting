import sys
import os

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
from flask import Flask, render_template
import pandas as pd
import os
import json
import numpy as np

from analysis.generate_analysis import run_analysis

from flask import session

app = Flask(__name__)

app.secret_key = "some_secret_key_for_sessions"  # required for session

BASE_DIR = os.path.dirname(__file__)
BASE_DATA_DIR = os.path.join(BASE_DIR, "..", "data")

# This would change per-event
DATA_SUBFOLDER = "test3"
# DATA_SUBFOLDER = "first_wine_mixer"
DATA_DIR = os.path.join(BASE_DATA_DIR, DATA_SUBFOLDER)


RESPONSES_FILE = os.path.join(DATA_DIR, "responses.csv")
WINES_FILE = os.path.join(DATA_DIR, "wines.csv")
SCORES_OUT = os.path.join(DATA_DIR, "wine_score_summary.csv")
COMMENTS_OUT = os.path.join(DATA_DIR, "wine_comments_summary.csv")
VARIANCE_OUT = os.path.join(DATA_DIR, "wine_variability.csv")
TASTER_STATS_OUT = os.path.join(DATA_DIR, "taster_stats.json")
OVERALL_OUT = os.path.join(DATA_DIR, "overall_stats.json")
WINE_DETAILS_OUT = os.path.join(DATA_DIR, "wine_details.csv")

REVEALED_FILE = os.path.join(DATA_DIR, "revealed.json")
SETTINGS_FILE = os.path.join(DATA_DIR, "settings.json")


def load_json(path):
    with open(path) as f:
        return json.load(f)


def load_wines():
    """Load the wine mapping file (Letter -> Name, Year, Price)."""
    return pd.read_csv(WINES_FILE)


def load_revealed():
    with open(REVEALED_FILE) as f:
        return json.load(f)


def save_revealed(revealed):
    with open(REVEALED_FILE, "w") as f:
        json.dump(revealed, f, indent=2)

def load_settings():
    with open(SETTINGS_FILE) as f:
        return json.load(f)
def save_settings(settings):
    with open(SETTINGS_FILE, "w") as f:
        json.dump(settings, f, indent=2)


def set_wine_display_field(df):
    # Handle the name revealing
    revealed = load_revealed()

    # Add a display column: either Letter or Wine Name if revealed
    df["Wine Display"] = df.apply(
        lambda r: r["Wine Name"] if revealed.get(r["Letter"], False) else r["Letter"],
        axis=1
    )
    return df


import re

def slugify(text: str) -> str:
    text = text.strip().lower()
    text = re.sub(r"[^\w\s-]", "", text)
    text = re.sub(r"[\s]+", "-", text)
    return text

app.jinja_env.globals["slugify"] = slugify

@app.route("/")
def index():
    scores = pd.read_csv(os.path.join(DATA_DIR, "wine_score_summary.csv"))
    variability = pd.read_csv(os.path.join(DATA_DIR, "wine_variability.csv"))
    responses = pd.read_csv(os.path.join(DATA_DIR, "responses.csv"))

    tasters = sorted(responses["name"].unique())

    # Join variability into scores
    merged = scores.merge(variability, on=["Letter", "Wine Name"])

    # Most divisive (highest STD)
    most_divisive = merged.sort_values("STD", ascending=False)

    set_wine_display_field(scores)
    set_wine_display_field(most_divisive)

    return render_template(
        "index.html",
        scores=scores.sort_values("Rank"),
        most_divisive=most_divisive,
        tasters=tasters
    )


# @app.route("/taster/<taster_name>")
# def taster_page(taster_name):
# Ending with a trailing slash is needed for flask-freeze
@app.route("/taster/<taster_slug>/")
def taster_page(taster_slug):
    responses = pd.read_csv(os.path.join(DATA_DIR, "responses.csv"))
    wines = pd.read_csv(os.path.join(DATA_DIR, "wines.csv"))
    wines["Letter"] = wines["Letter"].str.upper()
    stats = load_json(os.path.join(DATA_DIR, "taster_stats.json"))
    overall = load_json(os.path.join(DATA_DIR, "overall_stats.json"))

    if os.path.exists(os.path.join(DATA_DIR, "taster_ai_briefs.json")):
        taster_ai_brief = load_json(os.path.join(DATA_DIR, "taster_ai_briefs.json"))
    else:
        taster_ai_brief = None


    # Build slug -> name lookup
    responses["slug"] = responses["name"].apply(slugify)
    raw = responses[responses["slug"] == taster_slug]
    row = raw.iloc[0]
    # print(row)
    # print(type(row))
    if row.empty:
        return f"<h1>No taster named {taster_slug}</h1>", 404
    # Grab the taster_name
    taster_name = row["name"]

    rating_cols = [c for c in responses.columns if len(c) == 1 and c.isalpha()]

    t_rows = []
    for letter in rating_cols:
        raw_score = row[letter]
        # print(raw_score)
        # print(type(raw_score))
        # print(row.get(f"{letter} Comments"))

        # Convert numeric-looking values to float, keep DNT as string
        try:
            score = float(raw_score)
        except (ValueError, TypeError):
            score = "DNT"

        comment_col = f"{letter} Comments"
        comment = row.get(comment_col)

        t_rows.append({
            "Letter": letter,
            "Score": score,
            "TasterComment": comment,
        })
    df = pd.DataFrame(t_rows)

    df = df.merge(wines, on="Letter", how="left")

    # Merge wine average scores
    wine_avg_df = pd.DataFrame(overall["wine_avg"])[["Letter", "Score"]]
    wine_avg_df = wine_avg_df.rename(columns={"Score": "WineAvg"})
    df = df.merge(wine_avg_df, on="Letter", how="left")

    # Handle the name revealing
    set_wine_display_field(df)

    # taster stats
    tstats = stats[taster_name]

    # print(df)
    # Check if taster has an image
    image_path = os.path.join(
        app.static_folder,
        "tasters",
        f"{taster_name}.jpg"
    )
    has_image = os.path.exists(image_path)

    return render_template(
        "taster.html",
        taster_name=taster_name,
        table=df,
        stats=tstats,
        global_avg=overall["global_avg"],
        has_image=has_image,
    )


@app.route("/wine/<letter>/")
def wine_page(letter):
    letter = letter.upper()
    details = pd.read_csv(os.path.join(DATA_DIR, "wine_details.csv"))
    variability = pd.read_csv(os.path.join(DATA_DIR, "wine_variability.csv"))
    scores = pd.read_csv(os.path.join(DATA_DIR, "wine_score_summary.csv"))

    subset = details[details["Letter"] == letter]
    if subset.empty:
        return f"Unknown wine letter {letter}", 404

    # Handle for the keys that are in here
    # wine_info = subset.iloc[0][["Wine Name", "Grape", "Year", "Price", "ABV"]].to_dict()
    # Just include all, on front end I can handle display
    wine_info = subset.iloc[0].to_dict()
    comments = subset.dropna(subset=["Comment"])["Comment"].tolist()

    wine_var = variability[variability["Letter"] == letter].iloc[0]["STD"]
    wine_avg = scores[scores["Letter"] == letter].iloc[0]["Score"]

    # Handle the name revealing
    revealed = load_revealed()
    wine_info["Wine Display"] = wine_info["Wine Name"] if revealed.get(letter, False) else letter

    return render_template(
        "wine.html",
        letter=letter,
        wine_info=wine_info,
        scores=subset,
        avg=wine_avg,
        variability=float(wine_var),
        comments=comments
    )


from flask import jsonify

# New version with a simple password
MANAGE_PASSWORD = "secretpassword"
from flask import request, redirect, url_for, flash


@app.route("/manage_reveal", methods=["GET", "POST"])
def manage_reveal():
    # Handle login submission
    if request.method == "POST" and "password" in request.form:
        password = request.form.get("password")
        if password != MANAGE_PASSWORD:
            flash("Incorrect password!")
            return redirect(url_for("manage_reveal"))
        session["logged_in"] = True
        return redirect(url_for("manage_reveal"))

    # If not logged in, show login page
    if not session.get("logged_in"):
        return render_template("manage_reveal_login.html")

    # At this point, user is logged in
    # Handle toggle ignore submission
    if request.method == "POST" and "toggle_ignore" in request.form:
        settings = load_settings()
        settings["ignore_submissions"] = not settings.get("ignore_submissions", False)
        save_settings(settings)
        flash(f"Submissions are now {'ignored' if settings['ignore_submissions'] else 'accepted'}")

    # Load current state for page
    revealed = load_revealed()
    letters = [{"letter": k, "revealed": v} for k, v in revealed.items()]
    settings = load_settings()
    ignore = settings.get("ignore_submissions", False)

    return render_template("manage_reveal.html", letters=letters, ignore=ignore)


@app.route("/reveal/<letter>", methods=["POST"])
def reveal_wine(letter):
    letter = letter.upper()
    revealed = load_revealed()
    if letter in revealed:
        revealed[letter] = True
        save_revealed(revealed)
        return jsonify({"success": True, "letter": letter})
    else:
        return jsonify({"success": False, "error": "Invalid letter"}), 400


@app.route("/toggle_reveal/<letter>", methods=["POST"])
def toggle_reveal(letter):
    letter = letter.upper()
    revealed = load_revealed()
    if letter in revealed:
        revealed[letter] = not revealed[letter]  # toggle
        save_revealed(revealed)
        return jsonify({"success": True, "letter": letter, "revealed": revealed[letter]})
    else:
        return jsonify({"success": False, "error": "Invalid letter"}), 400

@app.route("/generate_briefs", methods=["POST"])
def generate_briefs():
    try:
        # TODO: Run the AI chatbot stuff..
        # Write to a separate file.
        # Then need it to be opened for the taster page

        stats = load_json(os.path.join(DATA_DIR, "taster_stats.json"))

        for taster, df_t in merged.groupby("Taster"):
            # print(df_t)

            # Collect only scored wines for a user
            # remove NaN scores (DNT values)
            scored = df_t.dropna(subset=["Score"])
        comments_series = scored["Comment"].dropna().astype(str).str.strip()
        # Convert to a list
        comments_list = comments_series.tolist()
        from analysis.comment_analysis import build_taster_prompt
        for taster, taster_stats in stats.items():
            taster_blurb_prompt = build_taster_prompt(taster, comments_list, stats[taster])
            print(taster_blurb_prompt)

        return {"status": "ok", "message": "Data updated successfully!"}, 200

    except Exception as e:
        return {"status": "error", "message": str(e)}, 500




@app.route("/awards/")
def awards():
    stats = load_json(os.path.join(DATA_DIR, "taster_stats.json"))

    # Fun generated awards
    awards = []
    # Most Generous
    gen = max(stats.items(), key=lambda x: x[1]["average"])
    awards.append(("Most Generous Taster", gen[0]))

    # Harsh Critic
    harsh = min(stats.items(), key=lambda x: x[1]["average"])
    awards.append(("Harshest Critic", harsh[0]))

    # Most Consistent (lowest std)
    consistent = min(stats.items(), key=lambda x: x[1]["std"])
    awards.append(("Most Consistent Palate", consistent[0]))

    # Most Unpredictable
    wild = max(stats.items(), key=lambda x: x[1]["std"])
    awards.append(("Most Unpredictable Taster", wild[0]))

    talkative = max(stats.items(), key=lambda x: x[1]["total_comment_chars"])
    awards.append(("Most Talkative  Taster", f"{talkative[0]} - {talkative[1]['total_comment_words']} words"))

    silent = min(stats.items(), key=lambda x: x[1]["total_comment_chars"])
    awards.append(("Most Silent Taster", f"{silent[0]} - {silent[1]['total_comment_words']} words"))

    # Sweet tooth
    sweet = max(stats.items(), key=lambda x: x[1]["flavor_data"]["sweet_count"])
    # print(sweet)
    if sweet[1]["flavor_data"]["sweet_count"] > 0:
        awards.append(("Sweet Tooth", sweet[0]))

    # Most Contrarian Taster
    contrarian = max(stats.items(), key=lambda x: x[1].get("contrarian_score", 0))
    # Just show it anyway
    # if contrarian[1]["contrarian_score"] > 0.5:
    awards.append(("Most Contrarian", contrarian[0]))
    # Most Price-Blind Taster
    price_blind = min(
        (t for t in stats.items() if t[1].get("price_correlation") is not None),
        key=lambda x: abs(x[1]["price_correlation"])
    )
    awards.append(("Most Price-Blind Taster", price_blind[0]))

    luxury_biased = max((t for t in stats.items() if t[1].get("price_correlation") is not None),
        key=lambda x: x[1]["price_correlation"])
    awards.append(("Most Luxury biased Taster", luxury_biased[0]))

    bargain_hunter = min((t for t in stats.items() if t[1].get("price_correlation") is not None),
        key=lambda x: x[1]["price_correlation"])
    awards.append(("Enjoyed the cheapest wines the most", bargain_hunter[0]))


    return render_template("awards.html", awards=awards)


import time
import csv
### Submitting Data ###

@app.route("/submit", methods=["GET"])
def submit_form_blank():
    # No name yet -> ask for name only
    return render_template("enter_name.html")


@app.route("/submit_user")
def submit_user():
    name = request.args.get("name", "").strip()
    if not name:
        return redirect(url_for("submit_form_blank"))
    return redirect(url_for("submit_for_user", taster=name))


@app.route("/submit/<taster>", methods=["GET"])
def submit_for_user(taster):
    wines = load_wines()
    letters = sorted(wines["Letter"].unique())
    return render_template("submit.html", taster=taster, letters=letters)


@app.route("/submit", methods=["GET"])
def submit_form():
    # Load wine letters dynamically (A–G) from your wines.csv
    wines = load_wines()  # you should already have this function
    letters = sorted(wines["Letter"].unique())
    return render_template("submit.html", letters=letters)


@app.route("/submit/<taster>", methods=["POST"])
def submit_data(taster):
    settings = load_settings()
    if settings.get("ignore_submissions", False):
        return "Submissions are temporarily disabled.", 403
    timestamp = time.strftime("%Y-%m-%d %H:%M:%S")

    # Load existing responses
    if os.path.exists(RESPONSES_FILE):
        df = pd.read_csv(RESPONSES_FILE)
        # Remove any previous submission by this taster
        df = df[df['name'] != taster]
    else:
        df = pd.DataFrame()

    # Prepare new row
    row = {"Timestamp": timestamp, "name": taster}
    wines = load_wines()  # your existing function
    letters = sorted(wines["Letter"].unique())

    for letter in letters:
        dnt = request.form.get(f"dnt_{letter}")
        if dnt:
            row[letter] = "DNT"
        else:
            row[letter] = request.form.get(letter, "").strip()
        row[f"{letter} Comments"] = request.form.get(f"{letter}_Comments", "").strip()

    # Append new row
    df = pd.concat([df, pd.DataFrame([row])], ignore_index=True)

    # Save updated CSV
    df.to_csv(RESPONSES_FILE, index=False)

    # Re-run and generate the analysis
    run_analysis(DATA_SUBFOLDER)

    # Redirect directly to the taster’s personal page
    return redirect(url_for("taster_page", taster_name=taster))





@app.route("/thanks/")
def thanks():
    return render_template("thanks.html")


"""

App Flow:


Idea if don't want to fill out the 'users' ahead of time.
Users should be sent to:

http://<your-ip>:8000/submit
http://127.0.0.1:8000/submit

first. This will have them fill out the form

That sets the users. Then they can go to the normal pages.

Other thought was to pre-enter the 'tasters', then have a form button on each of their pages.
Didn't do that because then would have to hide more data on the other pages.
But could be nice to already set the 'tasters', then could have a dropdown to select your name, then get the form.
Might try that, cause then would be easier to get pics of people to show up.

"""



if __name__ == "__main__":

    # import argparse
    # Could use cmd line option to set the path to ingest
    # DATA_DIR = os.path.join(BASE_DATA_DIR, "test")

    ## Create any starting semi-derived files
    # Create initial `revealed` file with everything hidden
    wines = load_wines()
    letters = sorted(wines["Letter"].unique())
    initial_revealed = {l: False for l in letters}
    save_revealed(initial_revealed)

    settings_defaults = {
        "ignore_submissions": False
    }

    save_settings(settings_defaults)


    # Run analysis initially and generate the analysis
    # TODO: Check that it works without any actual data
    # Should I make the empty file if it doesn't exist?
    # Think the other pages will not work if none of the other files exist
    # but also, no one will be on the other pages until at least one is submitted
    if os.path.exists(RESPONSES_FILE):
        run_analysis(DATA_SUBFOLDER)


    # Run on all network interfaces so anyone on wifi can access
    app.run(host="0.0.0.0", port=8000, debug=True)
