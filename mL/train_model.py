import os
import pandas as pd
import joblib
from dotenv import load_dotenv
from supabase import create_client
from sklearn.model_selection import train_test_split
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_absolute_error

# ---------- Step 1: Connect to Supabase and load data ----------

load_dotenv()

url = os.environ.get("SUPABASE_URL")
key = os.environ.get("SUPABASE_KEY")
supabase = create_client(url, key)

result = supabase.table("calls").select("*").execute()
df = pd.DataFrame(result.data)

print(f"Loaded {len(df)} calls from Supabase")

if len(df) < 10:
    print("Not enough calls to train on. Run generate_synthetic_data.py first, or upload more real calls.")
    exit()

# ---------- Step 2: Feature engineering ----------

def extract_features(row):
    transcript = row.get("transcript")
    if not transcript:
        return None
    utterances = transcript.get("utterances", [])
    if not utterances:
        return None

    total = len(utterances)
    positive = sum(1 for u in utterances if u.get("sentiment") == "POSITIVE")
    negative = sum(1 for u in utterances if u.get("sentiment") == "NEGATIVE")
    neutral = total - positive - negative

    agent_words = sum(len(u["text"].split()) for u in utterances if u.get("speaker") == "A")
    customer_words = sum(len(u["text"].split()) for u in utterances if u.get("speaker") == "B")
    talk_ratio = agent_words / customer_words if customer_words > 0 else 0

    full_text = " ".join(u["text"].lower() for u in utterances)
    has_greeting_kw = any(kw in full_text for kw in ["hello", "hi ", "good morning", "good afternoon"])
    has_resolution_kw = any(kw in full_text for kw in ["issue resolved", "been fixed", "all sorted", "processed your refund", "replacement sent", "successfully resolved"])
    return {
        "pct_positive": positive / total,
        "pct_negative": negative / total,
        "pct_neutral": neutral / total,
        "talk_ratio": talk_ratio,
        "word_count": agent_words + customer_words,
        "has_greeting_kw": int(has_greeting_kw),
        "has_resolution_kw": int(has_resolution_kw),
    }

# ---------- Step 3: Build training dataset ----------

features_list = []
labels_list = []

for _, row in df.iterrows():
    feats = extract_features(row)
    score = row.get("overall_score")
    if feats is not None and score is not None:
        features_list.append(feats)
        labels_list.append(score)

X = pd.DataFrame(features_list)
y = pd.Series(labels_list)

print(f"\nBuilt feature set: {len(X)} usable calls")
print(X.head())
print("Starting model training...")

if len(X) < 10:
    print("Not enough calls have both transcript + score. Check your data.")
    exit()

# ---------- Step 4: Train/test split and train the model ----------

X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)

model = LinearRegression()
model.fit(X_train, y_train)

predictions = model.predict(X_test)
mae = mean_absolute_error(y_test, predictions)

print(f"\n--- Results ---")
print(f"Trained on {len(X_train)} calls, tested on {len(X_test)} calls")
print(f"Mean Absolute Error: {mae:.2f}")

print(f"\nFeature importance (coefficients):")
for feat, coef in zip(X.columns, model.coef_):
    print(f"  {feat}: {coef:.3f}")

print(f"\nSample predictions vs actual LLM scores:")
comparison = pd.DataFrame({
    "actual_llm_score": y_test.values,
    "model_prediction": predictions.round(2)
})
print(comparison)

# ---------- Step 5: Save the trained model ----------

joblib.dump(model, "call_scoring_model.pkl")
print("\nModel saved to ml/call_scoring_model.pkl")