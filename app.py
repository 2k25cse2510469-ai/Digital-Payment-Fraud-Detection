from flask import Flask, request, jsonify, send_from_directory, send_file
import pickle
import pandas as pd
import sqlite3
import os
import sys
import io
from datetime import datetime
import pdfplumber

# Ensure BASE_DIR is on sys.path for internal imports
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

# Internal modules
from behavior_detector import analyze_user_behavior
from report_generator import generate_fraud_pdf_report

app = Flask(__name__)

# =========================================================
# PROJECT DIRECTORY & BASE CONFIG
# =========================================================
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATABASE = os.path.join(BASE_DIR, "transactions.db")
MODEL_PATH = os.path.join(BASE_DIR, "model.pkl")

# Load trained Random Forest ML pipeline
with open(MODEL_PATH, "rb") as file:
    model = pickle.load(file)

# Cache for latest bulk analysis results
latest_bulk_cache = {
    "summary": {},
    "results": []
}

# =========================================================
# HELPER: NORMALIZE PAYMENT METHOD
# =========================================================
def normalize_transaction_type(val):
    if not val:
        return "UPI"
    val_clean = str(val).strip().lower().replace(" ", "").replace("_", "").replace("-", "")
    if "card" in val_clean or "credit" in val_clean or "debit" in val_clean:
        return "Card"
    elif "wallet" in val_clean:
        return "Wallet"
    elif "net" in val_clean or "bank" in val_clean:
        return "NetBanking"
    return "UPI"

