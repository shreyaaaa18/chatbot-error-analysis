"""Run the project:  python run.py

Step 1  Ask the chatbot 100 customer questions
Step 2  Find out why each wrong answer is wrong
Step 3  Fix the biggest cause, then the next one, and ask again
Step 4  Check with 1,000 new questions
"""
import json
from collections import Counter
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

from chatbot import Chatbot, clean

HERE = Path(__file__).parent
RESULTS = HERE / "results"

WORDS, TYPO, MIXED = "Different words", "Spelling mistake", "Similar topics mixed up"
FIXES = {WORDS: "added 10 customer questions to each help article",
         MIXED: "added 20 more customer questions to the articles that were mixed up",
         TYPO: "the bot corrects spelling before it searches"}

# ---------- Load the data ----------
articles = pd.read_csv(HERE / "help_articles.csv")
questions = pd.read_csv(HERE / "customer_questions.csv").sample(frac=1, random_state=1)
test, new, rest = questions[:100], questions[100:1100], questions[1100:]   # three separate groups

# The fixes only use questions from "rest", never from the two tests.
no_typos = rest[rest.has_typo == "no"]
by_topic = {topic: [clean(q) for q in group.question] for topic, group in no_typos.groupby("topic")}
word_count = Counter(" ".join(clean(q) for q in no_typos.question).split())
known_words = sorted(w for w, n in word_count.items() if n >= 5)


def build(fixes, mixed_topics=()):
    """Make a chatbot with the chosen fixes."""
    examples = {}
    for topic, questions_ in by_topic.items():
        n = (10 if WORDS in fixes else 0) + (20 if MIXED in fixes and topic in mixed_topics else 0)
        examples[topic] = " ".join(questions_[:n])
    return Chatbot(articles, examples, known_words if TYPO in fixes else None)


def why_wrong(bot, question, right_topic):
    """Name the cause of a wrong answer."""
    spelling = Chatbot.__new__(Chatbot)          # the same bot, but it corrects spelling
    spelling.__dict__ = dict(bot.__dict__, known_words=known_words, known_set=set(known_words))
    if spelling.find_topic(question) == right_topic:
        return TYPO                              # right as soon as the spelling is corrected
    if bot.score(question, right_topic) == 0:
        return WORDS                             # the right article has none of the customer's words
    return MIXED                                 # the right article matched, but another one matched better


def ask_all(table, fixes, mixed_topics=()):
    bot, rows = build(fixes, mixed_topics), []
    for q in table.itertuples():
        topic = bot.find_topic(q.question)
        good = topic == q.topic
        rows.append(dict(question=q.question, right_topic=q.topic, bot_topic=topic or "no answer",
                         result="right" if good else "wrong",
                         cause="" if good else why_wrong(bot, q.question, q.topic)))
    return pd.DataFrame(rows)


def percent(answers):
    return round(100 * (answers.result == "right").mean())


