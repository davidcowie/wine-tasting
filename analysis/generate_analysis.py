import pandas as pd
import os
import json

if __package__ in {None, ""}:
    import sys
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from event_config import get_event_name
from wine_data import normalize_grape


def load_wines(filepath: str):
    """Load the wine mapping file (Letter -> Name, Year, Price)."""
    wines = pd.read_csv(filepath)
    if "Grape" in wines:
        wines["Grape"] = wines["Grape"].map(normalize_grape)
    return wines


def load_responses(filepath: str):
    """"""
    responses = pd.read_csv(filepath, sep=",")
    responses.columns = responses.columns.str.strip()
    responses = responses.loc[:, ~responses.columns.str.contains("^Unnamed")]

    return responses



def run_analysis(base_data_dir: str | None = None):
    base_data_dir = get_event_name(base_data_dir)
    DATA_DIR = os.path.join(os.path.dirname(__file__), "..", "data", base_data_dir)

    # Required input files
    RESPONSES_FILE = os.path.join(DATA_DIR, "responses.csv")
    WINES_FILE = os.path.join(DATA_DIR, "wines.csv")

    # Derived Files
    SCORES_OUT = os.path.join(DATA_DIR, "wine_score_summary.csv")
    COMMENTS_OUT = os.path.join(DATA_DIR, "wine_comments_summary.csv")
    VARIANCE_OUT = os.path.join(DATA_DIR, "wine_variability.csv")
    TASTER_STATS_OUT = os.path.join(DATA_DIR, "taster_stats.json")
    OVERALL_OUT = os.path.join(DATA_DIR, "overall_stats.json")
    WINE_DETAILS_OUT = os.path.join(DATA_DIR, "wine_details.csv")
    ALL_RAW_DATA = os.path.join(DATA_DIR, "all_raw_data.csv")

    # Load raw data
    responses = load_responses(RESPONSES_FILE)
    wines = load_wines(WINES_FILE)
    wines["Letter"] = wines["Letter"].str.upper()

    # Detect rating columns (A–Z)
    rating_cols = [c for c in responses.columns if len(c) == 1 and c.isalpha()]

    # Convert "DNT" and blank to NaN; convert valid floats
    for col in rating_cols:
        responses[col] = responses[col].replace("DNT", pd.NA)
        responses[col] = pd.to_numeric(responses[col], errors="coerce")

    # ----------------- Convert to long format --------------------
    rating_cols = [c for c in responses.columns if len(c) == 1 and c.isalpha()]

    rows = []
    for _, row in responses.iterrows():
        for letter in rating_cols:
            rows.append({
                "Taster": row["name"],
                "Letter": letter,
                "Score": row[letter],
                "Comment": row.get(f"{letter} Comments", None)
            })

    long_df = pd.DataFrame(rows)
    # Merge of wine data + taster info (scores, etc)
    merged = long_df.merge(wines, on="Letter", how="left")

    # ----------------- Wine Averages --------------------
    avg_scores = merged.groupby(
        ["Letter", "Wine Name", "Year", "Price"]
    )["Score"].mean().reset_index()
    avg_scores["Rank"] = avg_scores["Score"].rank(ascending=False, method="dense")
    avg_scores["Value Score"] = avg_scores["Score"] / avg_scores["Price"]
    avg_scores.to_csv(SCORES_OUT, index=False)

    print("-"*50)
    print("Average Wine Scores")
    print(avg_scores.sort_values("Rank", ascending=True))
    print("-"*50)

    # Merge wine average score into merged
    merged = merged.merge(
        avg_scores[["Letter", "Score"]].rename(columns={"Score": "WineAvg"}),
        on="Letter",
        how="left"
    )

    # Save this to csv.
    # Guess don't really need it. Think it is more the responses aren't in the
    # cleanest format.
    merged.to_csv(ALL_RAW_DATA, index=False)

    # ----------------- Wine Comments ---------------------
    comments = merged.dropna(subset=["Comment"])\
                     .groupby(["Letter", "Wine Name"])["Comment"]\
                     .apply(list).reset_index()
    comments.to_csv(COMMENTS_OUT, index=False)

    # ----------------- Wine Variability (Divisiveness) ---------------------
    div = merged.groupby(["Letter", "Wine Name"])["Score"].std()\
                .reset_index().rename(columns={"Score": "STD"})
    div.to_csv(VARIANCE_OUT, index=False)

    # ----------------- Taster Stats ---------------------
    global_avg = merged["Score"].mean()
    taster_stats = {}
    for taster, df_t in merged.groupby("Taster"):
        # print(df_t)

        # Collect only scored wines for a user
        # remove NaN scores (DNT values)
        scored = df_t.dropna(subset=["Score"])

        num_total = len(df_t)  # total wines presented
        num_scored = len(scored)  # wines they rated
        num_dnt = num_total - num_scored  # skipped wines

        # basic stats
        avg = scored["Score"].mean()
        std = scored["Score"].std()
        # generous = "yes" if avg > merged["Score"].mean() else "no"

        # top + bottom picks (if taster rated at least 1 wine)
        if num_scored > 0:
            top_row = scored.sort_values("Score", ascending=False).iloc[0]
            bottom_row = scored.sort_values("Score", ascending=True).iloc[0]
        else:
            top_row = bottom_row = None

        # rating distribution
        dist = scored.groupby("Letter")["Score"].mean().to_dict()

        # personality overview (simple heuristic)
        personality = []
        if avg > global_avg + 0.5:
            personality.append("Generous scorer")
        elif avg < global_avg - 0.5:
            personality.append("Harsh critic")

        if std:
            if std > 1.8:
                personality.append("Unpredictable palate")
            elif std < 0.7:
                personality.append("Precision taster")

        # Did not score 60% of wines
        DID_NOT_SCORE_THRESHOLD = 0.6
        if num_dnt / num_total > DID_NOT_SCORE_THRESHOLD:
            personality.append("Here for the vibes")

        # Middle-of-the-road enjoyer (scores between 4 and 6)
        middle_of_the_road_score = None
        if num_scored > 0:
            # Number of True / total -> % of wines.
            middle_of_the_road_score = scored["Score"].between(4, 6).mean()
            # if 80% are within that range
            if middle_of_the_road_score > 0.8:
                personality.append("Middle-of-the-road enjoyer")

        # Score at least 3 for correlations
        if num_scored > 3:
            price_corr = scored["Score"].corr(scored["Price"])
            # correlation ~0. Meaning no relationship between price and score
            if abs(price_corr) < 0.1:
                personality.append("Price-blind taster")

            # correlation between score and price
            if price_corr > 0.4:
                # correlation to expensive wines (like expensive wines)
                personality.append("Luxury biased")
            elif price_corr < -0.4:
                # Correlation to cheaper wines (likes cheaper wines)
                personality.append("Bargain hunter")
        else:
            price_corr = None

        valid_scores = scored["Score"]
        # All scores within a 1 point band
        if num_scored >= 2 and valid_scores.max() - valid_scores.min() < 1:
            personality.append("Stone-faced judge")
        # Gave multiple 9+ ratings
        if (valid_scores >= 9).sum() >= 2:
            personality.append("Enthusiastic enthusiast")

        # Disagree with the group most of the time
        # Gets list of scores that are more than 1.0 point away from the average score for the given wine.
        # The mean then gives a number between 0-1 for basically how many differ by that amount (as %)
        contrarian_threshold = 1
        contrarian_score = (abs(scored["Score"] - scored["WineAvg"]) > contrarian_threshold).mean()
        contrarian_personality_percentage_threshold = 0.5
        if contrarian_score > contrarian_personality_percentage_threshold:
            personality.append("Contrarian taster")


        # ---------------- Comment-based stats ----------------
        # Only use comments from wines that were scored
        comments_series = scored["Comment"].dropna().astype(str).str.strip()
        # Convert to a list
        comments_list = comments_series.tolist()

        # Combine all comments into one lowercase string (for keyword search)
        # comments_join = " ".join(comments_series).lower()
        num_comments = len(comments_series)

        # Flatten all comments into lowercase words for counting
        comments_words = [word.lower() for c in comments_series for word in c.split()]

        flavor_categories = {
            "acidic": ["acid", "tart", "sharp"],
            "fruity": ["sweet", "fruit", "berry"],
            "herbal": ["herb", "green", "grass", "stem"],
            "oaky": ["oak", "smoke", "vanilla", "cedar"],
            "sweet": ["sweet", "berry"],
        }

        # Mapping from category to two-tier personality trait strings
        # Each category can have two tiers: occasional, frequent
        # Just based on word usage, not rating
        # Could add in sentiment analysis if really wanted
        category_traits = {
            "acidic": ("Acid Observer", "Acid Detector"),
            "fruity": ("Fruit Noticer", "Fruit Detector"),
            "herbal": ("Herbal Noticer", "Herbal Detector"),
            "oaky": ("Oak Noticer", "Oak Detector"),
            "sweet": ("Sweet Observer", "Sweet Detector"),
        }

        # Function to compute proportion of comments containing any keywords in a category
        def prop_comments_with_keywords(keywords):
            if num_comments == 0:
                return 0
            return sum(
                any(word in c.lower().split() for word in keywords)
                for c in comments_series
            ) / num_comments

        # Compute personality traits based on frequency tiers
        for category, keywords in flavor_categories.items():
            proportion = prop_comments_with_keywords(keywords)
            if proportion > 0.5:  # frequent
                personality.append(category_traits[category][1])
            elif proportion > 0.2:  # occasional
                personality.append(category_traits[category][0])

        # Comment length stats
        comment_lengths = comments_series.str.len()
        avg_comment_len = comment_lengths.mean() if not comment_lengths.empty else 0

        if avg_comment_len > 120:
            personality.append("Verbose taster")
        elif avg_comment_len < 10 and avg_comment_len > 0:
            personality.append("Person of few words")

        if not personality:
            personality.append("Tasting participant")

        # Character and word counts
        total_chars = comment_lengths.sum()
        total_words = comments_series.str.split().apply(len).sum()
        num_comments = len(comments_series)

        # track counts per flavor category
        category_counts = {
            category: sum(word in comments_words for word in keywords)
            for category, keywords in flavor_categories.items()
        }

        taster_stats[taster] = {
            "average": float(avg) if pd.notna(avg) else None,
            "std": float(std) if pd.notna(std) else None,
            "distribution": dist,
            "top_pick": None if top_row is None else {
                "Letter": top_row["Letter"],
                "Wine Name": top_row["Wine Name"],
                "Score": float(top_row["Score"])
            },
            "bottom_pick": None if bottom_row is None else {
                "Letter": bottom_row["Letter"],
                "Wine Name": bottom_row["Wine Name"],
                "Score": float(bottom_row["Score"])
            },
            "personality": personality,
            "tried_count": int(scored.shape[0]),
            "skipped_count": int(df_t.shape[0] - scored.shape[0]),
            "total_comment_chars": int(total_chars),
            "total_comment_words": int(total_words),
            "num_comments": int(num_comments),
            "contrarian_score": contrarian_score,
            "middle_of_the_road_score": middle_of_the_road_score,
            "price_correlation": price_corr
        }
        taster_stats[taster]["flavor_data"] = {
            f"{category}_count": value for category, value in category_counts.items()
        }

        # TODO: Consider adding this
        # from analysis.comment_analysis import build_taster_prompt
        # generate_taster_blurb_from_stats
        # taster_blurb_prompt = build_taster_prompt(taster, comments_list, taster_stats[taster])
        # print(taster_blurb_prompt)
        from analysis.comment_analysis import generate_AI_response
        # response = generate_AI_response(taster_blurb_prompt)
        # print(response)
        # taster_blurb = generate_taster_blurb_from_stats(taster, taster_stats, comments_list)


    with open(TASTER_STATS_OUT, "w") as f:
        json.dump(taster_stats, f, indent=2)

    # ----------------- Overall Stats ---------------------
    overall = {
        "global_avg": float(merged["Score"].mean()),
        "wine_avg": avg_scores.to_dict("records")
    }

    with open(OVERALL_OUT, "w") as f:
        json.dump(overall, f, indent=2)

    # ----------------- Save full merged wine detail file ---------------------
    merged.to_csv(WINE_DETAILS_OUT, index=False)


    # summary_stats = calc_overall_stats(merged)
    #
    # with open(SUMMARY_STATS_OUT, "w") as f:
    #     json.dump(summary_stats, f, indent=2)

    print("All analytics generated successfully.")


