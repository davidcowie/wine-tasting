

def build_taster_prompt(taster_name: str, comments: list, stats: dict):
    """
    Build a prompt for the GPT API based on a taster's comments and stats.

    :param taster_name: str, name of the taster
    :param comments: list of str, taster comments
    :param stats: dict, taster stats (average, top_pick, bottom_pick, etc.)
    :return: str, the prompt to send to AI assistant
    """
    comments_text = " | ".join(comments) if comments else "No comments available."

    prompt = f"""
    Write a funny, short personality blurb for a wine taster named {taster_name}.
    Include insights from their stats:
    - Average score: {stats.get('average')}
    - Standard deviation: {stats.get('std')}
    - Top pick: {stats.get('top_pick')}
    - Bottom pick: {stats.get('bottom_pick')}
    Include some flavor from their comments: {comments_text}.
    Keep it light, witty, and playful. Only 2-3 sentences.
    """
    return prompt.strip()

def generate_AI_response(prompt: str):
    # Need python3.10+
    # import xai_sdk
    from xai_sdk import Client
    from xai_sdk.chat import user
    # TODO: When doing this. Import the api key (from environment)
    client = Client(api_key="TODO")
    chat = client.chat.create(model="grok-4-1-fast-non-reasoning")
    chat.append(user(prompt))
    response = chat.sample()
    return response.content


def generate_taster_blurb_from_stats(taster_name, taster_stats, comments, max_tokens=200, model="gpt-3.5-turbo"):
    """
    Generate a funny/friendly personality blurb for a taster using existing taster_stats dict.

    Temperature controls creativity:
        0.0 = very factual
        0.8–1.0 = more playful/funny
    Token limits: adjust max_tokens depending on how long you want the blurb.
    Caching: For efficiency, you might save the generated blurbs in your taster_stats.json instead of calling the API every page load


    Parameters:
        taster_name (str): Name of the taster.
        taster_stats (dict): Precomputed stats for all tasters (your existing dict).
        comments (list[str]): List of scored comments (strings).
        max_tokens (int): Max tokens to return from the model.
        model (str): OpenAI model to use.

    Returns:
        str: Personality blurb.
    """
    import openai
    ## Need an api_key
    # TODO: When doing this. Import the api key (from environment)
    # openai_client = openai.OpenAI(api_key="TODO")
    # Not free.
    # idk if worth

    # Filter out empty comments
    comments_text = "\n".join([c.strip() for c in comments if c.strip()])
    if not comments_text:
        comments_text = "(No comments provided)"

    # Pull stats for this taster
    stats = taster_stats.get(taster_name, {})
    avg_score = stats.get("average")
    std_score = stats.get("std")
    tried_count = stats.get("tried_count", len(comments))
    skipped_count = stats.get("skipped_count", 0)
    num_comments = stats.get("num_comments", len(comments))

    # Collect category counts (anything ending with _count)
    # Don't need this
    category_lines = []
    # for k, v in stats["flavor_data"].items():
    #     if k.endswith("_count") and isinstance(v, (int, float)):
    #         category_name = k.replace("_count", "").capitalize()
    #         category_lines.append(f"- {category_name} mentions in comments: {v}")

    # Build the stats summary for the prompt
    stats_lines = [
        f"- Average score: {avg_score:.2f}" if avg_score is not None else "- Average score: N/A",
        f"- Score variability (std dev): {std_score:.2f}" if std_score is not None else "- Score variability: N/A",
        f"- Wines tried: {tried_count}",
        f"- Wines skipped (DNT): {skipped_count}",
        f"- Number of comments: {num_comments}"
    ] + category_lines

    stats_text = "\n".join(stats_lines)

    # Build the prompt
    prompt = f"""
You are a witty wine critic analyst. Here are all the wine comments from a taster named {taster_name}:

{comments_text}

Summary statistics:
{stats_text}

Write a short, humorous, and friendly personality blurb describing {taster_name}. 
Mention quirks, tendencies, and notable flavor observations based on the comments and stats. 
Make it fun and readable, like something you'd see in a wine tasting report.
"""

    print(prompt)

    # Call OpenAI Chat API
    try:
        response = openai.chat.completions.create(
            model=model,
            messages=[{"role": "user", "content": prompt}],
            max_tokens=max_tokens,
            temperature=0.8
        )
        blurb = response.choices[0].message["content"].strip()
        return blurb
    except Exception as e:
        print(f"Error generating blurb for {taster_name}: {e}")
        return f"Could not generate blurb for {taster_name}."

def run_openai_prompt(prompt):

    import openai
    ## Need an api_key
    # TODO: When doing this. Import the api key (from environment)
    openai_client = openai.OpenAI(api_key="TODO")
    max_tokens = 200
    model = "gpt-3.5-turbo"
    # Not free.
    # idk if worth
    # Call OpenAI Chat API
    # taster_name
    try:
        response = openai_client.chat.completions.create(
            model=model,
            messages=[{"role": "user", "content": prompt}],
            max_tokens=max_tokens,
            temperature=0.8
        )
        blurb = response.choices[0].message["content"].strip()
        return blurb
    except Exception as e:
        print(f"Error generating : {e}")
        return f"Could not generate blurb"


if __name__ == "__main__":
    prompt = """Write a funny, short personality blurb for a wine taster named Carly.
    Include insights from their stats:
    - Average score: 5.8999999999999995
    - Standard deviation: 2.3860706890897707
    - Top pick: {'Letter': 'D', 'Wine Name': 'Sample4', 'Score': 9.8}
    - Bottom pick: {'Letter': 'E', 'Wine Name': 'Sample5', 'Score': 2.3}
    Include some flavor from their comments: Yum | Eh | Pretty good | Perfecto | Eyuck | Alright | Mid.
    Keep it light, witty, and playful. Only 2-3 sentences."""
    run_openai_prompt(prompt)