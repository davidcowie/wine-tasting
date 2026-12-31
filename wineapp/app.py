import sys
import os

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
from flask import Flask, render_template, send_file, abort
import pandas as pd
import os
import json
import csv
import threading
from functools import wraps
from datetime import date, time as clock_time

from analysis.generate_analysis import run_analysis
from event_config import get_event_name
from wine_data import normalize_grape
from wineapp.keepsakes import render_card, number
from io import BytesIO
import math

from flask import session

app = Flask(__name__)

APP_NAME = "Cowalina Wine Mixer"
app.secret_key = "some_secret_key_for_sessions"  # required for session

BASE_DIR = os.path.dirname(__file__)
BASE_DATA_DIR = os.path.join(BASE_DIR, "..", "data")

# This would change per-event
DATA_SUBFOLDER = get_event_name()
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
    wines = pd.read_csv(WINES_FILE)
    if "Grape" in wines:
        wines["Grape"] = wines["Grape"].map(normalize_grape)
    return wines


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


def load_tasting_details():
    """Load optional tasting metadata from the selected event folder."""
    path = os.path.join(DATA_DIR, "tasting_details.json")
    if not os.path.exists(path):
        return {"date": "", "time": "", "description": ""}
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def save_tasting_details(details):
    os.makedirs(DATA_DIR, exist_ok=True)
    with open(os.path.join(DATA_DIR, "tasting_details.json"), "w", encoding="utf-8") as f:
        json.dump(details, f, indent=2, ensure_ascii=False)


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

# Serialize CSV writes and publication in the local, single-process server.
event_write_lock = threading.RLock()


def serialized_event_write(fn):
    @wraps(fn)
    def wrapped(*args, **kwargs):
        with event_write_lock:
            return fn(*args, **kwargs)
    return wrapped


def event_state():
    settings = load_settings()
    # Existing events with responses remain published.
    return settings.get("event_state", "published" if has_responses() else "setup")


def awards_revealed():
    """Awards have their own host-controlled reveal, independent of wine names."""
    return bool(load_settings().get("awards_revealed", False))


def all_wine_names_revealed():
    """Check every configured wine, including letters missing from revealed.json."""
    if not os.path.exists(WINES_FILE) or not os.path.exists(REVEALED_FILE):
        return False
    letters = load_wines()["Letter"].dropna().unique()
    revealed = load_revealed()
    return bool(len(letters)) and all(revealed.get(letter, False) for letter in letters)


def results_navigation(stage):
    """Build navigation only for published results pages."""
    if stage not in {"published", "completed"} or request.endpoint not in {
        "index", "wine_page", "taster_page", "awards"
    }:
        return None
    revealed = load_revealed()
    wines = load_wines().sort_values("Letter") if os.path.exists(WINES_FILE) else pd.DataFrame()
    wine_links = []
    if not wines.empty:
        for _, wine in wines.iterrows():
            letter = str(wine["Letter"]).upper()
            label = f'{letter} · {wine["Wine Name"]}' if revealed.get(letter) else letter
            wine_links.append({"letter": letter, "label": label})
    taster_links = []
    if os.path.exists(RESPONSES_FILE):
        responses = pd.read_csv(RESPONSES_FILE)
        for name in sorted(responses["name"].dropna().astype(str).unique(), key=str.casefold):
            taster_links.append({"name": name, "slug": slugify(name)})
    return {"wines": wine_links, "tasters": taster_links}


# Make the event stage, title and results navigation available to the shared layout.
@app.context_processor
def site_navigation():
    stage = event_state()
    return {"site_stage": stage, "site_app_name": APP_NAME, "site_tasting_name": tasting_name(),
            "results_nav": results_navigation(stage), "awards_revealed": awards_revealed(),
            "wine_names_revealed": stage in {"published", "completed"} and all_wine_names_revealed()}


@app.before_request
def route_event_stage():
    if request.endpoint in {"index", "taster_page", "wine_page", "awards", "event_keepsake", "taster_keepsake"}:
        if event_state() not in {"published", "completed"}:
            return redirect(url_for("waiting"))


