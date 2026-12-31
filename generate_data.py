import pandas as pd
import numpy as np

# Reproducible results
np.random.seed(42)

# Number of transactions
n = 1000

# Generate user IDs
user_ids = [
    f"U{np.random.randint(1, 101):04d}"
    for _ in range(n)
]

# Transaction amount
amount = np.random.randint(100, 100000, n)

# Transaction type
transaction_type = np.random.choice(
    ["UPI", "Card", "Wallet", "NetBanking"],
    n
)

# Transaction hour
transaction_hour = np.random.randint(0, 24, n)

# Recent transaction count
recent_transactions = np.random.randint(0, 15, n)

# Location changed
location_changed = np.random.choice(
    [0, 1],
    n,
    p=[0.8, 0.2]
)

# Device changed
device_changed = np.random.choice(
    [0, 1],
    n,
    p=[0.8, 0.2]
)

# Account age in days
account_age_days = np.random.randint(10, 1000, n)

# Failed login/payment attempts
failed_attempts = np.random.randint(0, 6, n)

# International transaction
is_international = np.random.choice(
    [0, 1],
    n,
    p=[0.85, 0.15]
)

# Merchant risk
merchant_risk = np.random.randint(1, 6, n)


# ==========================================
# CREATE FRAUD SCORE
# ==========================================

fraud_score = (
    (amount > 50000) * 2
    + (transaction_hour < 5) * 2
    + (recent_transactions > 8) * 2
    + (location_changed == 1) * 1
    + (device_changed == 1) * 1
    + (account_age_days < 30) * 2
    + (failed_attempts > 2) * 2
    + (is_international == 1) * 1
    + (merchant_risk >= 4) * 2
)


# Convert score into fraud label
is_fraud = (
    fraud_score >= 5
).astype(int)


# ==========================================
# CREATE DATAFRAME
# ==========================================

df = pd.DataFrame({
    "user_id": user_ids,
    "amount": amount,
    "transaction_type": transaction_type,
    "transaction_hour": transaction_hour,
    "recent_transactions": recent_transactions,
    "location_changed": location_changed,
    "device_changed": device_changed,
    "account_age_days": account_age_days,
    "failed_attempts": failed_attempts,
    "is_international": is_international,
    "merchant_risk": merchant_risk,
    "is_fraud": is_fraud
})


# ==========================================
# SAVE DATASET
# ==========================================

df.to_csv(
    "data/transactions.csv",
    index=False
)


print("Dataset generated successfully!")

print("\nDataset shape:")
print(df.shape)

print("\nFirst 10 transactions:")
print(df.head(10))

print("\nFraud distribution:")
print(df["is_fraud"].value_counts())

print("\nUnique users:")
print(df["user_id"].nunique())

print("\nDataset saved to:")
print("data/transactions.csv")