def main():
    RESULTS.mkdir(exist_ok=True)
    fixes, mixed_topics, steps = [], [], [("First version", ask_all(test, []))]
    while len(fixes) < len(FIXES):
        causes = steps[-1][1].cause.value_counts()
        fixes.append(max((c for c in FIXES if c not in fixes), key=lambda c: causes.get(c, 0)))
        if fixes[-1] == MIXED:
            rows = steps[-1][1][steps[-1][1].cause == MIXED]
            mixed_topics = sorted((set(rows.right_topic) | set(rows.bot_topic)) - {"no answer"})
        steps.append((f"Fix {len(fixes)}: {fixes[-1].lower()}", ask_all(test, fixes, mixed_topics)))
    new_before, new_after = ask_all(new, []), ask_all(new, fixes, mixed_topics)

    table = pd.DataFrame({name: a.cause.value_counts() for name, a in steps}).reindex([WORDS, MIXED, TYPO]).fillna(0).astype(int)
    print(table.to_string())
    for name, a in steps:
        print(f"{name}: {percent(a)}% right")
    print(f"1,000 new questions: {percent(new_before)}% -> {percent(new_after)}%")

    steps[0][1].to_csv(RESULTS / "first_version.csv", index=False, encoding="utf-8-sig")
    steps[-1][1].to_csv(RESULTS / "final_version.csv", index=False, encoding="utf-8-sig")
    (RESULTS / "scores.json").write_text(json.dumps(dict(
        first=percent(steps[0][1]), final=percent(steps[-1][1]),
        new_first=percent(new_before), new_final=percent(new_after), mixed_topics=mixed_topics)), encoding="utf-8")

    # ---------- Chart ----------
    fig, (left, right) = plt.subplots(1, 2, figsize=(10, 4), gridspec_kw=dict(width_ratios=[1, 1.5]))
    for ax in (left, right):
        ax.spines[["top", "right", "left"]].set_visible(False)
        ax.tick_params(length=0)
    short = ["First version"] + [f"Fix {i}" for i in range(1, len(steps))]
    values = [percent(a) for _, a in steps]
    left.bar(short, values, color=["#b9b9b9"] + ["#257de0"] * len(fixes), width=0.6)
    for i, v in enumerate(values):
        left.text(i, v + 2, f"{v}%", ha="center", fontsize=16, fontweight="bold")
    left.set_ylim(0, 110)
    left.set_yticks([])
    left.set_title("Right answers", loc="left")
    causes = steps[0][1].query("result == 'wrong'").cause.value_counts().sort_values()
    right.barh(causes.index, causes.values, color="#257de0", height=0.5)
    for i, v in enumerate(causes.values):
        right.text(v + 0.4, i, str(v), va="center", fontsize=13)
    right.set_xticks([])
    right.spines["bottom"].set_visible(False)
    right.set_title("Why the first version got answers wrong", loc="left")
    fig.tight_layout(w_pad=3)
    fig.savefig(RESULTS / "chart.png", dpi=150)

    # ---------- README and summary ----------
    first, wrong = steps[0][1], int((steps[0][1].result == "wrong").sum())
    ex = {}
    for cause in (WORDS, MIXED, TYPO):
        rows = first[first.cause == cause]
        clear = rows[rows.question.str.contains({WORDS: "bill", MIXED: "delivery address", TYPO: ""}[cause])]
        ex[cause] = min(clear.question if len(clear) else rows.question, key=len, default="-")
    lines = "\n".join(f"| {name} | " + " | ".join(str(table.loc[c, name]) for c in (WORDS, MIXED, TYPO))
                      + f" | **{percent(a)}%** |" for name, a in steps)
    demo_file = HERE / "demo_url.txt"
    demo = f"[Try the live demo]({demo_file.read_text(encoding='utf-8').strip()})\n\n" if demo_file.exists() else ""
    (HERE / "README.md").write_text(f"""# Why Did the Chatbot Get It Wrong?

**Right answers went from {percent(first)}% to {percent(steps[-1][1])}% after I found and fixed the causes of wrong answers.**

![Chart](results/chart.png)

{demo}A small chatbot answers questions for an online shop, such as "where is my refund?".
I asked it 100 customer questions, found out why each wrong answer was wrong, and fixed the causes one by one.

## The three causes

| Cause | What it means | Example from the test |
|---|---|---|
| {WORDS} | The customer's words are not in the right help article | "{ex[WORDS]}" |
| {MIXED} | The bot picked a similar article | "{ex[MIXED]}" |
| {TYPO} | It works once the spelling is corrected | "{ex[TYPO]}" |

## Results

| | {WORDS} | {MIXED} | {TYPO} | Right answers |
|---|---|---|---|---|
{lines}

{chr(10).join(f"- **{f}:** {FIXES[f]}." for f in fixes)}

**Check with 1,000 new questions:** {percent(new_before)}% before, {percent(new_after)}% after.

## Learning from feedback

In the demo, users can mark an answer as wrong and pick the right article. The app then shows the likely
cause, and the bot remembers the correction for the same or a very similar question.

![The demo page](results/demo.png)

## Limits

- The 27 help articles are for an invented shop.
- Very short questions like "where is my order?" are harder for the bot than the longer test questions.
  It gets some of them right only after a correction (see above). The scores above don't include corrections.
- The questions come from a ready-made dataset and are often similar to each other. They were made for training chatbots. Real customers would be harder.
- The causes are named by simple rules in `run.py`, not by hand.

## Files

| File | What it does |
|---|---|
| `chatbot.py` | The chatbot |
| `run.py` | Tests the bot, names the causes, applies the fixes |
| `lessons.py` | Remembers corrections |
| `app.py` | The demo page |
| `help_articles.csv` | The help articles |
| `customer_questions.csv` | The questions, each with its right topic |

## Run it

```
pip install -r requirements.txt
python run.py
python -m streamlit run app.py
```

Data: Bitext customer support dataset, from Kaggle, license CDLA-Sharing-1.0 (see `DATA_LICENSE.txt`).
I changed it: I kept only the questions and topics, removed repeats and questions with offensive words, and filled in
placeholders such as order numbers.
""", encoding="utf-8")
    summary = (f"Chatbot Answer Quality Analysis: tested a customer support chatbot on 100 questions, traced {wrong} wrong "
          f"answers to 3 causes and raised correct answers from {percent(first)}% to {percent(steps[-1][1])}% "
          f"({percent(new_before)}% to {percent(new_after)}% on 1,000 new questions).")
    (RESULTS / "summary.txt").write_text(summary + "\n", encoding="utf-8")
    print("\nSummary: " + summary)


if __name__ == "__main__":
    main()