@app.route("/waiting/")
def waiting():
    if event_state() in {"published", "completed"}:
        return redirect(url_for("index"))
    return render_template("waiting.html", state=event_state())


@app.route("/")
def index():
    if not os.path.exists(SCORES_OUT) or not os.path.exists(RESPONSES_FILE):
        return render_template("event_pending.html", has_wines=os.path.exists(WINES_FILE))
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
    wines = load_wines()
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
    if raw.empty:
        return f"<h1>No taster named {taster_slug}</h1>", 404
    row = raw.iloc[0]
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
    wine_labels = {
        row["Letter"]: f'{row["Wine Display"]} - {row["Letter"]}'
        if row["Wine Display"] != row["Letter"] else row["Letter"]
        for _, row in df.iterrows()
    }

    # taster stats
    tstats = stats[taster_name]
    if not tstats.get("personality"):
        tstats["personality"] = ["Tasting participant"]
    revealed = load_revealed()
    for pick in ("top_pick", "bottom_pick"):
        if tstats.get(pick):
            item = tstats[pick]
            item["Wine Display"] = item["Wine Name"] if revealed.get(item["Letter"], False) else item["Letter"]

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
        wine_labels=wine_labels,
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
    wine_info["Grape"] = normalize_grape(wine_info.get("Grape"))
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

    state = event_state()
    revealed = load_revealed()
    letters = [{"letter": k, "revealed": v} for k, v in revealed.items()]
    return render_template("manage_reveal.html", letters=letters, state=state,
                           response_count=response_count(), has_wines=os.path.exists(WINES_FILE),
                           awards_revealed=awards_revealed())


def response_count():
    if not has_responses():
        return 0
    with open(RESPONSES_FILE, newline="", encoding="utf-8-sig") as f:
        return sum(1 for _ in csv.DictReader(f))


@app.route("/host/event/<action>", methods=["POST"])
@serialized_event_write
def change_event_state(action):
    if not session.get("logged_in"):
        return redirect(url_for("manage_reveal"))
    state = event_state()
    settings = load_settings()
    if action == "open" and state == "setup" and os.path.exists(WINES_FILE):
        save_revealed({letter: False for letter in load_wines()["Letter"].unique()})
        settings.update(event_state="tasting", ignore_submissions=False)
        save_settings(settings)
        flash("Tasting is open.")
    elif action == "publish" and state == "tasting" and has_responses():
        responses = pd.read_csv(RESPONSES_FILE)
        score_cols = [c for c in responses.columns if len(c) == 1 and c.isalpha()]
        if not any(pd.to_numeric(responses[c], errors="coerce").notna().any() for c in score_cols):
            flash("At least one numeric score is needed to publish results.")
            return redirect(url_for("manage_reveal"))
        # Close collection before computing the published snapshot.
        settings["ignore_submissions"] = True
        save_settings(settings)
        try:
            run_analysis(DATA_SUBFOLDER)
        except Exception:
            settings["ignore_submissions"] = False
            save_settings(settings)
            app.logger.exception("Could not publish event")
            flash("Publication failed. Submissions remain open.")
            return redirect(url_for("manage_reveal"))
        settings["event_state"] = "published"
        settings["awards_revealed"] = False
        save_settings(settings)
        flash("Results published. Wine names can now be revealed.")
    elif action == "reveal-awards" and state in {"published", "completed"} and not awards_revealed():
        settings["awards_revealed"] = True
        save_settings(settings)
        flash("Tasting awards are now revealed.")
    elif action == "hide-awards" and state in {"published", "completed"} and awards_revealed():
        settings["awards_revealed"] = False
        save_settings(settings)
        flash("Tasting awards are hidden again.")
    elif action == "complete" and state == "published":
        settings["event_state"] = "completed"
        save_settings(settings)
        flash("Event marked complete. Published results remain available.")
    else:
        flash("This action is unavailable in the current event stage.")
    return redirect(url_for("manage_reveal"))


@app.route("/reveal_all", methods=["POST"])
def reveal_all():
    if not session.get("logged_in"):
        return redirect(url_for("manage_reveal"))
    if event_state() not in {"published", "completed"}:
        return redirect(url_for("manage_reveal"))
    revealed = load_revealed()
    save_revealed({letter: True for letter in revealed})
    flash("All wine names are revealed.")
    return redirect(url_for("manage_reveal"))