# =========================================================
# DATABASE INITIALIZATION & MIGRATION
# =========================================================
def create_database():
    connection = sqlite3.connect(DATABASE, timeout=10)
    cursor = connection.cursor()

    # Table 1: Individual & Checked Transactions
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS transactions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id TEXT,
            amount REAL,
            transaction_type TEXT,
            transaction_hour INTEGER,
            recent_transactions INTEGER,
            location_changed INTEGER,
            device_changed INTEGER,
            account_age_days INTEGER,
            failed_attempts INTEGER,
            is_international INTEGER,
            merchant_risk INTEGER,
            prediction INTEGER,
            fraud_probability REAL,
            behavior_score REAL,
            behavior_risk TEXT,
            behavior_factors TEXT,
            overall_risk_score REAL,
            overall_risk_level TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    # Migration check for transactions table
    cursor.execute("PRAGMA table_info(transactions)")
    existing_tx_cols = [row[1] for row in cursor.fetchall()]
    tx_cols_to_add = {
        "user_id": "TEXT",
        "behavior_score": "REAL",
        "behavior_risk": "TEXT",
        "behavior_factors": "TEXT",
        "overall_risk_score": "REAL",
        "overall_risk_level": "TEXT"
    }
    for col, dtype in tx_cols_to_add.items():
        if col not in existing_tx_cols:
            cursor.execute(f"ALTER TABLE transactions ADD COLUMN {col} {dtype}")

    # Table 2: Simulated Payments (Module 3 - Separate dedicated record)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS simulated_payments (
            payment_id INTEGER PRIMARY KEY AUTOINCREMENT,
            recipient_name TEXT,
            recipient_reference TEXT,
            user_id TEXT,
            amount REAL,
            transaction_type TEXT,
            transaction_hour INTEGER,
            recent_transactions INTEGER,
            location_changed INTEGER,
            device_changed INTEGER,
            account_age_days INTEGER,
            failed_attempts INTEGER,
            is_international INTEGER,
            merchant_risk INTEGER,
            prediction INTEGER,
            fraud_probability REAL,
            behavior_score REAL,
            behavior_risk TEXT,
            behavior_factors TEXT,
            overall_risk_score REAL,
            overall_risk_level TEXT,
            payment_status TEXT DEFAULT 'PENDING_REVIEW',
            risk_acknowledged INTEGER DEFAULT 0,
            override_reason TEXT,
            reference_code TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            decided_at TIMESTAMP
        )
    """)

    # Migration check for simulated_payments
    cursor.execute("PRAGMA table_info(simulated_payments)")
    existing_sim_cols = [row[1] for row in cursor.fetchall()]
    sim_cols_to_add = {
        "override_reason": "TEXT",
        "reference_code": "TEXT"
    }
    for col, dtype in sim_cols_to_add.items():
        if col not in existing_sim_cols:
            cursor.execute(f"ALTER TABLE simulated_payments ADD COLUMN {col} {dtype}")

    connection.commit()
    connection.close()

create_database()

# =========================================================
# CORS & PREFLIGHT HANDLING
# =========================================================
@app.after_request
def add_cors_headers(response):
    response.headers["Access-Control-Allow-Origin"] = "*"
    response.headers["Access-Control-Allow-Headers"] = "Content-Type,Authorization"
    response.headers["Access-Control-Allow-Methods"] = "GET,POST,OPTIONS,DELETE"
    return response

@app.route("/<path:path>", methods=["OPTIONS"])
@app.route("/api/<path:path>", methods=["OPTIONS"])
def handle_options(path=""):
    return ("", 204)

# =========================================================
# HEALTH CHECK
# =========================================================
@app.route("/health")
@app.route("/api/health")
def health_check():
    return jsonify({
        "status": "online",
        "service": "Digital Payment Fraud Detection",
        "model": "RandomForestClassifier (calibrated)",
        "database": "transactions.db",
        "timestamp": datetime.now().isoformat()
    })

# =========================================================
# STATIC FILE SERVING
# =========================================================
@app.route("/")
def home():
    return send_from_directory(BASE_DIR, "index.html")

@app.route("/payment-simulator")
def payment_simulator():
    return send_from_directory(BASE_DIR, "payment.html")

@app.route("/style.css")
def css():
    return send_from_directory(BASE_DIR, "style.css")

@app.route("/script.js")
def javascript():
    return send_from_directory(BASE_DIR, "script.js")

@app.route("/payment.css")
def payment_css():
    return send_from_directory(BASE_DIR, "payment.css")

@app.route("/payment.js")
def payment_js():
    return send_from_directory(BASE_DIR, "payment.js")

@app.route("/test_transactions.csv")
def serve_test_csv():
    return send_from_directory(BASE_DIR, "test_transactions.csv")

@app.route("/test_transactions.xlsx")
def serve_test_xlsx():
    return send_from_directory(BASE_DIR, "test_transactions.xlsx")

@app.route("/test_transactions.pdf")
def serve_test_pdf():
    return send_from_directory(BASE_DIR, "test_transactions.pdf")

@app.route("/confusion_matrix.png")
def confusion_matrix_image():
    return send_from_directory(BASE_DIR, "confusion_matrix.png")

@app.route("/roc_curve.png")
def roc_curve_image():
    return send_from_directory(BASE_DIR, "roc_curve.png")

# =========================================================
# MODULE 1: INDIVIDUAL & BEHAVIOUR-BASED FRAUD DETECTION
# =========================================================
@app.route("/predict", methods=["POST"])
def predict():
    try:
        data = request.json
        if not data:
            return jsonify({"error": "No transaction data received."}), 400

        user_id = str(data.get("user_id", "UNKNOWN")).strip() or "UNKNOWN"
        amount = float(data.get("amount", 0))
        transaction_type = normalize_transaction_type(data.get("transaction_type", "UPI"))
        transaction_hour = int(data.get("transaction_hour", 12))
        recent_transactions = int(data.get("recent_transactions", 1))
        location_changed = int(data.get("location_changed", 0))
        device_changed = int(data.get("device_changed", 0))
        account_age_days = int(data.get("account_age_days", 365))
        failed_attempts = int(data.get("failed_attempts", 0))
        is_international = int(data.get("is_international", 0))
        merchant_risk = int(data.get("merchant_risk", 1))

        # Format input dataframe for Random Forest model pipeline
        transaction_df = pd.DataFrame([{
            "amount": amount,
            "transaction_type": transaction_type,
            "transaction_hour": transaction_hour,
            "recent_transactions": recent_transactions,
            "location_changed": location_changed,
            "device_changed": device_changed,
            "account_age_days": account_age_days,
            "failed_attempts": failed_attempts,
            "is_international": is_international,
            "merchant_risk": merchant_risk
        }])

        # Random Forest ML prediction & probability
        prediction = int(model.predict(transaction_df)[0])
        probability = round(float(model.predict_proba(transaction_df)[0][1]) * 100, 2)

        # ML Risk Level
        if probability < 30:
            ml_risk_level = "LOW"
        elif probability < 70:
            ml_risk_level = "MEDIUM"
        else:
            ml_risk_level = "HIGH"

        # Behaviour analysis using historical profiles
        behavior_result = analyze_user_behavior(
            user_id=user_id,
            amount=amount,
            transaction_type=transaction_type,
            transaction_hour=transaction_hour,
            recent_transactions=recent_transactions,
            failed_attempts=failed_attempts
        )

        behavior_score = float(behavior_result.get("behavior_score", 0))
        behavior_risk = behavior_result.get("risk_level", "UNKNOWN")
        behavior_factors = behavior_result.get("risk_factors", [])

        # Overall Risk Score combining ML Fraud Probability (60%) and Behaviour Score (40%)
        overall_risk_score = round((probability * 0.6) + (behavior_score * 0.4), 2)

        if overall_risk_score < 30:
            overall_risk_level = "LOW"
        elif overall_risk_score < 70:
            overall_risk_level = "MEDIUM"
        else:
            overall_risk_level = "HIGH"

        # Save record to transactions table in transactions.db
        connection = sqlite3.connect(DATABASE, timeout=10)
        cursor = connection.cursor()
        cursor.execute("""
            INSERT INTO transactions (
                user_id, amount, transaction_type, transaction_hour,
                recent_transactions, location_changed, device_changed,
                account_age_days, failed_attempts, is_international,
                merchant_risk, prediction, fraud_probability,
                behavior_score, behavior_risk, behavior_factors,
                overall_risk_score, overall_risk_level
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            user_id, amount, transaction_type, transaction_hour,
            recent_transactions, location_changed, device_changed,
            account_age_days, failed_attempts, is_international,
            merchant_risk, prediction, probability,
            behavior_score, behavior_risk, " | ".join(behavior_factors),
            overall_risk_score, overall_risk_level
        ))
        connection.commit()
        tx_id = cursor.lastrowid
        connection.close()

        return jsonify({
            "success": True,
            "transaction_id": tx_id,
            "user_id": user_id,
            "prediction": prediction,
            "fraud_probability": probability,
            "ml_risk_level": ml_risk_level,
            "risk_level": ml_risk_level,
            "behavior_score": behavior_score,
            "behavior_risk": behavior_risk,
            "behavior_factors": behavior_factors,
            "overall_risk_score": overall_risk_score,
            "overall_risk_level": overall_risk_level
        })

    except Exception as error:
        print("Prediction error:", error)
        return jsonify({"success": False, "error": str(error)}), 400


