**AI use:** Claude (Anthropic, Claude Code, Claude Opus 5.5) planned the work, wrote and checked much of the code and
drafted this post from my answers; OpenAI Codex (GPT-5.6-Terra) wrote most of the engine; Purdue GenAI Studio
(gpt-oss:120b) reads 10-K filings inside the system. The analysis choices and the decision are mine.

**Education, not investment advice.**

# I built a system that refused to buy NVIDIA, Lilly and Google. I think it might be wrong, and that is the point.

For my FIN 439 capstone at Purdue I built Compass, a web app that joins two halves of finance that usually live apart.
One half values companies: it reads their SEC filings and builds a discounted cash flow model. The other half manages a
portfolio: a $100 million foundation that pays out $750,000 every quarter and needs to earn about 7.35% a year. The
question I wanted it to answer was simple. Should the foundation add any individual stocks, and how much of each?

The answer it gave me was: none.

## What the system does

You type in tickers. For each company, Compass pulls the financial statements the company filed with the SEC, checks
that every number was public by the decision date (September 30, 2026), and values the business. It projects ten years
of sales, profit and reinvestment, discounts the cash flows at the company's cost of capital, and turns that into a
value per share. Then it hands that value to the portfolio side, which applies my rules: a stock is a candidate only if
its price is at least 20% below its value, no stock gets more than 5%, all stocks together get at most 20%, and
purchases are paid for by selling the global stock fund the foundation already owns.

I tested six companies: Tesla, NVIDIA, Eli Lilly, Alphabet, JPMorgan Chase and Nike. Every one failed. Lilly traded at
$1,157 against a model value of $485. NVIDIA traded at $228 against $61. Alphabet at $344 against $167. JPMorgan
could not be valued at all, because banks do not fit this kind of model, and the system says so instead of guessing.

## The part where an AI reads the annual report

Numbers in a database only tell part of the story. The rest is in the words of the annual report: what management says
about growth, margins and spending. So Compass sends the Management's Discussion and Analysis section of each company's
10-K to Purdue's GenAI Studio and asks one question per assumption: do the company's reported figures support my model,
or contradict it? The AI has to back every answer with a quote copied word for word from the filing.

The first time I ran it on Alphabet, it said "not found" for everything. But the filing plainly showed revenue up 15%
and an operating margin of 32%. The AI had answered the question too literally, because I had asked whether the filing
mentioned "the base case," and no annual report does. I wrote down the mistake, changed my rule so that "found nothing"
no longer counts as a clean check, and reworded the question.

The second and third answers were better, and worse. The AI correctly spotted that my growth assumption was below the
latest year. But it also stitched separate sentences together and called them a quote, and it calculated "sales to
capital" by dividing total revenue by one year of capital spending, which is not what that ratio means. My code checks
every quote against the filing, so it rejected those answers. A rejected check means the stock gets nothing. The AI
helped, but it never got to decide.

## Predicting before looking

Before running one test, I wrote down a prediction with every AI tool closed and committed it to GitHub, where the
timestamp proves it came first. I raised Lilly's operating income from $26.3 billion to $30 billion and predicted its
value would rise about 3% and the system would want more Lilly. The value rose 5.8%, and the system still bought
nothing. I had the direction right and the size wrong, because extra profit flows straight into free cash flow while
reinvestment stays the same. The bigger lesson: a higher value does not mean buy. Lilly would have needed a value of
$1,446 to pass my rule.

## Why I am not trusting it yet

Here is my honest conclusion. When a system tells you not to buy some of the best companies in the world, either the
market is too optimistic or the model is too cautious. For NVIDIA and Lilly, today's prices only make sense if sales
grow more than 30% a year for five years. My model caps growth at 15%. I cannot tell from this system which side is
right.

So my recommendation to the foundation has two parts. First, keep the portfolio as it is for now, not because these
stocks are bad, but because the system is not ready to act on them. If the committee wants more aggressive growth, that
is a separate conversation. Second, defer the system: do not approve it for real decisions until it passes a test of
whether its past values predicted later returns, I have reviewed the filing numbers the code had to estimate, and a
higher growth cap has been tested side by side.

## What I learned

The most useful thing I built was not the valuation. It was the set of brakes: the date checks, the review gates, the
quote check on the AI, and the habit of writing a prediction before looking at the answer. Every one of them caught
something. AI wrote a lot of this code and drafted a lot of these words, and it also made real mistakes, from code that
would have sent my email address to the wrong website (caught before it ran) to the wrong ratio. The system is designed to assume that will happen.

The code is public at github.com/mnine393/FIN439-Capstone. It runs locally with one command.
