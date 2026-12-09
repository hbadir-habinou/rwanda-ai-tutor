# Cost and latency at scale
 
Target set by the brief: **10,000 learners × 20 questions = 200,000 questions.**
 
Every figure below is derived from the measured runs in
`docs/05_evaluation_results.md`, not from estimates. Token counts are the means
over the 27 answered questions of the English benchmark; prices are Google's
published list rates for `gemini-3.5-flash-lite`, checked 7 December 2026:
**$0.30 per million input tokens, $2.50 output, $0.03 cached input**, with batch
processing at half price.
 
## What one question costs
 
| | Measured |
|---|---|
| Input tokens per question, mean | 1,792 |
| Output tokens per question, mean | 202 |
| Questions refused before any model call | 3 of 30 → 10% |
 
The refusal rate is not a detail. The out-of-syllabus gate decides before the
model is called, so a refused question in English costs nothing at all. At the
target scale that removes 20,000 of the 200,000 calls.
 
**One exception, added 8 December.** A question written in Kinyarwanda or
French whose first retrieval fails is translated and retried (R-29), which
costs one short call of roughly 60 input and 20 output tokens before the
refusal. A refusal in those languages therefore costs about a thirtieth of an
answer rather than nothing. The measured median latency on such questions is
6 s against 2 s in English, since two model calls replace one.
 
## Annual cost at 200,000 questions
 
180,000 model calls — 322.6 M input tokens, 36.4 M output tokens.
 
| Configuration | Cost | Per 1,000 questions | Per learner per year |
|---|---|---|---|
| Standard rates | **$188** | $0.94 | $0.02 |
| Batch API, 50% off | $94 | $0.47 | $0.01 |
| Context cache on the system prompt (~40% of input) | $153 | $0.76 | $0.02 |
| Batch and cache combined | **$78** | $0.39 | $0.01 |
 
**Cost is not the constraint.** Two cents per learner per year is less than the
photocopying it replaces. Any argument against a cloud tutor in Rwandan schools
has to rest on something other than the API bill, and the rest of this document
is about what that something is.
 
Where the money goes is worth one line: **output is 48% of the bill on 11% of
the tokens**, because generation costs 8.3 times what reading costs. Shortening
answers from 202 to 150 tokens would save about $23 a year — real, but small
enough that answer quality should never be traded for it.
 
## The free tier cannot serve this
 
| | |
|---|---|
| Free-tier allowance, Flash-Lite | 500 requests per day |
| Annual total | 182,500 |
| Needed | 180,000 |
 
The annual totals almost match, and that is a trap. **The cap is daily.** Five
hundred questions a day spread across 10,000 learners is one question per
learner every twenty days. A free-tier deployment is not a cheap version of this
system; it is a different and useless one.
 
This was measured rather than read: the evaluation itself exhausted the free
tier twice in one morning, on two different models, and a client-side timeout
does not cancel a request that has already been counted (R-17, `09_logbook.md`).
 
## Latency
 
| | Cloud | Local, CPU |
|---|---|---|
| Median | 2 s | 151 s |
| p90 | 4 s | 222 s |
| Maximum observed | 20 s | 258 s |
 
Retrieval accounts for 28 to 44 milliseconds of either figure — under 2% of the
cloud total and under 0.03% of the local one. **Nothing in this system is slow
because of the index**, and work on responsiveness belongs entirely on the model
side.
 
### A question not written in English pays one extra round trip
 
Measured on the deployed Space on 9 December. Same question, same answer, the
only difference being the language it was typed in:
 
| | Retrieval |
|---|---|
| Question already in English | 0.022 s |
| Question in French, translated after the first search fails | 0.356 s |
 
The detour is itself a model call, so it also costs tokens: roughly thirty in,
ten out. It runs **only** after a retrieval failure (R-29), so an English
question never pays it and a question in another language pays it once. At a
third of a second it stays invisible next to the two seconds the answer takes.
 
### What the local figure means for a learner
 
Annual machine-days are a misleading way to present local inference. One machine
at 151 seconds per question produces 572 questions a day running without pause,
so 200,000 questions is 350 machine-days — which spread over a school year
sounds like a single computer. It is not, because demand arrives in the evening
and before examinations, not uniformly across 365 days.
 
The figure a learner experiences is the queue:
 
| Learners asking at once | Wait on one local machine | Cloud |
|---|---|---|
| 1 | 3 min | 2 s |
| 5 | 13 min | 2 s |
| 10 | 25 min | 2 s |
| 50 | 2.1 h | 2 s |
| 100 | 4.2 h | 2 s |
 
One class of forty, each asking one question at the end of a lesson, is the
last learner waiting an hour and a half. Serving 500 questions in a peak hour
needs 21 machines of the kind tested.
 
## The hardware floor is real
 
The local model was benchmarked on a 2016 laptop GPU with **2 GB of VRAM**,
which cannot hold a usable model, so inference ran on CPU. This was not a
convenient limitation to report — it is the realistic floor for a Rwandan school
or a well-equipped learner, and it is what produced the 151-second median.
 
Better hardware changes these numbers, and that is precisely the point: it moves
the cost from an operating line of $188 a year to a capital line of one machine
per twenty concurrent learners, bought up front, maintained locally, and
replaced on a cycle. No capital figure is given here because none was measured,
and a made-up hardware price would undermine the measured ones.
 
## What this does not settle
 
Cost and latency both favour the cloud by a wide margin, and neither is the
reason to choose it. The reason is in `05_evaluation_results.md`: six of the
local model's twenty-seven answers contain a physics or arithmetic error. **A
tutor that is wrong about physics once in five is not deployable at any latency
and at any price.**
 
The real constraint is connectivity, which neither of these tables measures. A
learner with no network gets nothing from a two-second cloud median. That is
what the recommendation in `08_recommendation_memo.md` has to answer, and
neither cost nor speed answers it.
 
### Not modelled
 
- **Connectivity cost.** Mobile data borne by learners or schools is not
  included and could exceed the API bill many times over.
- **Operational cost.** Hosting, monitoring, key management and support are not
  priced.
- **Price stability.** The rates above are list prices on one day. Free-tier
  limits on Flash models were observed to be far lower than the figures still
  circulating in guides, and the model used here has a published retirement date
  of July 2027 (R-13).
- **Caching gains are modelled, not measured.** The 40% cached-input assumption
  comes from the share of the prompt that is the fixed system instruction. It
  has not been tested.
 