"""The chatbot. It compares the customer's question with every help article
and shows the article that shares the most words with it."""
import difflib
import re

from sklearn.feature_extraction.text import ENGLISH_STOP_WORDS, TfidfVectorizer

# Small words like "the" that say nothing about the topic.
# The ready-made list also holds "bill", which matters a lot in a shop.
SMALL_WORDS = list(ENGLISH_STOP_WORDS - {"bill"})


def clean(text):
    """Lower case, letters only, and "invoices" becomes "invoice"."""
    words = re.findall(r"[a-z]+", text.lower())
    return " ".join(w[:-1] if len(w) > 3 and w.endswith("s") and not w.endswith("ss") else w for w in words)


class Chatbot:
    def __init__(self, articles, examples=None, known_words=None):
        """articles:    table with topic, title, answer
        examples:    {topic: "customer questions ..."}  (fix: customer words)
        known_words: list of correctly spelled words         (fix: spelling)"""
        self.articles = articles.set_index("topic")
        self.known_words = known_words
        self.known_set = set(known_words or [])
        texts = [clean(f"{a.title} {a.title} {a.answer}") + " " + (examples or {}).get(a.topic, "")
                 for a in articles.itertuples()]
        # TF-IDF turns text into numbers. Rare words like "invoice" count more than "the".
        self.tfidf = TfidfVectorizer(stop_words=SMALL_WORDS)
        self.table = self.tfidf.fit_transform(texts)
        self.topics = list(articles.topic)

    def fix_spelling(self, text):
        """Replace an unknown word by the most similar known word: 'refnd' -> 'refund'."""
        out = []
        for word in text.split():
            if len(word) > 3 and word not in self.known_set:
                word = (difflib.get_close_matches(word, self.known_words, n=1, cutoff=0.75) or [word])[0]
            out.append(word)
        return " ".join(out)

    def scores(self, question):
        """How well each article fits the question. 0 means no word in common."""
        text = clean(question)
        if self.known_words:
            text = self.fix_spelling(text)
        return (self.table @ self.tfidf.transform([text]).T).toarray().ravel()

    def score(self, question, topic):
        return self.scores(question)[self.topics.index(topic)]

    def find_topic(self, question):
        scores = self.scores(question)
        return self.topics[scores.argmax()] if scores.max() > 0 else None

    def ask(self, question):
        topic = self.find_topic(question)
        if topic is None:
            return None, "Sorry, I don't understand. Can you say it in other words?"
        return topic, self.articles.answer[topic]
