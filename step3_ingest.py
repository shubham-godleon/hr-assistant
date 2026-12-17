"""Step 3a: put our chunks into Postgres.  Run: python step3_ingest.py"""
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

# (source, applies_to, content)
chunks = [
    ("leave-policy", "all", "Employees get 7 casual leaves per year. Unused casual leaves expire on 31 December."),
    ("notice-policy", "full_time", "The notice period for all full-time employees is 60 days."),
    ("intern-policy", "intern", "Interns have a notice period of 30 days."),
    ("wfh-policy", "all", "Employees may work from home up to 2 days a week with manager approval."),
    ("payroll-policy", "all", "Salaries are credited on the last working day of every month."),
    ("timing-policy", "all", "Office hours are 10 AM to 7 PM, Monday to Friday."),
]

response = client.models.embed_content(
    model="gemini-embedding-001",
    contents=[content for _, _, content in chunks],
    config=types.EmbedContentConfig(task_type="SEMANTIC_SIMILARITY"),
)
vectors = [e.values for e in response.embeddings]

with psycopg.connect("postgresql://hr:hr@127.0.0.1:5433/hr", connect_timeout=5) as conn:
    conn.execute("CREATE EXTENSION IF NOT EXISTS vector")
    conn.execute("""
        CREATE TABLE IF NOT EXISTS chunks (
            id         serial PRIMARY KEY,
            source     text         NOT NULL,
            applies_to text         NOT NULL,
            content    text         NOT NULL,
            embedding  vector(3072) NOT NULL
        )
    """)
    conn.execute("TRUNCATE chunks")  # so running this twice doesn't duplicate rows

    for (source, applies_to, content), vector in zip(chunks, vectors):
        conn.execute(
            "INSERT INTO chunks (source, applies_to, content, embedding) VALUES (%s, %s, %s, %s::vector)" ,
            (source, applies_to, content, str(vector))
        )

    count = conn.execute("SELECT count(*) FROM chunks").fetchone()[0]
    print(f"{count} chunks stored")