# =========================================================
# MODULE 2: BULK TRANSACTION ANALYSIS FOR ORGANISATIONS
# =========================================================
@app.route("/bulk-predict", methods=["POST"])
def bulk_predict():
    global latest_bulk_cache
    try:
        if "file" not in request.files:
            return jsonify({"error": "No file uploaded."}), 400

        file = request.files["file"]
        if file.filename == "":
            return jsonify({"error": "Please select a file."}), 400

        filename = file.filename.lower()
        df = None

        # 1. Parse CSV
        if filename.endswith(".csv"):
            df = pd.read_csv(file)

        # 2. Parse Excel (.xlsx, .xls)
        elif filename.endswith(".xlsx") or filename.endswith(".xls"):
            try:
                df = pd.read_excel(file, engine="openpyxl")
            except Exception:
                df = pd.read_excel(file)

        # 3. Parse PDF
        elif filename.endswith(".pdf"):
            all_rows = []
            headers = None

            with pdfplumber.open(file) as pdf:
                for page in pdf.pages:
                    # Attempt table extraction first
                    tables = page.extract_tables()
                    if tables:
                        for tbl in tables:
                            for row_idx, row in enumerate(tbl):
                                if not row or all(cell is None or str(cell).strip() == "" for cell in row):
                                    continue
                                clean_row = [str(c).strip() if c is not None else "" for c in row]
                                if headers is None:
                                    # Detect header row
                                    if any("amount" in c.lower() for c in clean_row):
                                        headers = [c.lower() for c in clean_row]
                                        continue
                                all_rows.append(clean_row)
                    else:
                        # Fallback to line extraction
                        text = page.extract_text()
                        if text:
                            lines = [l.strip() for l in text.split("\n") if l.strip()]
                            for line in lines:
                                parts = line.split()
                                if any("amount" in p.lower() for p in parts):
                                    headers = [p.lower() for p in parts]
                                    continue
                                if len(parts) >= 10:
                                    all_rows.append(parts[:10])

            if not all_rows:
                return jsonify({"error": "No transaction rows could be read from the PDF."}), 400

            required_cols = [
                "amount", "transaction_type", "transaction_hour", "recent_transactions",
                "location_changed", "device_changed", "account_age_days",
                "failed_attempts", "is_international", "merchant_risk"
            ]
            if headers and len(headers) >= 10 and all(c in [h.lower() for h in headers] for c in required_cols):
                df = pd.DataFrame(all_rows, columns=headers[:len(all_rows[0])])
            else:
                df = pd.DataFrame(all_rows)
                if df.shape[1] >= 10:
                    df = df.iloc[:, :10]
                    df.columns = required_cols
                else:
                    return jsonify({"error": "PDF transaction table does not contain enough feature columns."}), 400

        else:
            return jsonify({"error": "Only CSV, Excel (.xlsx/.xls), and PDF files are supported."}), 400

        if df is None or df.empty:
            return jsonify({"error": "The uploaded dataset is empty."}), 400

        # Clean column names
        df.columns = df.columns.astype(str).str.strip().str.lower()

        # Handle user_id column if present
        has_user_id = "user_id" in df.columns
        user_ids = df["user_id"].astype(str).values if has_user_id else [f"TXN-{i+1:04d}" for i in range(len(df))]

        required_features = [
            "amount", "transaction_type", "transaction_hour", "recent_transactions",
            "location_changed", "device_changed", "account_age_days",
            "failed_attempts", "is_international", "merchant_risk"
        ]

        # Check missing columns
        missing = [col for col in required_features if col not in df.columns]
        if missing:
            return jsonify({"error": f"Missing required columns in dataset: {', '.join(missing)}"}), 400

        # Extract features copy
        data_to_predict = df[required_features].copy()

        # Normalize transaction types
        data_to_predict["transaction_type"] = data_to_predict["transaction_type"].apply(normalize_transaction_type)

        # Convert numeric features
        numeric_features = [
            "amount", "transaction_hour", "recent_transactions", "location_changed",
            "device_changed", "account_age_days", "failed_attempts",
            "is_international", "merchant_risk"
        ]
        for col in numeric_features:
            data_to_predict[col] = pd.to_numeric(data_to_predict[col], errors="coerce").fillna(0)

        # Execute ML Model Predictions
        predictions = model.predict(data_to_predict)
        probabilities = model.predict_proba(data_to_predict)[:, 1]

        # Compile rich transaction-level results
        processed_transactions = []
        low_count = 0
        med_count = 0
        high_count = 0
        total_volume = 0.0
        high_risk_volume = 0.0

        method_stats = {"UPI": 0, "Card": 0, "NetBanking": 0, "Wallet": 0}

        for idx in range(len(data_to_predict)):
            row = data_to_predict.iloc[idx]
            amt = float(row["amount"])
            ch = str(row["transaction_type"])
            hour = int(row["transaction_hour"])
            rec_tx = int(row["recent_transactions"])
            loc_ch = int(row["location_changed"])
            dev_ch = int(row["device_changed"])
            acc_age = int(row["account_age_days"])
            fail_att = int(row["failed_attempts"])
            is_intl = int(row["is_international"])
            m_risk = int(row["merchant_risk"])

            prob = round(float(probabilities[idx]) * 100, 2)
            u_id = user_ids[idx]

            # Behavior analysis if user_id is provided or baseline check
            beh = analyze_user_behavior(
                user_id=u_id,
                amount=amt,
                transaction_type=ch,
                transaction_hour=hour,
                recent_transactions=rec_tx,
                failed_attempts=fail_att
            )
            beh_score = float(beh.get("behavior_score", 0))

            # Combined overall score: 60% ML + 40% Behavior
            overall_score = round((prob * 0.6) + (beh_score * 0.4), 2)

            if overall_score < 30:
                risk_lvl = "LOW"
                low_count += 1
            elif overall_score < 70:
                risk_lvl = "MEDIUM"
                med_count += 1
            else:
                risk_lvl = "HIGH"
                high_count += 1
                high_risk_volume += amt

            total_volume += amt
            method_stats[ch] = method_stats.get(ch, 0) + 1

            # Compile risk signals
            signals = []
            if amt > 50000: signals.append("High Amount")
            if hour < 5: signals.append("Night Hour")
            if rec_tx >= 7: signals.append("Burst Frequency")
            if loc_ch == 1: signals.append("Location Shift")
            if dev_ch == 1: signals.append("Device Shift")
            if acc_age < 30: signals.append("New Account")
            if fail_att >= 3: signals.append("Auth Failures")
            if is_intl == 1: signals.append("International")
            if m_risk >= 4: signals.append("High Merchant Risk")

            processed_transactions.append({
                "id": idx + 1,
                "user_id": u_id,
                "amount": amt,
                "transaction_type": ch,
                "transaction_hour": hour,
                "recent_transactions": rec_tx,
                "failed_attempts": fail_att,
                "is_international": is_intl,
                "merchant_risk": m_risk,
                "fraud_probability": prob,
                "behavior_score": beh_score,
                "overall_risk_score": overall_score,
                "risk_level": risk_lvl,
                "prediction": int(predictions[idx]),
                "signals": ", ".join(signals) if signals else "Normal Pattern"
            })

        total = len(processed_transactions)
        avg_prob = round(float(probabilities.mean()) * 100, 2) if total > 0 else 0
        suspicious_rate = round(((med_count + high_count) / total) * 100, 2) if total > 0 else 0

        summary = {
            "total": total,
            "low": low_count,
            "medium": med_count,
            "high": high_count,
            "suspicious_rate": suspicious_rate,
            "average_probability": avg_prob,
            "total_volume": round(total_volume, 2),
            "high_risk_volume": round(high_risk_volume, 2),
            "method_breakdown": method_stats
        }

        # Cache latest bulk analysis results for downloading PDF / CSV reports
        latest_bulk_cache = {
            "summary": summary,
            "results": processed_transactions
        }

        return jsonify({
            "success": True,
            "summary": summary,
            "total": total,
            "low": low_count,
            "medium": med_count,
            "high": high_count,
            "results": processed_transactions
        })

    except Exception as error:
        print("Bulk prediction error:", error)
        return jsonify({"error": str(error)}), 400


