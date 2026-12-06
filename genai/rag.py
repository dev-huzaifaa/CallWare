import os
import json
import chromadb
from sentence_transformers import SentenceTransformer
from groq import Groq
from dotenv import load_dotenv
from supabase import create_client

load_dotenv()

model = SentenceTransformer('all-MiniLM-L6-v2')

CHROMA_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "chroma_data")
chroma_client = chromadb.PersistentClient(path=CHROMA_PATH)
collection = chroma_client.get_or_create_collection(name="call_transcripts")

client = Groq(api_key=os.environ.get("GROQ_API_KEY"))

# Model name lives in .env so it is easy to change if Groq retires it again
GROQ_MODEL = os.environ.get("GROQ_MODEL", "openai/gpt-oss-120b")

url = os.environ.get("SUPABASE_URL")
key = os.environ.get("SUPABASE_KEY")
supabase = create_client(url, key)


def retrieve_relevant_calls(query: str, n_results: int = 5):
    query_embedding = model.encode(query).tolist()
    results = collection.query(
        query_embeddings=[query_embedding],
        n_results=n_results
    )
    return results


def search_similar_calls(query: str) -> str:
    """For questions about call CONTENT - 'calls about billing', 'rude agents', etc."""
    retrieved = retrieve_relevant_calls(query, n_results=5)
    if not retrieved['documents'] or not retrieved['documents'][0]:
        return "No matching calls found."
    context = "\n\n---\n\n".join([
        f"Call (Agent: {meta.get('agent_name')}, Score: {meta.get('overall_score')}):\n{doc}"
        for doc, meta in zip(retrieved['documents'][0], retrieved['metadatas'][0])
    ])
    return context


def query_call_stats(order_direction: str = "ascending", limit: int = 10, agent_name: str = None) -> str:
    """For questions about single-call NUMBERS/RANKINGS - lowest scores, highest scores, etc.
    Skips calls that have no score or no agent name (NULL sorts first in descending order)."""
    q = (supabase.table("calls")
         .select("id, agent_name, overall_score, scores")
         .not_.is_("overall_score", "null")
         .not_.is_("agent_name", "null"))

    if agent_name:
        q = q.eq("agent_name", agent_name)

    desc = order_direction == "descending"
    q = q.order("overall_score", desc=desc).limit(limit)
    result = q.execute()

    rows = [
        f"{r['agent_name']}: score {r['overall_score']}, resolved: {(r.get('scores') or {}).get('issue_resolved')}"
        for r in result.data
    ]
    return "\n".join(rows) if rows else "No matching calls found."


def agent_leaderboard(order_direction: str = "descending") -> str:
    """Ranks agents by their AVERAGE score across all scored calls."""
    rows = (supabase.table("calls")
            .select("agent_name, overall_score, scores")
            .not_.is_("overall_score", "null")
            .not_.is_("agent_name", "null")
            .execute().data)

    stats = {}
    for r in rows:
        s = stats.setdefault(r["agent_name"], {"n": 0, "total": 0, "resolved": 0})
        s["n"] += 1
        s["total"] += r["overall_score"]
        if (r.get("scores") or {}).get("issue_resolved"):
            s["resolved"] += 1

    board = sorted(
        stats.items(),
        key=lambda kv: kv[1]["total"] / kv[1]["n"],
        reverse=(order_direction == "descending"),
    )
    lines = [
        f"{name}: avg score {s['total'] / s['n']:.2f}, {s['n']} calls, {s['resolved']} resolved"
        for name, s in board
    ]
    return "\n".join(lines) if lines else "No scored calls found."


TOOLS_SCHEMA = [
    {"type": "function", "function": {
        "name": "search_similar_calls",
        "description": "Search for calls similar in CONTENT/TOPIC to a question - e.g. 'calls about billing complaints', 'rude agents', 'shipping delays'. Use for content/topic questions, NOT for rankings or aggregate stats.",
        "parameters": {"type": "object", "properties": {
            "query": {"type": "string"}
        }, "required": ["query"]}
    }},
    {"type": "function", "function": {
        "name": "query_call_stats",
        "description": "Query individual calls by score - the single lowest or highest scoring calls, resolution status of specific calls. Use for 'which call had the lowest score' type questions.",
        "parameters": {"type": "object", "properties": {
            "order_direction": {"type": "string", "enum": ["ascending", "descending"], "description": "ascending = lowest first, descending = highest first"},
            "limit": {"type": "integer", "description": "How many results to return"},
            "agent_name": {"type": "string", "description": "Optional: filter to one specific agent"}
        }, "required": ["order_direction"]}
    }},
    {"type": "function", "function": {
        "name": "agent_leaderboard",
        "description": "Rank agents by their AVERAGE score across all their calls. Use for 'which agent is best / worst / top / struggling overall' questions.",
        "parameters": {"type": "object", "properties": {
            "order_direction": {"type": "string", "enum": ["ascending", "descending"], "description": "descending = best agent first, ascending = worst agent first"}
        }, "required": ["order_direction"]}
    }}
]

AVAILABLE_FUNCTIONS = {
    "search_similar_calls": search_similar_calls,
    "query_call_stats": query_call_stats,
    "agent_leaderboard": agent_leaderboard,
}


def ask_about_calls(query: str):
    messages = [
        {
            "role": "system",
            "content": (
                "You are a QA manager assistant. You have three tools: one for searching call "
                "content/topics, one for single-call score rankings, and one for ranking agents "
                "by average score. For 'which agent is best/worst/top' questions use agent_leaderboard. "
                "Pick whichever tool actually fits the question. Answer using ONLY the tool results - "
                "if the answer isn't there, say so."
            )
        },
        {"role": "user", "content": query}
    ]

    max_turns = 3

    for _ in range(max_turns):
        try:
            response = client.chat.completions.create(
                model=GROQ_MODEL,
                messages=messages,
                tools=TOOLS_SCHEMA,
            )
        except Exception as e:
            return f"I had trouble processing that question. Try rephrasing it more simply. (Error: {str(e)[:100]})"

        response_message = response.choices[0].message
        messages.append(response_message)

        if not response_message.tool_calls:
            return response_message.content

        for tool_call in response_message.tool_calls:
            function_name = tool_call.function.name
            try:
                function_args = json.loads(tool_call.function.arguments or "{}")
                function_to_call = AVAILABLE_FUNCTIONS[function_name]
                function_result = function_to_call(**function_args)
            except Exception as e:
                function_result = f"Tool error: {str(e)[:150]}"

            messages.append({
                "role": "tool",
                "tool_call_id": tool_call.id,
                "name": function_name,
                "content": function_result
            })

    return "Reached max turns without a final answer."


if __name__ == "__main__":
    print(ask_about_calls("which agent is the best?"))