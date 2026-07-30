# Why Did the Chatbot Get It Wrong?

**Right answers went from 44% to 96% after I found and fixed the causes of wrong answers.**

![Chart](results/chart.png)

A small chatbot answers questions for an online shop, such as "where is my refund?".
I asked it 100 customer questions, found out why each wrong answer was wrong, and fixed the causes one by one.

## The three causes

| Cause | What it means | Example from the test |
|---|---|---|
| Different words | The customer's words are not in the right help article | "check my bill from Anna Smith" |
| Similar topics mixed up | The bot picked a similar article | "support entering the new delivery address" |
| Spelling mistake | It works once the spelling is corrected | "I expect a reufnd of 50 euros" |

## Results

| | Different words | Similar topics mixed up | Spelling mistake | Right answers |
|---|---|---|---|---|
| First version | 30 | 25 | 1 | **44%** |
| Fix 1: different words | 0 | 12 | 2 | **86%** |
| Fix 2: similar topics mixed up | 0 | 4 | 0 | **96%** |
| Fix 3: spelling mistake | 0 | 4 | 0 | **96%** |

- **Different words:** added 10 customer questions to each help article.
- **Similar topics mixed up:** added 20 more customer questions to the articles that were mixed up.
- **Spelling mistake:** the bot corrects spelling before it searches.

**Check with 1,000 new questions:** 38% before, 89% after.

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
