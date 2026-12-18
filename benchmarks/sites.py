"""The 20 public sites and the one question asked of each. Read-only, one page per site per visit.
openlibrary and stackoverflow are skipped by the headline runs (they often failed to load)."""

SITES = [
 ("wikipedia",  "https://en.wikipedia.org/wiki/Forth_Bridge", "On what date was the Forth Bridge officially opened?"),
 ("hackernews", "https://news.ycombinator.com/", "What is the title of the number 1 story?"),
 ("gh-trending","https://github.com/trending", "Which repository is listed first?"),
 ("gh-release", "https://github.com/ggml-org/llama.cpp/releases", "What is the tag of the most recent release?"),
 ("pypi",       "https://pypi.org/project/playwright/", "What is the current version number?"),
 ("huggingface","https://huggingface.co/models?sort=trending", "Which model is listed first?"),
 ("bbc-news",   "https://www.bbc.co.uk/news", "What is the headline of the first news story?"),
 ("bbc-weather","https://www.bbc.co.uk/weather/2648579", "What is today's or tonight's temperature in Glasgow?"),
 ("guardian",   "https://www.theguardian.com/uk", "What is the headline of the first news story?"),
 ("gov-uk",     "https://www.gov.uk/bank-holidays", "What is the date of the next bank holiday in England and Wales?"),
 ("nhs",        "https://www.nhs.uk/conditions/chickenpox/", "How long does it usually take to get better from chickenpox?"),
 ("arxiv",      "https://arxiv.org/list/cs.CL/recent", "What is the title of the first paper listed?"),
 ("mdn",        "https://developer.mozilla.org/en-US/docs/Web/JavaScript/Reference/Global_Objects/Array/at", "What does Array at() return if the index is out of range?"),
 ("python-docs","https://docs.python.org/3/", "Which Python version is this documentation for?"),
 ("gutenberg",  "https://www.gutenberg.org/browse/scores/top", "Which book is number 1 in the Top 100 EBooks yesterday?"),
 ("stackoverflow","https://stackoverflow.com/questions/11227809/why-is-processing-a-sorted-array-faster-than-processing-an-unsorted-array", "What is the one-phrase cause given in the accepted answer?"),
 ("stockanalysis","https://stockanalysis.com/stocks/nvda/", "What is the current NVIDIA share price?"),
 ("books",      "https://books.toscrape.com/catalogue/a-light-in-the-attic_1000/index.html", "What is the price of the book?"),
 ("openlibrary","https://openlibrary.org/works/OL45804W", "Who is the author of this book?"),
 ("bbc-food",   "https://www.bbcgoodfood.com/recipes/cullen-skink", "What is the cooking time?"),
]