# =========================================================
# DOWNLOAD PDF FRAUD REPORT (MODULE 2)
# =========================================================
@app.route("/bulk-download-pdf", methods=["GET", "POST"])
def bulk_download_pdf():
    global latest_bulk_cache
    try:
        # Check if client sent specific subset or using cached
        req_data = request.get_json(silent=True)
        if req_data and "results" in req_data:
            summary = req_data.get("summary", latest_bulk_cache.get("summary", {}))
            transactions = req_data.get("results", [])
        else:
            summary = latest_bulk_cache.get("summary", {})
            transactions = latest_bulk_cache.get("results", [])

        if not transactions:
            return jsonify({"error": "No bulk transactions available to generate report. Please analyze a file first."}), 400

        pdf_buffer = generate_fraud_pdf_report(summary, transactions)
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"Fraud_Analysis_Audit_Report_{timestamp}.pdf"

        return send_file(
            pdf_buffer,
            mimetype="application/pdf",
            as_attachment=True,
            download_name=filename
        )

    except Exception as error:
        print("PDF report generation error:", error)
        return jsonify({"error": f"Failed to generate PDF: {str(error)}"}), 500


# =========================================================
# MODULE 3: REAL-TIME PAYMENT PROTECTION SIMULATOR
# =========================================================
@app.route("/api/simulator/analyze", methods=["POST"])
def simulator_analyze():
    """
    Simulates real-time payment initiation.
    Evaluates payment through the common Random Forest ML backend & behavior detector.
    Logs transaction attempt in simulated_payments table.
    Determines intervention:
      - LOW risk -> direct simulated completion allowed
      - MEDIUM risk -> caution warning with Cancel / Continue
      - HIGH risk -> strong fraud warning requiring mandatory risk acknowledgement
    """
    try:
        data = request.json
        if not data:
            return jsonify({"error": "No payment data provided."}), 400

        recipient_name = str(data.get("recipient_name", "")).strip() or "Anonymous Recipient"
        recipient_ref = str(data.get("recipient_reference", "")).strip() or "payment@upi"
        user_id = str(data.get("user_id", "U0001")).strip() or "U0001"
        amount = float(data.get("amount", 0))
        payment_method = normalize_transaction_type(data.get("payment_method", "UPI"))

        transaction_hour = int(data.get("transaction_hour", datetime.now().hour))
        recent_transactions = int(data.get("recent_transactions", 1))
        location_changed = int(data.get("location_changed", 0))
        device_changed = int(data.get("device_changed", 0))
        account_age_days = int(data.get("account_age_days", 365))
        failed_attempts = int(data.get("failed_attempts", 0))
        is_international = int(data.get("is_international", 0))
        merchant_risk = int(data.get("merchant_risk", 1))

        if amount <= 0:
            return jsonify({"error": "Payment amount must be greater than zero."}), 400

        # Construct dataframe matching exact model input
        tx_df = pd.DataFrame([{
            "amount": amount,
            "transaction_type": payment_method,
            "transaction_hour": transaction_hour,
            "recent_transactions": recent_transactions,
            "location_changed": location_changed,
            "device_changed": device_changed,
            "account_age_days": account_age_days,
            "failed_attempts": failed_attempts,
            "is_international": is_international,
            "merchant_risk": merchant_risk
        }])

        # Run Random Forest ML model
        prediction = int(model.predict(tx_df)[0])
        probability = round(float(model.predict_proba(tx_df)[0][1]) * 100, 2)

        # Run user behavior analysis using historical profile & transactions.db
        beh = analyze_user_behavior(
            user_id=user_id,
            amount=amount,
            transaction_type=payment_method,
            transaction_hour=transaction_hour,
            recent_transactions=recent_transactions,
            failed_attempts=failed_attempts
        )
        behavior_score = float(beh.get("behavior_score", 0))
        behavior_risk = beh.get("risk_level", "UNKNOWN")
        behavior_factors = beh.get("risk_factors", [])

        # Combined overall risk: 60% ML + 40% Behavior
        overall_risk_score = round((probability * 0.6) + (behavior_score * 0.4), 2)

        # Risk Classification & Intervention
        if overall_risk_score < 30:
            overall_risk_level = "LOW"
            intervention_type = "DIRECT_ALLOW"
            action_guidance = "Transaction cleared with low fraud risk. Proceeding with simulated completion."
        elif overall_risk_score < 70:
            overall_risk_level = "MEDIUM"
            intervention_type = "CAUTION_PROMPT"
            action_guidance = "Caution: Elevated risk factors detected. User confirmation recommended before completion."
        else:
            overall_risk_level = "HIGH"
            intervention_type = "MANDATORY_OVERRIDE"
            action_guidance = "Critical Fraud Alert: Strong fraud markers detected. Mandatory risk acknowledgement required to override."

        # Insert record into simulated_payments table with PENDING_REVIEW status
        connection = sqlite3.connect(DATABASE, timeout=10)
        cursor = connection.cursor()
        cursor.execute("""
            INSERT INTO simulated_payments (
                recipient_name, recipient_reference, user_id, amount,
                transaction_type, transaction_hour, recent_transactions,
                location_changed, device_changed, account_age_days,
                failed_attempts, is_international, merchant_risk,
                prediction, fraud_probability, behavior_score,
                behavior_risk, behavior_factors, overall_risk_score,
                overall_risk_level, payment_status, risk_acknowledged
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'PENDING_REVIEW', 0)
        """, (
            recipient_name, recipient_ref, user_id, amount,
            payment_method, transaction_hour, recent_transactions,
            location_changed, device_changed, account_age_days,
            failed_attempts, is_international, merchant_risk,
            prediction, probability, behavior_score,
            behavior_risk, " | ".join(behavior_factors),
            overall_risk_score, overall_risk_level
        ))
        connection.commit()
        simulation_id = cursor.lastrowid
        connection.close()

        return jsonify({
            "success": True,
            "simulation_id": simulation_id,
            "recipient_name": recipient_name,
            "recipient_reference": recipient_ref,
            "user_id": user_id,
            "amount": amount,
            "payment_method": payment_method,
            "fraud_probability": probability,
            "behavior_score": behavior_score,
            "behavior_risk": behavior_risk,
            "behavior_factors": behavior_factors,
            "overall_risk_score": overall_risk_score,
            "overall_risk_level": overall_risk_level,
            "intervention_type": intervention_type,
            "action_guidance": action_guidance
        })

    except Exception as error:
        print("Simulator analysis error:", error)
        return jsonify({"success": False, "error": str(error)}), 400


