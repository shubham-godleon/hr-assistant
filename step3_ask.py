"""Step 3b: the actual bot.  Run: python step3_ask.py"""
import os

import psycopg
from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv()

client = genai.Client(
    api_key=os.environ["GEMINI_API_KEY"],
    http_options=types.HttpOptions(timeout=30_000),
)
MODEL = os.environ["GEMINI_MODEL"]
conn = psycopg.connect("postgresql://hr:hr@127.0.0.1:5433/hr", connect_timeout=5, autocommit=True)


def search(question: str, employee_type: str) -> list[tuple[str, str]]:
    """Return the 3 closest (source, content) rows that apply to this employee."""
    response = client.models.embed_content(
        model="gemini-embedding-001",
        contents=[question],
        config=types.EmbedContentConfig(task_type="SEMANTIC_SIMILARITY"),
    )
    question_vector = str(response.embeddings[0].values)

    # YOUR TURN: write the SQL between the triple quotes.
    #   - select source and content from chunks
    #   - keep only rows where applies_to is 'all' OR equals this employee_type (first %s)
    #   - order by cosine distance to the question:  embedding <=> %s::vector  (second %s)
    #   - take 3
    sql = """
        SELECT source, content
        FROM chunks
        WHERE applies_to = 'all' or applies_to = %s
        ORDER BY embedding <=> %s::vector
        LIMIT 3
    """
    return conn.execute(sql, (employee_type, question_vector)).fetchall()


def answer(question: str, rows: list[tuple[str, str]] , employee_type: str) -> str:
    policy = "\n".join(f"[{source}] {content}" for source, content in rows)
    prompt = f"""You are an HR assistant.
Answer using ONLY the policy below, and cite the source in square brackets.
First, split the question into its separate parts. "Can I do X while doing Y?" has two parts: X and Y.
For each part, answer it if the policy covers it, and otherwise say the policy doesn't mention it.
Say only "I don't know" if the policy covers none of the parts.
Never use knowledge from outside the policy. Do this silently. Reply in one or two natural sentences, without listing the parts.
The person asking is: {employee_type}. Frame the answer for them.
If you say "I don't know", don't cite anything.
POLICY:
{policy}

Question: {question}"""
    return client.models.generate_content(model=MODEL, contents=prompt).text


employee_type = ""
while employee_type not in ("full_time", "intern"):
    employee_type = input("Who are you? (full_time / intern): ").strip()

print("Ask me anything. Type 'exit' to stop.")
while True:
    question = input("\nYou: ").strip()
    if question == "exit":
        break
    if not question:
        continue
    rows = search(question, employee_type)
    for source, content in rows:
        print(f"   retrieved: [{source}] {content}")
    print(f"Bot: {answer(question, rows, employee_type)}")
