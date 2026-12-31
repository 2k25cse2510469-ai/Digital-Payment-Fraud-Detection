import os
import sqlite3
import pandas as pd

# ==========================================
# BASE PATHS
# ==========================================
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")
DB_PATH = os.path.join(BASE_DIR, "transactions.db")

# Load profiles cache
PROFILES_PATH = os.path.join(DATA_DIR, "user_profiles.csv")
TRANSACTIONS_PATH = os.path.join(DATA_DIR, "transactions.csv")

_profiles_df = None

def get_profiles():
    global _profiles_df
    if _profiles_df is not None:
        return _profiles_df

    if os.path.exists(PROFILES_PATH):
        try:
            _profiles_df = pd.read_csv(PROFILES_PATH)
            return _profiles_df
        except Exception as e:
            print(f"Error loading user profiles: {e}")

    # Fallback to generating from transactions.csv if available
    if os.path.exists(TRANSACTIONS_PATH):
        try:
            df = pd.read_csv(TRANSACTIONS_PATH)
            if "user_id" in df.columns:
                user_profiles = df.groupby("user_id").agg(
                    average_amount=("amount", "mean"),
                    average_recent_transactions=("recent_transactions", "mean"),
                    average_transaction_hour=("transaction_hour", "mean"),
                    average_failed_attempts=("failed_attempts", "mean"),
                    total_transactions=("amount", "count")
                ).reset_index()

                if "transaction_type" in df.columns:
                    most_common_type = (
                        df.groupby("user_id")["transaction_type"]
                        .agg(lambda x: x.mode()[0] if not x.empty else "UPI")
                        .reset_index()
                    )
                    most_common_type.columns = ["user_id", "usual_transaction_type"]
                    user_profiles = user_profiles.merge(most_common_type, on="user_id", how="left")
                else:
                    user_profiles["usual_transaction_type"] = "UPI"

                _profiles_df = user_profiles
                return _profiles_df
        except Exception as e:
            print(f"Error building profiles fallback: {e}")

    _profiles_df = pd.DataFrame(columns=[
        "user_id", "average_amount", "average_recent_transactions",
        "average_transaction_hour", "average_failed_attempts",
        "total_transactions", "usual_transaction_type"
    ])
    return _profiles_df


def get_user_profile_from_db(user_id):
    """Query transactions.db for historical transactions of user_id."""
    if not os.path.exists(DB_PATH):
        return None

    try:
        conn = sqlite3.connect(DB_PATH, timeout=5)
        query = """
            SELECT amount, transaction_type, transaction_hour, recent_transactions, failed_attempts
            FROM transactions
            WHERE user_id = ?
        """
        df = pd.read_sql_query(query, conn, params=(user_id,))
        conn.close()

        if df.empty or len(df) < 1:
            return None

        avg_amount = float(df["amount"].mean())
        avg_recent = float(df["recent_transactions"].mean())
        avg_hour = float(df["transaction_hour"].mean())
        avg_failed = float(df["failed_attempts"].mean())
        total_tx = len(df)
        usual_type = df["transaction_type"].mode()[0] if not df["transaction_type"].empty else "UPI"

        return {
            "user_id": user_id,
            "average_amount": avg_amount,
            "average_recent_transactions": avg_recent,
            "average_transaction_hour": avg_hour,
            "average_failed_attempts": avg_failed,
            "total_transactions": total_tx,
            "usual_transaction_type": usual_type,
            "source": "database"
        }
    except Exception as e:
        print(f"DB profile lookup error: {e}")
        return None


