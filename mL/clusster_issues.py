import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.cluster import KMeans

# Step A - Data load karo
df = pd.read_csv("data/bitext_dataset.csv")
texts = df["instruction"].astype(str).tolist()

# Step B - Text ko numbers mein convert karo (TF-IDF)
vectorizer = TfidfVectorizer(max_features=500, stop_words="english")
X = vectorizer.fit_transform(texts)

# Step C - KMeans clustering
NUM_CLUSTERS = 8
kmeans = KMeans(n_clusters=NUM_CLUSTERS, random_state=42, n_init=10)
df["cluster"] = kmeans.fit_predict(X)

print(df[["instruction", "category", "cluster"]].head(20))
df.to_csv("data/clustered_output.csv", index=False)

comparison = df.groupby(['cluster', 'category']).size().unstack(fill_value=0)
print(comparison)