def has_responses():
    if not os.path.exists(RESPONSES_FILE):
        return False
    with open(RESPONSES_FILE, newline="", encoding="utf-8-sig") as f:
        return next(csv.DictReader(f), None) is not None


@app.route("/host/wines", methods=["GET", "POST"])
@serialized_event_write
def host_wines():
    if not session.get("logged_in"):
        return redirect(url_for("manage_reveal"))
    locked = event_state() != "setup" or has_responses()
    details = load_tasting_details()
    fields = ["Letter", "Wine Name", "Grape", "Year", "Price", "ABV"]
    rows = []
    extra_fields = []
    if os.path.exists(WINES_FILE):
        with open(WINES_FILE, newline="", encoding="utf-8-sig") as f:
            reader = csv.DictReader(f)
            extra_fields = [key for key in (reader.fieldnames or []) if key not in fields]
            rows = list(reader)
    error = None
    details_error = None
    if request.method == "POST" and request.form.get("section") == "details":
        details = {key: request.form.get(key, "").strip() for key in ("date", "time", "description")}
        try:
            if details["date"]:
                date.fromisoformat(details["date"])
            if details["time"]:
                if not re.fullmatch(r"\d{2}:\d{2}", details["time"]):
                    raise ValueError
                clock_time.fromisoformat(details["time"])
        except ValueError:
            details_error = "Enter a valid date and time."
        else:
            save_tasting_details(details)
            flash("Tasting details saved.")
            return redirect(url_for("host_wines"))
        return render_template("host_wines.html", rows=rows, locked=locked, error=error,
                               details=details, details_error=details_error)
    if request.method == "POST" and not locked:
        letters = request.form.getlist("letter")
        names = request.form.getlist("wine_name")
        grapes = request.form.getlist("grape")
        years = request.form.getlist("year")
        prices = request.form.getlist("price")
        abvs = request.form.getlist("abv")
        submitted = list(zip(letters, names, grapes, years, prices, abvs))
        rows = []
        seen = set()
        original = {}
        if os.path.exists(WINES_FILE):
            with open(WINES_FILE, newline="", encoding="utf-8-sig") as f:
                original = {r["Letter"]: r for r in csv.DictReader(f)}
        for letter, name, grape, year, price, abv in submitted:
            letter = letter.strip().upper()
            row = dict(original.get(letter, {}))
            row.update(dict(zip(fields, [letter, name.strip(), normalize_grape(grape), year.strip(), price.strip(), abv.strip()])))
            rows.append(row)
            if not re.fullmatch(r"[A-Z]", letter) or letter in seen:
                error = "Each wine needs a unique letter from A to Z."
            elif not row["Wine Name"]:
                error = "Each wine needs a name."
            else:
                try:
                    if not 1000 <= int(row["Year"]) <= 9999 or not 0 < float(row["Price"]) < float("inf"):
                        raise ValueError
                    if row["ABV"] and not 0 <= float(row["ABV"]) <= 100:
                        raise ValueError
                except ValueError:
                    error = "Enter a valid year, positive price and optional ABV between 0 and 100."
            seen.add(letter)
        if not rows:
            error = "Add at least one wine."
        if not error:
            os.makedirs(DATA_DIR, exist_ok=True)
            with open(WINES_FILE, "w", newline="", encoding="utf-8") as f:
                writer = csv.DictWriter(f, fieldnames=fields + extra_fields, extrasaction="ignore")
                writer.writeheader()
                writer.writerows(rows)
            revealed = load_revealed() if os.path.exists(REVEALED_FILE) else {}
            save_revealed({row["Letter"]: revealed.get(row["Letter"], False) for row in rows})
            flash("Wine list saved.")
            return redirect(url_for("host_wines"))
    elif request.method == "POST":
        flash("Wine setup is locked after the first submission.")
    return render_template("host_wines.html", rows=rows, locked=locked, error=error, details=details)


@app.route("/reveal/<letter>", methods=["POST"])
def reveal_wine(letter):
    if event_state() not in {"published", "completed"}:
        return jsonify({"success": False, "error": "Publish results first"}), 400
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
    if event_state() not in {"published", "completed"}:
        return jsonify({"success": False, "error": "Publish results first"}), 400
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




