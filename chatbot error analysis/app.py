"""The demo page:  python -m streamlit run app.py"""
import json

import pandas as pd
import streamlit as st

import lessons as notebook
from run import FIXES, HERE, build, why_wrong

NOT_SHOP = "Not a shop question"

st.set_page_config(page_title="Why Did the Chatbot Get It Wrong?")
if not (HERE / "results" / "scores.json").exists():
    st.error("Run `python run.py` first.")
    st.stop()
score = json.loads((HERE / "results" / "scores.json").read_text(encoding="utf-8"))


@st.cache_resource
def bots():
    return build([]), build(list(FIXES), score["mixed_topics"])


first_bot, final_bot = bots()
titles = final_bot.articles.title.to_dict()          # "get_refund" -> "Request a refund"
mine = st.session_state.setdefault("mine", {})       # the questions this visitor has marked
if "lessons" not in st.session_state:
    st.session_state.lessons = notebook.load()
lessons = st.session_state.lessons                   # what the bot has learned from corrections
# On your own computer, lessons are kept in lessons.csv. Online, each visitor's lessons
# end with the visit, so a stranger can't teach the bot wrong answers for everyone.
ON_MY_COMPUTER = (st.context.headers.get("Host") or "").startswith(("localhost", "127.0.0.1"))


def keep_lessons():
    if ON_MY_COMPUTER:
        try:
            notebook.store(lessons)
        except OSError:
            st.session_state.problem = "Could not save lessons.csv. Close it in Excel, then try again."


def ask_final(question):
    """Look in the notebook first. If there is nothing, search as usual."""
    found, topic_ = notebook.look_up(lessons, question, final_bot)
    if not found:
        return (*final_bot.ask(question), False)
    text = final_bot.articles.answer[topic_] if topic_ else "Sorry, I can only help with questions about the shop."
    return topic_, text, True


def check(bot, question, right_topic):
    """'Right', or 'Wrong: ' and the cause."""
    picked = bot.find_topic(question)
    if picked == right_topic:
        return "Right"
    if right_topic is None:
        return "Wrong: should not have answered"
    return "Wrong: " + why_wrong(bot, question, right_topic).lower()


def save(question, right_topic):
    """Add a marked question to the live list. The same question replaces the old one."""
    mine[question] = {"You asked": question, "Right article": titles.get(right_topic, NOT_SHOP),
                      "Before the fixes": check(first_bot, question, right_topic),
                      "After the fixes": check(final_bot, question, right_topic),
                      "If you ask again": "Right" if ask_final(question)[0] == right_topic else "Wrong"}


st.title("Why Did the Chatbot Get It Wrong?")
st.write("I tested an online shop's chatbot with 100 customer questions, found out why it failed, and fixed it.")
a, b = st.columns(2)
a.metric("Right answers before", f"{score['first']}%")
b.metric("Right answers after", f"{score['final']}%", f"+{score['final'] - score['first']} points")

ask, mistakes = st.tabs(["Ask the chatbot", "See the mistakes"])
with ask:
    q = st.text_input("Ask something about an order, delivery, refund, invoice or account",
                      "where can I see my bill?").strip()
    if q:
        for name in ["Before the fixes", "After the fixes"]:
            topic, answer, learned = (*first_bot.ask(q), False) if name == "Before the fixes" else ask_final(q)
            with st.container(border=True):
                st.caption(name + (" · 🎓 learned from a correction" if learned else ""))
                if topic:
                    st.write(f"**{titles[topic]}**")
                st.write(answer)

        st.write("**Is the last answer right?**")
        yes, no, _ = st.columns([1, 1, 3])
        if yes.button("👍 Yes", key="yes" + q, width="stretch"):
            st.session_state.pop("asking", None)
            save(q, topic)
        if no.button("👎 No", key="no" + q, width="stretch"):
            st.session_state.asking = q
        if st.session_state.get("asking") == q:
            options = [t for t in [*titles, NOT_SHOP] if t != (topic or NOT_SHOP)]
            right = st.selectbox("Which article is the right one?", options, index=None, key="pick" + q,
                                 placeholder="Choose one", format_func=lambda t: titles.get(t, t))
            if st.button("Save", key="save" + q):
                if right is None:
                    st.warning("Choose an article first.")
                else:
                    st.session_state.pop("asking")
                    right = None if right == NOT_SHOP else right
                    notebook.learn(lessons, q, right, final_bot)
                    keep_lessons()
                    save(q, right)
                    st.rerun()
        if q in mine and st.session_state.get("asking") != q:
            st.success("Saved. Open **See the mistakes** to see it in the list.")
        if "problem" in st.session_state:
            st.warning(st.session_state.pop("problem"))

with mistakes:
    st.subheader("Your questions (live)")
    if mine:
        table = pd.DataFrame(mine.values()).iloc[::-1]
        c1, c2, c3 = st.columns(3)
        c1.metric("You marked", len(table))
        c2.metric("Wrong before", int((table["Before the fixes"] != "Right").sum()))
        c3.metric("Wrong after", int((table["After the fixes"] != "Right").sum()))
        st.dataframe(table, hide_index=True, width="stretch")
        st.caption("This list is empty again when you reload the page.")
    else:
        st.info("Ask the chatbot something, then click 👍 or 👎. Your question shows up here.")

    if lessons:
        st.subheader("What the bot has learned")
        st.dataframe(pd.DataFrame([{"Question": k, "Right article": titles.get(v, NOT_SHOP)}
                                   for k, v in reversed(lessons.items())]), hide_index=True, width="stretch")
        if st.button("Forget everything it learned"):
            lessons.clear()
            keep_lessons()
            st.rerun()

    st.subheader("The test with 100 questions")
    st.caption("This is the finished test. It does not change when you ask something.")
    st.image(str(HERE / "results" / "chart.png"))
    which = st.radio("Show mistakes from", ["First version", "Final version"], horizontal=True)
    file = "first_version.csv" if which == "First version" else "final_version.csv"
    t = pd.read_csv(HERE / "results" / file)
    t = t[t.result == "wrong"].drop(columns="result")
    t.columns = ["Customer asked", "Right topic", "Bot picked", "Cause"]
    cause = st.selectbox("Cause", ["All"] + sorted(t.Cause.unique()))
    st.dataframe(t if cause == "All" else t[t.Cause == cause], hide_index=True, width="stretch")
