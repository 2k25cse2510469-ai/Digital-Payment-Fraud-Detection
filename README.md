# Digital Payment Fraud Detection and Anomaly Analysis System

A multi-tiered, enterprise-grade digital payment fraud detection prototype combining **Random Forest Machine Learning (60%)** and **Behavioral Anomaly Analysis (40%)** with active real-time transaction protection.

---

## Architecture Overview

The system features three interconnected modules powered by a **common machine learning backend** and a **unified SQLite database** (`transactions.db`):

```
                        ┌──────────────────────────────────────────────────────────┐
                        │              Common Machine Learning Backend              │
                        │    • Random Forest Classifier Pipeline (OneHotEncoder)   │
                        │    • User Behavioral Profile & Anomaly Engine            │
                        │    • 60% ML Probability + 40% Behavior Deviation Score   │
                        └──────────────────────────┬───────────────────────────────┘
                                                   │
         ┌─────────────────────────────────────────┼────────────────────────────────────────┐
         │                                         │                                        │
         ▼                                         ▼                                        ▼
┌──────────────────────────┐             ┌──────────────────────────┐            ┌──────────────────────────┐
│   Module 1: Individual   │             │      Module 2: Bulk      │            │  Module 3: Real-Time     │
│   & Behaviour Detection  │             │   Transaction Analysis   │            │   Payment Simulator      │
├──────────────────────────┤             ├──────────────────────────┤            ├──────────────────────────┤
│ • Interactive risk form  │             │ • Ingest CSV, Excel, PDF │            │ • UPI, Card, Net Banking │
│ • 10 feature inputs      │             │ • Batch ML prediction    │            │   and Wallet channels    │
│ • Behavioral baseline    │             │ • Risk distribution bar  │            │ • Live preview card      │
│   & anomaly diagnostics  │             │ • Transaction inspector  │            │ • LOW: Instant clearance │
│ • LOW / MEDIUM / HIGH    │             │ • Downloadable CSV &     │            │ • MEDIUM: Caution modal  │
│   classification         │             │   Executive PDF Reports  │            │ • HIGH: Mandatory Ack    │
└────────────┬─────────────┘             └────────────┬─────────────┘            └────────────┬─────────────┘
             │                                        │                                       │
             └────────────────────────────────────────┼───────────────────────────────────────┘
                                                      │
                                                      ▼
                                       ┌─────────────────────────────┐
                                       │   Common SQLite Database    │
                                       │     (transactions.db)       │
                                       │  • transactions table       │
                                       │  • simulated_payments table │
                                       └─────────────────────────────┘
```

---

## The Three Core Modules

### 1. Individual & Behaviour-Based Fraud Detection
- **Random Forest ML Engine**: Evaluates transaction amount, hour, frequency burst, geolocation shift, device shift, account age, authentication failures, cross-border status, and merchant risk.
- **Behavioral Anomaly Analysis**: Evaluates individual user behavior against historical profiles (`data/user_profiles.csv` and historical records in `transactions.db`).
  - Detects unusual amounts (e.g. 2x - 3x baseline spikes).
  - Detects off-hour transactions (e.g. overnight 02:00–04:00 deviations).
  - Detects burst velocities (rapid consecutive attempts).
  - Detects payment method deviation from preferred customary channel.
  - Detects repeated failed PIN/OTP authentication attempts.
- **Combined Risk Metric**: Overall Risk Score = `(ML Probability × 0.60) + (Behavior Score × 0.40)`.
  - **LOW Risk**: Score < 30
  - **MEDIUM Risk**: 30 ≤ Score < 70
  - **HIGH Risk**: Score ≥ 70
- **Central Storage**: Persisted immediately into the `transactions` table.

### 2. Bulk Transaction Analysis for Organisations
- **Multi-Format Ingestion**: Supports `.csv`, `.xlsx`, `.xls`, and `.pdf` batch transaction files.
  - Table extraction for PDFs via `pdfplumber.extract_tables()` with fallback text parsers.
  - Automatic normalization of channel types (e.g. `"Net Banking"` → `"NetBanking"`).
- **Institutional Analytics**:
  - Total transactions analyzed.
  - Low, Medium, and High risk breakdowns with percentages.
  - Total Financial Volume vs. Suspicious Exposure Volume (₹).
  - Interactive Stacked Risk Distribution Bar.
  - Payment Channel Distribution pills (UPI, Card, NetBanking, Wallet).
- **Transaction-Level Inspection**:
  - Live search by user, amount, or channel.
  - Filter by risk level and sort by probability or amount.
  - Interactive "Inspect" button to open detailed diagnostic modals.
- **Exportable Audit Reports**:
  - 📥 **Download Detailed CSV Report**: Full tabular data with risk flags.
  - 📄 **Download PDF Audit Report**: Server-generated executive PDF via `reportlab` featuring summary cards, methodology, and highlighted suspicious transactions.

### 3. Real-Time Payment Protection Simulator
- **Channels Supported**: **UPI**, **Card**, **Net Banking**, and **Wallet**.
- **User Interface**: Live payment preview card with dynamic amount formatting, recipient details, and security indicators.
- **Interconnected Evaluation**: Every simulated payment is routed through the **same backend Random Forest model and user behavioral baseline**.
- **Active Fraud Interventions**:
  - **LOW Risk (< 30%)**: Normal simulated completion allowed automatically. Displays a verified simulation receipt with reference code (`SIM-TXN-...`).
  - **MEDIUM Risk (30% – 69.9%)**: Displays a caution warning modal explaining detected anomalies with **Cancel Payment** and **Continue & Complete** options.
  - **HIGH Risk (≥ 70%)**: Displays a strong critical fraud alert modal detailing severe fraud markers. Requires **Mandatory Risk Acknowledgement** (`[ ] I acknowledge and accept the high risk...`) before the override button is unlocked. Also provides a prominent **Decline & Cancel Payment** button.
- **Audit Logging**: Maintains a separate dedicated audit log in the `simulated_payments` table tracking:
  - Total attempts, cancellations (`CANCELLED_BY_USER`, `CANCELLED_HIGH_RISK`), and completions (`COMPLETED`, `COMPLETED_AFTER_WARNING`, `OVERRIDDEN_HIGH_RISK`).

---

## Quick Start & Verification

### Running the Web Application
```bash
python digitalpaymentfraud/app.py
```
Open your browser at:
- Central Dashboard & Modules 1 & 2: `http://127.0.0.1:5000/`
- Real-Time Payment Simulator (Module 3): `http://127.0.0.1:5000/payment-simulator`

### Running Automated Verification Tests
```bash
python digitalpaymentfraud/test_system.py
```
Verifies static routes, individual prediction scoring (60/40), bulk processing of CSV, Excel, and PDF files, PDF report generation, simulator risk interventions, and audit logging.