def build_awards(stats):
    awards = []
    if not stats:
        return awards

    for field, low_label, high_label in (
        ("average", "Harshest Critic", "Most Generous Taster"),
        ("std", "Most Consistent Palate", "Most Unpredictable Taster"),
    ):
        candidates = [(name, data[field]) for name, data in stats.items()
                      if data.get(field) is not None]
        if candidates:
            awards.append((low_label, min(candidates, key=lambda x: x[1])[0]))
            awards.append((high_label, max(candidates, key=lambda x: x[1])[0]))

    for label, pick in (("Most Talkative Taster", max), ("Most Silent Taster", min)):
        name, data = pick(stats.items(), key=lambda x: x[1]["total_comment_chars"])
        awards.append((label, f"{name} - {data['total_comment_words']} words"))

    sweet = max(stats.items(), key=lambda x: x[1].get("flavor_data", {}).get("sweet_count", 0))
    if sweet[1].get("flavor_data", {}).get("sweet_count", 0) > 0:
        awards.append(("Sweet Tooth", sweet[0]))
    contrarian = max(stats.items(), key=lambda x: x[1].get("contrarian_score", 0))
    awards.append(("Most Contrarian", contrarian[0]))

    correlations = [(name, data["price_correlation"]) for name, data in stats.items()
                    if data.get("price_correlation") is not None
                    and pd.notna(data["price_correlation"])]
    if correlations:
        awards.append(("Most Price-Blind Taster", min(correlations, key=lambda x: abs(x[1]))[0]))
        awards.append(("Most Luxury Biased Taster", max(correlations, key=lambda x: x[1])[0]))
        awards.append(("Enjoyed the cheapest wines the most", min(correlations, key=lambda x: x[1])[0]))

    return awards


@app.route("/awards/")
def awards():
    if not awards_revealed():
        return redirect(url_for("index"))
    stats = load_json(TASTER_STATS_OUT)
    return render_template("awards.html", awards=build_awards(stats))


@app.route("/awards/status")
def awards_status():
    published = event_state() in {"published", "completed"}
    return jsonify(revealed=published and awards_revealed(),
                   wine_names_revealed=published and all_wine_names_revealed())


def finite_number(value):
    try:
        value = float(value)
        return value if math.isfinite(value) else None
    except (TypeError, ValueError):
        return None


def tasting_name():
    """Display name for this tasting, retaining the existing event_name setting."""
    name = load_settings().get("event_name")
    if name:
        return name
    if re.fullmatch(r"\d{4}-\d+", DATA_SUBFOLDER):
        return DATA_SUBFOLDER
    return DATA_SUBFOLDER.replace("_", " ").replace("-", " ").title()


