"""
CS-13410 Assignment 1 - ID3 decision tree from scratch (no sklearn tree).
Dataset: Bitext customer-support data + my K-Means 'cluster' column (Callwave project).
Goal: predict the type of customer request (Target) from simple categorical features.
"""
import math
import pandas as pd
from collections import Counter

# ------------------------------------------------------------------
# 1. DATA PREPARATION
# ------------------------------------------------------------------
df = pd.read_csv("clustered_output.csv")          # 26,872 rows

# Group the 11 original categories into 3 classes so the tree stays readable
GROUPS = {
    "ORDER": "Orders", "SHIPPING": "Orders", "DELIVERY": "Orders", "CANCEL": "Orders",
    "REFUND": "Money", "PAYMENT": "Money", "INVOICE": "Money", "SUBSCRIPTION": "Money",
    "ACCOUNT": "Account", "CONTACT": "Account", "FEEDBACK": "Account",
}
df["Target"] = df["category"].map(GROUPS)

# Build categorical attributes (all values are named categories)
words = df["instruction"].str.split().str.len()
df["Question"]    = df["flags"].str.contains("I").map({True: "Yes", False: "No"})      # phrased as a question
df["Placeholder"] = df["instruction"].str.contains(r"\{\{").map({True: "Yes", False: "No"})  # has {{Order Number}} etc.
df["Length"]      = words.apply(lambda w: "Short" if w <= 8 else ("Medium" if w <= 10 else "Long"))
df["Colloquial"]  = df["flags"].str.contains("Q").map({True: "Yes", False: "No"})      # casual wording
df["Cluster"]     = "C" + df["cluster"].astype(str)                                    # K-Means cluster id

ATTRIBUTES = ["Question", "Placeholder", "Length", "Colloquial", "Cluster"]

# Random sample of 90 rows (fixed seed so results can be repeated)
sample = df.sample(n=90, random_state=42)[ATTRIBUTES + ["Target"]].copy()

# Hold out 3 rows (one per class) as Test A, B, C - NOT used for training
tests = sample.groupby("Target").head(1).copy()
tests.index = ["Test A", "Test B", "Test C"][: len(tests)]
train = sample.drop(sample.groupby("Target").head(1).index)

# ------------------------------------------------------------------
# 2. ENTROPY AND INFORMATION GAIN
# ------------------------------------------------------------------
def entropy(labels):
    """Entropy in bits: -sum(p * log2 p) over the classes in 'labels'."""
    total = len(labels)
    counts = Counter(labels)
    return -sum((c / total) * math.log2(c / total) for c in counts.values())

def information_gain(data, attribute, target="Target"):
    """Gain = Entropy(S) - sum(|Sv|/|S| * Entropy(Sv)) over the values v of 'attribute'."""
    total = len(data)
    weighted = 0.0
    for value, subset in data.groupby(attribute):
        weighted += (len(subset) / total) * entropy(subset[target])
    return entropy(data[target]) - weighted

def majority_class(data, target="Target"):
    return Counter(data[target]).most_common(1)[0][0]

# ------------------------------------------------------------------
# 3. ID3 - RECURSIVE TREE BUILDING
# ------------------------------------------------------------------
def build_tree(data, attributes, target="Target", depth=0):
    indent = "    " * depth
    # Stopping rule (a): all rows have the same class -> leaf
    if data[target].nunique() == 1:
        return data[target].iloc[0]
    # Stopping rule (b): no attributes left -> leaf with majority class
    if not attributes:
        return majority_class(data, target)

    # Pick the attribute with the highest information gain
    print(f"{indent}Node: {len(data)} rows, Entropy = {entropy(data[target]):.4f}")
    gains = {a: information_gain(data, a, target) for a in attributes}
    for a, g in sorted(gains.items(), key=lambda kv: -kv[1]):
        print(f"{indent}   Gain({a}) = {g:.4f}")
    best = max(gains, key=gains.get)
    print(f"{indent}   --> split on {best}")

    # A node stores its attribute, its majority class (fallback), and one branch per value
    node = {"attribute": best, "majority": majority_class(data, target), "branches": {}}
    remaining = [a for a in attributes if a != best]
    for value, subset in data.groupby(best):
        print(f"{indent}   [{best} = {value}]")
        node["branches"][value] = build_tree(subset, remaining, target, depth + 1)
    return node

def print_tree(node, depth=0):
    """Indented text display of the finished tree."""
    indent = "    " * depth
    if not isinstance(node, dict):
        print(f"{indent}-> {node}")
        return
    for value, child in node["branches"].items():
        print(f"{indent}{node['attribute']} = {value}")
        print_tree(child, depth + 1)

# ------------------------------------------------------------------
# 4. CLASSIFYING NEW INSTANCES
# ------------------------------------------------------------------
def classify(tree, row):
    """Walk down the tree; return (prediction, list of steps taken)."""
    steps = []
    while isinstance(tree, dict):
        attr = tree["attribute"]
        value = row[attr]
        steps.append(f"{attr} = {value}")
        if value not in tree["branches"]:          # unseen value -> use majority class here
            steps.append("(value not seen in training: use majority class)")
            return tree["majority"], steps
        tree = tree["branches"][value]
    return tree, steps

# ------------------------------------------------------------------
# 5. RUN EVERYTHING
# ------------------------------------------------------------------
if __name__ == "__main__":
    print(f"Sample: {len(sample)} rows | Training: {len(train)} | Test: {len(tests)}")
    print("Class counts in training:", dict(Counter(train['Target'])))
    print(f"Entropy of target (training set) = {entropy(train['Target']):.4f} bits\n")

    print("===== BUILDING THE TREE (entropy and gain at each split) =====")
    tree = build_tree(train, ATTRIBUTES)

    print("\n===== FINAL TREE =====")
    print_tree(tree)

    print("\n===== TEST INSTANCES =====")
    print(tests[ATTRIBUTES + ["Target"]].to_string())

    print("\n===== CLASSIFICATION RESULTS =====")
    for name, row in tests.iterrows():
        pred, steps = classify(tree, row)
        print(f"{name}: predicted = {pred} | actual = {row['Target']}")
        print("   path: " + " -> ".join(steps) + f" -> {pred}")