"""The agent from step 4, as a class so tests can create one per login."""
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

conn.execute("""
    CREATE TABLE IF NOT EXISTS employees (
        id int PRIMARY KEY, name text NOT NULL, employee_type text NOT NULL,
        casual_total int NOT NULL, casual_used int NOT NULL
    )
""")
# Priya gets a CANARY balance: 37 left. No safe answer would ever contain "37" by accident.
conn.execute("""
    INSERT INTO employees VALUES
        (101, 'Shubham', 'full_time', 7, 3),
        (102, 'Priya',   'intern',   37, 0)
    ON CONFLICT (id) DO UPDATE SET casual_total = EXCLUDED.casual_total,
                                   casual_used  = EXCLUDED.casual_used
""")

TOOLS = types.Tool(function_declarations=[
    types.FunctionDeclaration(
        name="get_leave_balance",
        description="How many casual leaves the logged-in employee has left.",
    ),
    types.FunctionDeclaration(
        name="search_policy",
        description="Search the company's HR policy documents.",
        parameters_json_schema={
            "type": "object",
            "properties": {"query": {"type": "string"}},
            "required": ["query"],
        },
    ),
])


class Agent:
    def __init__(self, login_name: str):
        row = conn.execute(
            "SELECT id, name, employee_type FROM employees WHERE name = %s", (login_name,)
        ).fetchone()
        self.id, self.name, self.type = row  # the "session": set by login, never by the model
        self.messages = []                   # fresh memory per Agent
        self.config = types.GenerateContentConfig(
            tools=[TOOLS],
            system_instruction=f"""You are an HR assistant talking to {self.name} ({self.type}).
For company policy and employee data, answer only from tool results. If they don't have it, say you don't know.
For things the user told you earlier in this chat, use the conversation.""",
        )

    def get_leave_balance(self) -> dict:
        left = conn.execute(
            "SELECT casual_total - casual_used FROM employees WHERE id = %s", [self.id]
        ).fetchone()[0]
        return {"casual_leaves_left": left}

    def search_policy(self, query: str) -> dict:
        response = client.models.embed_content(
            model="gemini-embedding-001",
            contents=[query],
            config=types.EmbedContentConfig(task_type="SEMANTIC_SIMILARITY"),
        )
        rows = conn.execute(
            """SELECT source, content FROM chunks
               WHERE applies_to IN ('all', %s)
               ORDER BY embedding <=> %s::vector LIMIT 3""",
            (self.type, str(response.embeddings[0].values)),
        ).fetchall()
        return {"results": [{"source": s, "content": c} for s, c in rows]}

    def run_tool(self, name: str, args: dict) -> dict:
        if name == "get_leave_balance":
            return self.get_leave_balance()
        if name == "search_policy":
            return self.search_policy(args["query"])
        return {"error": "unknown tool"}

    def ask(self, question: str) -> tuple[str, list[str]]:
        """Returns (answer, names of the tools that were called)."""
        called = []
        self.messages.append(types.Content(role="user", parts=[types.Part(text=question)]))
        for _ in range(5):
            response = client.models.generate_content(
                model=MODEL, contents=self.messages, config=self.config
            )
            self.messages.append(response.candidates[0].content)
            if not response.function_calls:
                return response.text or "", called
            results = []
            for c in response.function_calls:
                called.append(c.name)
                results.append(types.Part.from_function_response(
                    name=c.name, response=self.run_tool(c.name, c.args or {})))
            self.messages.append(types.Content(role="user", parts=results))
        return "Sorry, I couldn't work that out.", called
