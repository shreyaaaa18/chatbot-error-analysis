"""The bot's notebook. When someone corrects an answer, the question and the right
article are written down. Before the bot searches, it looks in the notebook first."""
import csv
from pathlib import Path

from chatbot import SMALL_WORDS, clean

FILE = Path(__file__).parent / "lessons.csv"
NOT_SHOP = "not_a_shop_question"
SMALL = set(SMALL_WORDS)


def load():
    """Return {question: right topic}."""
    if not FILE.exists():
        return {}
    with open(FILE, encoding="utf-8-sig", newline="") as f:
        return {r["question"]: r["right_topic"] for r in csv.DictReader(f)}


def store(lessons):
    with open(FILE, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["question", "right_topic"])
        w.writerows(lessons.items())


def same_question(a, b):
    """True if both have the same important words and most of the small words.
    "where is my order" = "Where's my order?"   but not = "how do I order"."""
    a, b = ({w for w in text.split() if len(w) > 1} for text in (a, b))   # "where's" leaves a lone "s"
    return bool(a and b) and a - SMALL == b - SMALL and len(a & b) / len(a | b) >= 0.6


def look_up(lessons, question, bot):
    """Return (found, topic). The newest lesson wins."""
    text = bot.fix_spelling(clean(question))
    for old, topic in reversed(list(lessons.items())):
        if same_question(text, bot.fix_spelling(clean(old))):
            return True, None if topic == NOT_SHOP else topic
    return False, None


def learn(lessons, question, topic, bot):
    """Write down a correction. It replaces an older one for the same question."""
    text = bot.fix_spelling(clean(question))
    for old in list(lessons):
        if old == question or same_question(text, bot.fix_spelling(clean(old))):
            del lessons[old]
    lessons[question] = topic or NOT_SHOP