def published_card_data(taster_slug=None):
    """Build cards from published outputs and the current reveal choices."""
    scores = pd.read_csv(SCORES_OUT).sort_values("Rank", na_position="last")
    revealed = load_revealed()
    overall = load_json(OVERALL_OUT)
    stats = load_json(TASTER_STATS_OUT)
    responses = pd.read_csv(RESPONSES_FILE)
    labels = {row["Letter"]: row["Wine Name"] if revealed.get(row["Letter"], False)
              else row["Letter"] for _, row in scores.iterrows()}
    averages = {row["Letter"]: finite_number(row["Score"]) for _, row in scores.iterrows()}
    if taster_slug is None:
        rows = []
        for _, row in scores.iterrows():
            rank = finite_number(row["Rank"])
            label = labels[row["Letter"]]
            rows.append({"label": f"{row['Letter']} · {label}" if label != row["Letter"] else label,
                         "primary": f"#{int(rank)}" if rank is not None else "—",
                         "secondary": number(averages[row["Letter"]])})
        awards = build_awards(stats) if awards_revealed() else []
        highlights = [(label, name) for label, name in awards
                      if label in {"Most Generous Taster", "Most Consistent Palate", "Sweet Tooth"}]
        return {"app_name": APP_NAME, "title": tasting_name(), "subtitle": "Tasting summary",
                "metrics": [("Wines", str(len(scores))), ("Tasters", str(len(responses))),
                            ("Group average", number(finite_number(overall["global_avg"])))],
                "rows": rows, "awards": highlights}

    matches = responses[responses["name"].apply(slugify) == taster_slug]
    if matches.empty:
        abort(404)
    response = matches.iloc[0]
    name = response["name"]
    if name not in stats:
        abort(404)
    personal = stats[name]
    rows = []
    for letter, label in sorted(labels.items()):
        score = finite_number(response.get(letter))
        rows.append({"label": f"{letter} · {label}" if label != letter else letter,
                     "primary": number(score), "secondary": number(averages[letter])})
    def pick_label(key):
        pick = personal.get(key)
        return labels.get(pick["Letter"], pick["Letter"]) if pick else "—"
    return {"app_name": APP_NAME, "title": name, "subtitle": f"{tasting_name()} · Personal tasting card",
            "metrics": [("Your average", number(finite_number(personal.get("average")))),
                        ("Group average", number(finite_number(overall["global_avg"]))),
                        ("Wines rated", str(personal.get("tried_count", 0)))],
            "traits": personal.get("personality") or ["Tasting participant"],
            "picks": f"Top pick: {pick_label('top_pick')}   ·   Least favorite: {pick_label('bottom_pick')}",
            "rows": rows}


@app.route("/exports/event.png")
def event_keepsake():
    if not all_wine_names_revealed() or not awards_revealed():
        abort(403, description="The tasting summary is available after all wine names and awards are revealed.")
    data = published_card_data()
    return send_file(BytesIO(render_card(data)), mimetype="image/png", as_attachment=True,
                     download_name=f"{slugify(DATA_SUBFOLDER)}-summary.png")


@app.route("/exports/taster/<taster_slug>.png")
def taster_keepsake(taster_slug):
    if not all_wine_names_revealed():
        abort(403, description="Tasting cards are available after all wine names are revealed.")
    data = published_card_data(taster_slug)
    return send_file(BytesIO(render_card(data, personal=True)), mimetype="image/png", as_attachment=True,
                     download_name=f"{slugify(DATA_SUBFOLDER)}-{taster_slug}-card.png")


import time
import csv
### Submitting Data ###

@app.route("/submit", methods=["GET"])
def submit_form_blank():
    if event_state() != "tasting":
        return redirect(url_for("waiting"))
    if not os.path.exists(WINES_FILE):
        return render_template("event_pending.html", has_wines=False)
    # No name yet -> ask for name only
    return render_template("enter_name.html")


@app.route("/submit_user")
def submit_user():
    if event_state() != "tasting":
        return redirect(url_for("waiting"))
    name = request.args.get("name", "").strip()
    if not name:
        return redirect(url_for("submit_form_blank"))
    return redirect(url_for("submit_for_user", taster=name))


@app.route("/submit/<taster>", methods=["GET"])
def submit_for_user(taster):
    if event_state() != "tasting":
        return redirect(url_for("waiting"))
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
@serialized_event_write
def submit_data(taster):
    if event_state() != "tasting":
        return redirect(url_for("waiting"))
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

    return redirect(url_for("waiting"))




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



def run_app(host="127.0.0.1", port=8000):
    """Initialize missing event state and start the local Flask server."""
    os.makedirs(DATA_DIR, exist_ok=True)
    letters = sorted(load_wines()["Letter"].unique()) if os.path.exists(WINES_FILE) else []
    if not os.path.exists(REVEALED_FILE):
        save_revealed({letter: False for letter in letters})
    if not os.path.exists(SETTINGS_FILE):
        save_settings({"ignore_submissions": False, "event_state": "setup"})
    settings = load_settings()
    if "event_state" not in settings:
        settings["event_state"] = "published" if has_responses() else "setup"
        settings["ignore_submissions"] = settings["event_state"] == "published"
        save_settings(settings)
    if settings["event_state"] in {"published", "completed"} and has_responses() and not os.path.exists(SCORES_OUT):
        run_analysis(DATA_SUBFOLDER)
    app.run(host=host, port=port, debug=False)


if __name__ == "__main__":
    run_app()