# ==========================================
# FUNCTION TO ANALYZE USER BEHAVIOR
# ==========================================
def analyze_user_behavior(
    user_id,
    amount,
    transaction_type,
    transaction_hour,
    recent_transactions,
    failed_attempts
):
    """
    Analyse individual user behaviour using historical transaction patterns.
    Detects unusual transaction amounts, timings, transaction frequency,
    payment methods, and failed attempts.
    Returns:
        dict: {
            "behavior_score": int (0-100),
            "risk_level": "LOW" | "MEDIUM" | "HIGH",
            "risk_factors": list of strings,
            "baseline": dict of historical averages (or None)
        }
    """
    user_id = str(user_id).strip() if user_id else "UNKNOWN"
    profiles = get_profiles()

    profile = None

    # 1. First check profiles dataset
    match = profiles[profiles["user_id"] == user_id]
    if not match.empty:
        row = match.iloc[0]
        profile = {
            "user_id": user_id,
            "average_amount": float(row.get("average_amount", 5000)),
            "average_recent_transactions": float(row.get("average_recent_transactions", 2)),
            "average_transaction_hour": float(row.get("average_transaction_hour", 14)),
            "average_failed_attempts": float(row.get("average_failed_attempts", 0)),
            "total_transactions": int(row.get("total_transactions", 1)),
            "usual_transaction_type": str(row.get("usual_transaction_type", "UPI")),
            "source": "historical_profile"
        }
    else:
        # 2. Check dynamic database history
        db_profile = get_user_profile_from_db(user_id)
        if db_profile:
            profile = db_profile

    # If user has no historical records anywhere
    if profile is None:
        # First-time user heuristics
        score = 0
        risk_factors = []

        if amount > 50000:
            score += 25
            risk_factors.append(f"First-time user with high transaction amount (₹{amount:,.2f})")
        if transaction_hour < 5 or transaction_hour > 23:
            score += 15
            risk_factors.append(f"First-time transaction initiated during unusual overnight hours ({transaction_hour:02d}:00)")
        if recent_transactions > 5:
            score += 20
            risk_factors.append(f"High burst frequency for new user ({recent_transactions} recent transactions)")
        if failed_attempts >= 3:
            score += 25
            risk_factors.append(f"Multiple failed security verification attempts ({failed_attempts} attempts)")

        if not risk_factors:
            risk_factors.append("New user with no prior baseline; initial behavior within normal thresholds")

        score = min(score, 100)
        risk_level = "LOW" if score < 30 else ("MEDIUM" if score < 70 else "HIGH")

        return {
            "behavior_score": score,
            "risk_level": risk_level,
            "risk_factors": risk_factors,
            "baseline": None
        }

    score = 0
    risk_factors = []

    # ======================================
    # 1. AMOUNT CHECK
    # ======================================
    average_amount = profile["average_amount"]
    if average_amount > 0:
        amount_ratio = amount / average_amount
        if amount_ratio >= 3.0:
            score += 35
            risk_factors.append(
                f"Transaction amount (₹{amount:,.2f}) is {amount_ratio:.1f}x higher than user's normal average (₹{average_amount:,.2f})"
            )
        elif amount_ratio >= 2.0:
            score += 20
            risk_factors.append(
                f"Transaction amount (₹{amount:,.2f}) significantly exceeds user's normal average (₹{average_amount:,.2f})"
            )
        elif amount_ratio >= 1.5:
            score += 10
            risk_factors.append(
                f"Transaction amount is moderately above user average (₹{average_amount:,.2f})"
            )

    # ======================================
    # 2. PAYMENT METHOD CHECK
    # ======================================
    usual_type = str(profile["usual_transaction_type"]).strip().lower().replace(" ", "")
    current_type = str(transaction_type).strip().lower().replace(" ", "")

    if usual_type and current_type and usual_type != current_type:
        score += 15
        risk_factors.append(
            f"Unusual payment method '{transaction_type}' differs from user's customary method '{profile['usual_transaction_type']}'"
        )

    # ======================================
    # 3. TRANSACTION HOUR / TIMING CHECK
    # ======================================
    normal_hour = profile["average_transaction_hour"]
    hour_difference = abs(transaction_hour - normal_hour)

    if hour_difference > 8:
        score += 20
        risk_factors.append(
            f"Transaction time ({transaction_hour:02d}:00) deviates by {hour_difference:.0f} hrs from regular activity time (~{int(normal_hour):02d}:00)"
        )
    elif hour_difference > 5:
        score += 10
        risk_factors.append(
            f"Transaction time ({transaction_hour:02d}:00) differs from user's typical daily pattern"
        )

    # Overnight penalty
    if (transaction_hour < 5 or transaction_hour >= 23) and int(normal_hour) >= 8 and int(normal_hour) <= 21:
        score += 10
        risk_factors.append(f"Odd-hour transaction ({transaction_hour:02d}:00) outside normal waking hours")

    # ======================================
    # 4. RECENT TRANSACTIONS / FREQUENCY CHECK
    # ======================================
    normal_recent = profile["average_recent_transactions"]
    if recent_transactions > max(normal_recent * 2.5, 6):
        score += 20
        risk_factors.append(
            f"Sudden surge in transaction frequency ({recent_transactions} transactions vs baseline {normal_recent:.1f})"
        )
    elif recent_transactions > max(normal_recent * 1.8, 4):
        score += 10
        risk_factors.append(
            f"Elevated transaction frequency ({recent_transactions} recent attempts)"
        )

    # ======================================
    # 5. FAILED ATTEMPTS CHECK
    # ======================================
    normal_failed = profile["average_failed_attempts"]
    if failed_attempts >= 4:
        score += 25
        risk_factors.append(
            f"Critical authentication failure count ({failed_attempts} failed attempts detected)"
        )
    elif failed_attempts > normal_failed + 1.5 or failed_attempts >= 2:
        score += 15
        risk_factors.append(
            f"Higher than normal failed payment/PIN attempts ({failed_attempts} attempts)"
        )

    # Cap score at 100
    score = min(score, 100)

    # Risk level classification
    if score < 30:
        risk_level = "LOW"
    elif score < 70:
        risk_level = "MEDIUM"
    else:
        risk_level = "HIGH"

    if not risk_factors:
        risk_factors.append("Transaction behavior closely matches user's historical profile")

    return {
        "behavior_score": score,
        "risk_level": risk_level,
        "risk_factors": risk_factors,
        "baseline": profile
    }


# Quick test when executed standalone
if __name__ == "__main__":
    print("\n====================================")
    print("USER BEHAVIOR ANALYSIS TEST")
    print("====================================")

    test_profiles = get_profiles()
    if not test_profiles.empty:
        test_user = test_profiles.iloc[0]["user_id"]
    else:
        test_user = "U0042"

    result = analyze_user_behavior(
        user_id=test_user,
        amount=75000,
        transaction_type="Card",
        transaction_hour=3,
        recent_transactions=12,
        failed_attempts=4
    )

    print(f"\nUser: {test_user}")
    print(f"Behavior Score: {result['behavior_score']}/100")
    print(f"Risk Level: {result['risk_level']}")
    print("Risk Factors:")
    for factor in result["risk_factors"]:
        try:
            print(f"  - {factor}")
        except Exception:
            print(f"  - {factor.encode('ascii', 'replace').decode()}")
