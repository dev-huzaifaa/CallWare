from fastapi import FastAPI, UploadFile, File, Form, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from db import supabase
from stt import transcribe_audio
from insights import generate_insights
from scoring import score_transcript, guardrail_check
import sys
from pathlib import Path
import uuid
import re

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from genai.rag import ask_about_calls

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.post("/upload")
async def upload_call(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    agent_name: str = Form(None)
):
    file_bytes = await file.read()
    file_path = f"{uuid.uuid4()}_{file.filename}"

    supabase.storage.from_("call-recordings").upload(file_path, file_bytes)
    audio_url = supabase.storage.from_("call-recordings").get_public_url(file_path)
    customer_label = f"Customer-{uuid.uuid4().hex[:6]}"

    result = supabase.table("calls").insert({
    "audio_url": audio_url,
    "agent_name": agent_name,
    "customer_label": customer_label,
    "scores": {"status": "processing"}
}).execute()

    call_id = result.data[0]["id"]
    background_tasks.add_task(process_call, call_id, audio_url)

    return {"call_id": call_id, "status": "processing"}


@app.get("/insights")
def get_insights():
    return generate_insights()


def get_sentiment_for_text(text, sentiment_results):
    # Remove speaker tags like [Speaker:1], [Speaker:A], etc.
    def clean_text(t):
        t_cleaned = re.sub(r'\[speaker:\s*\w+\]', '', t, flags=re.IGNORECASE)
        return t_cleaned.strip().lower()

    text_clean = clean_text(text)
    matched_sentiments = []

    for result in (sentiment_results or []):
        result_text = clean_text(result.text)
        if result_text and (result_text in text_clean or text_clean in result_text):
            # Extract actual sentiment string robustly
            sentiment_val = result.sentiment.value if hasattr(result.sentiment, 'value') else str(result.sentiment)
            sentiment_str = str(sentiment_val).split('.')[-1].upper()
            matched_sentiments.append(sentiment_str)

    if not matched_sentiments:
        return "NEUTRAL"
    # Agar multiple sentences match hue, sabse "strong" wala sentiment le lo
    if "NEGATIVE" in matched_sentiments:
        return "NEGATIVE"
    if "POSITIVE" in matched_sentiments:
        return "POSITIVE"
    return "NEUTRAL"


#pipline connection
def process_call(call_id: str, audio_url: str):
    transcript = transcribe_audio(audio_url)
    print(f"Transcript status: {transcript.status}")
    print(f"Transcript text: {repr(transcript.text)}")
    print(f"SENTIMENT ANALYSIS DATA: {transcript.sentiment_analysis}")
    print(f"NUMBER OF SENTIMENT RESULTS: {len(transcript.sentiment_analysis or [])}")
    if transcript.status == "error":
        print(f"Transcription failed for call {call_id}: {transcript.error}")
        supabase.table("calls").update({
            "scores": {"status": "failed", "error": str(transcript.error)}
        }).eq("id", call_id).execute()
        return

    if not transcript.text or transcript.text.strip() == "":
        print(f"Empty transcript for call {call_id}")
        supabase.table("calls").update({
            "scores": {"status": "failed", "error": "Empty transcript - no speech detected"}
        }).eq("id", call_id).execute()
        return

    scores = score_transcript(transcript.text)
    scores = guardrail_check(transcript.text, scores)

    supabase.table("calls").update({
        "transcript": {"text": transcript.text, "utterances": [
           {
               "speaker": u.speaker,
               "text": u.text,
               "sentiment": get_sentiment_for_text(u.text, transcript.sentiment_analysis)
           }
           for u in (transcript.utterances or [])
        ]},
        "scores": scores,
        "overall_score": scores["overall_score"]
    }).eq("id", call_id).execute()

@app.get("/calls")
def get_calls():
 result = supabase.table("calls").select("*").order("created_at", desc=True).execute()
 return result.data

@app.get("/ask")
def ask(query: str):
    answer = ask_about_calls(query)
    return {"answer": answer}