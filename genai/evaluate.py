import sys
sys.path.append('../backend')
from evals_label import HUMAN_LABELS
from dotenv import load_dotenv
import os
from supabase import create_client
from scoring import score_transcript

load_dotenv()
url = os.environ.get("SUPABASE_URL")
key = os.environ.get("SUPABASE_KEY")
supabase = create_client(url, key)

def run_evaluation():
    total = 0
    score_diffs = []
    resolution_matches = 0
    for call_id, human_label in HUMAN_LABELS.items():
        # CHANGE: ab sirf transcript uthate hain, purana score nahi
        result = supabase.table("calls").select("transcript").eq("id", call_id).single().execute()
        transcript_text = result.data["transcript"]["text"]
        # CHANGE: yahan LIVE Groq call ho rahi hai naye prompt ke saath
        llm_data = score_transcript(transcript_text)
        llm_score = llm_data["overall_score"]
        llm_resolved = llm_data["issue_resolved"]
        score_diff = abs(llm_score - human_label["correct_score"])
        score_diffs.append(score_diff)
        
        if llm_resolved == human_label["correct_resolved"]:
            resolution_matches += 1
        total += 1
        print(f"Call {call_id[:8]}: LLM={llm_score}, Human={human_label['correct_score']}, Diff={score_diff:.2f}")
    avg_diff = sum(score_diffs) / total
    resolution_accuracy = (resolution_matches / total) * 100
    
    print(f"\n--- EVALUATION RESULTS ---")
    print(f"Average score difference: {avg_diff:.2f}")
    print(f"Resolution accuracy: {resolution_accuracy:.1f}%")

if __name__ == "__main__":
    run_evaluation()