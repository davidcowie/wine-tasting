# This is a sample Python script.

# Press Shift+F10 to execute it or replace it with your code.
# Press Double Shift to search everywhere for classes, files, tool windows, actions, and settings.


import openai


import pandas as pd

import pandas as pd

# ---- CONFIG -------------------------------------------------------------

RESPONSES_FILE = "data/test/responses.csv"
WINES_FILE = "data/test/wines.csv"

# ---- LOAD DATA ----------------------------------------------------------

responses = pd.read_csv(RESPONSES_FILE)
wines = pd.read_csv(WINES_FILE)

# Ensure letter column is uppercase (A–G)
wines['Letter'] = wines['Letter'].str.upper()
responses["name"] = responses["Name"]

# ---- TRANSFORM WIDE COMMENT DATA INTO LONG FORMAT -----------------------

# Collect rating columns (A, B, C...) based on CSV headers
rating_cols = [col for col in responses.columns if len(col) == 1 and col.isalpha()]
comment_cols = [col for col in responses.columns if "Comments" in col]

long_rows = []

for _, row in responses.iterrows():
    name = row["name"]
    timestamp = row["Timestamp"]

    for letter in rating_cols:
        score = row[letter]
        comment_col = f"{letter} Comments"
        comment = row[comment_col] if comment_col in responses.columns else None

        long_rows.append({
            "Timestamp": timestamp,
            "Taster Name": name,
            "Letter": letter,
            "Score": score,
            "Comment": comment
        })

long_df = pd.DataFrame(long_rows)

# ---- MERGE WITH WINE METADATA -------------------------------------------

merged = long_df.merge(wines, on="Letter", how="left")

# ---- ANALYSIS -----------------------------------------------------------

# Average score per wine
avg_scores = merged.groupby(
    ["Letter", "Wine Name", "Year", "Price"]
)["Score"].mean().reset_index().sort_values("Score", ascending=False)

# Ranking of wines
avg_scores["Rank"] = avg_scores["Score"].rank(ascending=False, method="dense")

# Price/value score
avg_scores["Value Score"] = avg_scores["Score"] / avg_scores["Price"]

# Comments grouped by wine
comments = merged[~merged["Comment"].isna()].groupby(
    ["Letter", "Wine Name"]
)["Comment"].apply(lambda x: list(x)).reset_index()

# ---- OUTPUT -------------------------------------------------------------

print("\n==================== AVERAGE SCORES ====================")
print(avg_scores.to_string(index=False))

print("\n==================== VALUE SCORES (Score / Price) ====================")
print(avg_scores.sort_values("Value Score", ascending=False).to_string(index=False))

print("\n==================== COMMENTS BY WINE ====================")
for _, row in comments.iterrows():
    print(f"\n--- {row['Wine Name']} ({row['Letter']}) ---")
    for c in row["Comment"]:
        print(" •", c)

# ---- OPTIONAL: SAVE RESULTS ---------------------------------------------
avg_scores.to_csv("wine_score_summary.csv", index=False)
comments.to_csv("wine_comments_summary.csv", index=False)

print("\nAnalysis complete! Files saved: wine_score_summary.csv, wine_comments_summary.csv")



def print_hi(name):
    # Use a breakpoint in the code line below to debug your script.
    print(f'Hi, {name}')  # Press Ctrl+F8 to toggle the breakpoint.


# Press the green button in the gutter to run the script.
if __name__ == '__main__':
    print_hi('PyCharm')

# See PyCharm help at https://www.jetbrains.com/help/pycharm/
