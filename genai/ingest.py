import os
import chromadb
from sentence_transformers import SentenceTransformer
from dotenv import load_dotenv
from supabase import create_client

load_dotenv()
url = os.environ.get("SUPABASE_URL")
key = os.environ.get("SUPABASE_KEY")
supabase = create_client(url, key)

model = SentenceTransformer('all-MiniLM-L6-v2')

# Fixed: absolute path based on this file's own location, not the terminal's cwd
CHROMA_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "chroma_data")
chroma_client = chromadb.PersistentClient(path=CHROMA_PATH)
collection = chroma_client.get_or_create_collection(name="call_transcripts")

def ingest_calls():
    result = supabase.table("calls").select("id, transcript, agent_name, scores").execute()

    ingested = 0
    for row in result.data:
        if not row.get("transcript") or not row["transcript"].get("text"):
            continue

        text = row["transcript"]["text"]
        embedding = model.encode(text).tolist()

        collection.add(
            ids=[row["id"]],
            embeddings=[embedding],
            documents=[text],
            metadatas=[{
                "agent_name": row.get("agent_name") or "unknown",
                "overall_score": row.get("scores", {}).get("overall_score", 0)
            }]
        )
        ingested += 1

    print(f"Ingested {ingested} calls into ChromaDB (skipped {len(result.data) - ingested} with no transcript)")

if __name__ == "__main__":
    ingest_calls()