@app.route("/api/simulator/confirm", methods=["POST"])
def simulator_confirm():
    """
    Confirms simulated payment completion.
    Enforces risk rules:
      - LOW risk -> marks COMPLETED
      - MEDIUM risk -> marks COMPLETED_AFTER_WARNING
      - HIGH risk -> requires risk_acknowledged=1, marks OVERRIDDEN_HIGH_RISK
    """
    try:
        data = request.json or {}
        simulation_id = data.get("simulation_id")
        risk_acknowledged = int(data.get("risk_acknowledged", 0))
        override_reason = str(data.get("override_reason", "")).strip()

        if not simulation_id:
            return jsonify({"error": "Simulation ID is required."}), 400

        connection = sqlite3.connect(DATABASE, timeout=10)
        connection.row_factory = sqlite3.Row
        cursor = connection.cursor()

        cursor.execute("SELECT * FROM simulated_payments WHERE payment_id = ?", (simulation_id,))
        record = cursor.fetchone()

        if not record:
            connection.close()
            return jsonify({"error": "Simulation session not found."}), 404

        risk_level = record["overall_risk_level"]

        # Validate High-Risk mandatory acknowledgement
        if risk_level == "HIGH" and risk_acknowledged != 1:
            connection.close()
            return jsonify({
                "error": "Mandatory risk acknowledgement is strictly required before completing high-risk transactions."
            }), 403

        # Determine final status
        if risk_level == "HIGH":
            final_status = "OVERRIDDEN_HIGH_RISK"
        elif risk_level == "MEDIUM":
            final_status = "COMPLETED_AFTER_WARNING"
        else:
            final_status = "COMPLETED"

        reference_code = f"SIM-TXN-{datetime.now().strftime('%Y%m%d')}-{simulation_id:04d}"

        cursor.execute("""
            UPDATE simulated_payments
            SET payment_status = ?,
                risk_acknowledged = ?,
                override_reason = ?,
                reference_code = ?,
                decided_at = CURRENT_TIMESTAMP
            WHERE payment_id = ?
        """, (final_status, risk_acknowledged, override_reason, reference_code, simulation_id))

        # Also store into main transactions table so backend database remains interconnected
        cursor.execute("""
            INSERT INTO transactions (
                user_id, amount, transaction_type, transaction_hour,
                recent_transactions, location_changed, device_changed,
                account_age_days, failed_attempts, is_international,
                merchant_risk, prediction, fraud_probability,
                behavior_score, behavior_risk, behavior_factors,
                overall_risk_score, overall_risk_level
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            record["user_id"], record["amount"], record["transaction_type"], record["transaction_hour"],
            record["recent_transactions"], record["location_changed"], record["device_changed"],
            record["account_age_days"], record["failed_attempts"], record["is_international"],
            record["merchant_risk"], record["prediction"], record["fraud_probability"],
            record["behavior_score"], record["behavior_risk"], record["behavior_factors"],
            record["overall_risk_score"], record["overall_risk_level"]
        ))

        connection.commit()
        connection.close()

        return jsonify({
            "success": True,
            "simulation_id": simulation_id,
            "status": final_status,
            "reference_code": reference_code,
            "recipient_name": record["recipient_name"],
            "amount": record["amount"],
            "payment_method": record["transaction_type"],
            "risk_level": risk_level,
            "decided_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        })

    except Exception as error:
        print("Simulator confirm error:", error)
        return jsonify({"success": False, "error": str(error)}), 400


@app.route("/api/simulator/cancel", methods=["POST"])
def simulator_cancel():
    """
    Cancels a simulated payment.
    Records cancellation in simulated_payments table.
    """
    try:
        data = request.json or {}
        simulation_id = data.get("simulation_id")
        reason = str(data.get("reason", "Cancelled by user")).strip()

        if not simulation_id:
            return jsonify({"error": "Simulation ID is required."}), 400

        connection = sqlite3.connect(DATABASE, timeout=10)
        connection.row_factory = sqlite3.Row
        cursor = connection.cursor()

        cursor.execute("SELECT overall_risk_level FROM simulated_payments WHERE payment_id = ?", (simulation_id,))
        record = cursor.fetchone()

        if not record:
            connection.close()
            return jsonify({"error": "Simulation record not found."}), 404

        status = "CANCELLED_HIGH_RISK" if record["overall_risk_level"] == "HIGH" else "CANCELLED_BY_USER"

        cursor.execute("""
            UPDATE simulated_payments
            SET payment_status = ?,
                override_reason = ?,
                decided_at = CURRENT_TIMESTAMP
            WHERE payment_id = ?
        """, (status, reason, simulation_id))

        connection.commit()
        connection.close()

        return jsonify({
            "success": True,
            "simulation_id": simulation_id,
            "status": status,
            "message": "Simulated payment safely aborted."
        })

    except Exception as error:
        print("Simulator cancel error:", error)
        return jsonify({"success": False, "error": str(error)}), 400


@app.route("/api/simulator/history", methods=["GET"])
def simulator_history():
    """
    Retrieves full audit trail of simulated payments, attempts, cancellations,
    and completions.
    """
    try:
        connection = sqlite3.connect(DATABASE, timeout=10)
        connection.row_factory = sqlite3.Row
        cursor = connection.cursor()

        cursor.execute("""
            SELECT
                payment_id, recipient_name, recipient_reference, user_id,
                amount, transaction_type, fraud_probability,
                behavior_score, overall_risk_score, overall_risk_level,
                payment_status, risk_acknowledged, reference_code,
                created_at, decided_at
            FROM simulated_payments
            ORDER BY payment_id DESC
            LIMIT 50
        """)
        rows = cursor.fetchall()

        # Compute summary metrics for simulator
        cursor.execute("""
            SELECT
                COUNT(*),
                SUM(CASE WHEN payment_status LIKE 'COMPLETED%' THEN 1 ELSE 0 END),
                SUM(CASE WHEN payment_status LIKE 'CANCELLED%' THEN 1 ELSE 0 END),
                SUM(CASE WHEN payment_status = 'OVERRIDDEN_HIGH_RISK' THEN 1 ELSE 0 END)
            FROM simulated_payments
        """)
        stats_row = cursor.fetchone()
        connection.close()

        history_list = [dict(r) for r in rows]
        stats = {
            "total_attempts": stats_row[0] or 0,
            "total_completed": stats_row[1] or 0,
            "total_cancelled": stats_row[2] or 0,
            "total_overridden": stats_row[3] or 0
        }

        return jsonify({
            "success": True,
            "stats": stats,
            "history": history_list
        })

    except Exception as error:
        print("Simulator history error:", error)
        return jsonify({"error": str(error)}), 500


@app.route("/api/simulator/clear-history", methods=["POST"])
def simulator_clear_history():
    try:
        connection = sqlite3.connect(DATABASE, timeout=10)
        cursor = connection.cursor()
        cursor.execute("DELETE FROM simulated_payments")
        connection.commit()
        connection.close()
        return jsonify({"success": True, "message": "Simulation audit history cleared."})
    except Exception as error:
        return jsonify({"error": str(error)}), 500


# =========================================================
# DASHBOARD & OVERALL HISTORY
# =========================================================
@app.route("/history", methods=["GET"])
def history():
    try:
        connection = sqlite3.connect(DATABASE, timeout=10)
        connection.row_factory = sqlite3.Row
        cursor = connection.cursor()

        cursor.execute("""
            SELECT
                id, user_id, amount, transaction_type,
                prediction, fraud_probability, behavior_score,
                behavior_risk, behavior_factors, overall_risk_score,
                overall_risk_level, created_at
            FROM transactions
            ORDER BY id DESC
            LIMIT 50
        """)
        transactions = cursor.fetchall()
        connection.close()

        history_data = [dict(t) for t in transactions]
        return jsonify(history_data)

    except Exception as error:
        print("History error:", error)
        return jsonify({"error": str(error)}), 500


@app.route("/dashboard", methods=["GET"])
def dashboard():
    try:
        connection = sqlite3.connect(DATABASE, timeout=10)
        cursor = connection.cursor()

        cursor.execute("""
            SELECT
                COUNT(*),
                SUM(CASE WHEN prediction = 1 THEN 1 ELSE 0 END),
                SUM(CASE WHEN prediction = 0 THEN 1 ELSE 0 END),
                AVG(fraud_probability),
                SUM(amount),
                SUM(CASE WHEN overall_risk_level = 'HIGH' THEN amount ELSE 0 END)
            FROM transactions
        """)
        result = cursor.fetchone()
        connection.close()

        total = result[0] or 0
        suspicious = result[1] or 0
        normal = result[2] or 0
        avg_prob = result[3] or 0.0
        total_vol = result[4] or 0.0
        high_vol = result[5] or 0.0

        detection_rate = round((suspicious / total) * 100, 2) if total > 0 else 0

        return jsonify({
            "total": total,
            "suspicious": suspicious,
            "normal": normal,
            "average_probability": round(avg_prob, 2),
            "fraud_detection_rate": detection_rate,
            "total_volume": round(total_vol, 2),
            "high_risk_volume": round(high_vol, 2)
        })

    except Exception as error:
        print("Dashboard error:", error)
        return jsonify({"error": str(error)}), 500


# =========================================================
# ENTRY POINT
# =========================================================
if __name__ == "__main__":
    print("Database path:", DATABASE)
    print("Model path:", MODEL_PATH)
    app.run(debug=True, port=5000)
