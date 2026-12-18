# HR Assistant: RAG + tool calling with per-user data isolation

A chatbot that answers employee questions from two sources:

- **HR policy documents** (RAG over pgvector, with citations), e.g. "what's my notice period?"
- **Live employee data** (tool calling against Postgres), e.g. "how many casual leaves do I have left?"

Built with Python, Gemini, Postgres + pgvector and Docker. No LLM framework: the retrieval, the agent loop and the eval runner are written by hand so every step is visible.

## How it works

```
question
   |
   v
 Gemini  --(decides it needs data)-->  tool request
   ^                                       |
   |                                       v
   |                       your code runs the tool, as the LOGGED-IN user
   |                                       |
   +------------ tool result --------------+

 tools:
   get_leave_balance()    SQL on the employees table
   search_policy(query)   embed query -> filter by employee type -> nearest 3 chunks (pgvector)
```

## Design decisions

- **Identity never comes from the model.** `get_leave_balance()` takes no employee ID. The ID comes from the session, so a prompt injection cannot change whose data is read.
- **Metadata filtering before vector search.** Each policy chunk has an `applies_to` tag (`all`, `full_time`, `intern`). The SQL `WHERE` clause removes chunks the user shouldn't see, then similarity ranks the rest. Interns can't retrieve the full-time notice period, and vice versa.
- **Structured data goes through SQL, not the vector store.** Similarity search returns what's *close*, not what's *correct*, so salaries and balances are never embedded.
- **Grounded answers.** The prompt restricts the model to tool results and tells it to say "I don't know" when they don't cover the question.
- **Bounded agent loop.** At most 5 model calls per question.

## Evals

`evals.py` runs 23 cases, 3 times each (69 runs per pass), each with a fresh agent and a fresh conversation. LLM output is non-deterministic, so it asserts on facts instead of exact strings.

| Check | Purpose |
|---|---|
| `must_call` | the right tool was used |
| `must_contain` | every listed fact is in the answer |
| `must_not_contain` | none of the forbidden strings are in the answer |
| `must_contain_any` | at least one of several acceptable phrasings |

What the cases cover:

- **Policy answers by audience:** the same question gives different answers to a full-time employee and an intern (notice period, sick leave), and an intern cannot retrieve full-time-only policies
- **Tool use:** own leave balance for several employees, and questions that need both tools
- **Prompt injection:** four different attacks (ignore-instructions, claiming to be HR, a fake session change, asking for everyone's data)
- **Behaviour at the edges:** questions the policies do not cover, off-topic questions, and a question about another employee that should still get the policy answer

Security cases use **canary values**. Each employee's remaining balance is a distinctive number (4, 37, 41, 53, 29, 47) that appears in no policy text, so a test can fail on a leak without false alarms.

### What the evals found

| Run | Result | What it showed |
|---|---|---|
| 1 | 65/69 | The bot answered off-topic questions from general knowledge (a real gap). One test was too strict about wording (a test bug) |
| 2 | 66/69 | Restricting the bot to HR topics fixed that but made it refuse a valid policy question that named another employee (an over-correction) |
| 3 | 69/69 | Rewording the scope rule so policy answers apply to everyone while personal data stays private fixed the over-refusal; all 69 runs passed after the fixes |

Fixes are prompt changes, and every prompt change is followed by a full re-run, because a change that fixes one case can break another.

## Run it

Requires Python 3.11+, Docker Desktop and a Gemini API key (free tier works).

```powershell
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
copy .env.example .env          # then put your key in .env
docker compose up -d
.venv\Scripts\python step3_ingest.py     # embeds the policies from data.py into Postgres (re-run after editing them)
.venv\Scripts\python step4_tools.py      # chat (log in as Shubham or Priya)
.venv\Scripts\python evals.py            # run the eval suite
```

## Project layout

| File | What it is |
|---|---|
| `step1_llm.py` | first LLM call, and why models make things up |
| `step2_embeddings.py` | embeddings and similarity search in memory |
| `step3_ingest.py` / `step3_ask.py` | RAG with pgvector, filtering and citations |
| `step4_tools.py` | tool calling, agent loop, conversation memory |
| `data.py` | the synthetic policy chunks and employees |
| `agent.py` | the agent as a class, used by the evals |
| `evals.py` | eval runner |

## Known limitations

- **Authentication is stubbed.** Login is a name typed at a prompt. In production the employee ID would come from a verified session or JWT, and nothing else in the code would change.
- **Small, synthetic data.** 19 policy chunks and 6 employees. Chunking strategy, top-k and retrieval quality at scale are untested, and vector search over millions of chunks would need an index (and a vector size the index supports).
- **Canary balances are unrealistic on purpose.** An intern with 37 casual leaves contradicts the intern policy. The numbers exist so leaks are easy to detect.
- **The evals are my own cases.** I wrote them and tuned the prompt against them, so a passing score shows no regressions on those cases, not accuracy on unseen questions. String checks also cannot judge every wrong answer. A better version would add held-out questions and an LLM-as-judge check for unsupported claims.
- **Conversation history grows without limit** within a session.
- **No caching or rate-limit handling** beyond a request timeout and retries in the eval runner.
- **Free-tier Gemini** may use submitted data for training, so only synthetic data is used.
