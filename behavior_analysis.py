import pandas as pd


# ==========================================
# LOAD TRANSACTION DATA
# ==========================================

df = pd.read_csv("data/transactions.csv")


# ==========================================
# CREATE USER BEHAVIOR PROFILES
# ==========================================

user_profiles = df.groupby("user_id").agg(
    average_amount=("amount", "mean"),
    average_recent_transactions=("recent_transactions", "mean"),
    average_transaction_hour=("transaction_hour", "mean"),
    average_failed_attempts=("failed_attempts", "mean"),
    total_transactions=("amount", "count")
).reset_index()


# ==========================================
# MOST COMMON TRANSACTION TYPE
# ==========================================

most_common_type = (
    df.groupby("user_id")["transaction_type"]
    .agg(lambda x: x.mode()[0])
    .reset_index()
)

most_common_type.columns = [
    "user_id",
    "usual_transaction_type"
]


# ==========================================
# MERGE PROFILE INFORMATION
# ==========================================

user_profiles = user_profiles.merge(
    most_common_type,
    on="user_id"
)


# ==========================================
# DISPLAY RESULTS
# ==========================================

print("\n====================================")
print("USER BEHAVIOR PROFILES")
print("====================================")

print(
    user_profiles.head(10).to_string(
        index=False
    )
)


# ==========================================
# SAVE PROFILES
# ==========================================

user_profiles.to_csv(
    "data/user_profiles.csv",
    index=False
)


print("\n====================================")
print("SUCCESS!")
print("====================================")

print(
    f"Profiles created: "
    f"{len(user_profiles)}"
)

print(
    "\nSaved to:"
)

print(
    "data/user_profiles.csv"
)