def calc_overall_stats(merged):

    overall_stats = {}

    sweet_counts = {
        taster: sum(
            sum(1 for word in str(c).lower().split() if word in ["sweet", "berry"])
            for c in df_t["Comment"].dropna()
        )
        for taster, df_t in merged.groupby("Taster")
    }
    overall_stats["sweet_tooth"] = max(sweet_counts.items(), key=lambda x: x[1])

    # Don't quite have this one figured out
    brief_scores = {}
    for taster, df_t in merged.groupby("Taster"):
        num_comments = df_t["Comment"].dropna().astype(str).str.strip().shape[0]
        avg_score_range = df_t["Score"].dropna().max() - df_t["Score"].dropna().min()
        brief_scores[taster] = avg_score_range / (num_comments if num_comments > 0 else 1)

    overall_stats["brief_but_brutal"] = max(brief_scores.items(), key=lambda x: x[1])

    return overall_stats


    # Output this to a separate file.


    # in the route, read in the file, and add these:

    # sweet_tooth = max(sweet_counts.items(), key=lambda x: x[1])
    # awards.append(("Sweet Tooth", sweet_tooth[0]))
    # brief_brutal = max(brief_scores.items(), key=lambda x: x[1])
    # awards.append(("Brief but Brutal", brief_brutal[0]))





if __name__ == "__main__":
    run_analysis()