// =======================================
// GLOBAL API BASE & STATE
// =======================================
const API_BASE = (window.location.protocol === "file:" || (window.location.port !== "5000" && window.location.port !== ""))
    ? "http://127.0.0.1:5000"
    : "";

let bulkTransactions = [];
let bulkSummary = {};

// Check backend connectivity status
async function checkBackendStatus() {
    const banner = document.getElementById("backendStatusPill");
    if (!banner) return;
    try {
        const res = await fetch(`${API_BASE}/health`, { method: "GET" });
        if (res.ok) {
            banner.className = "backend-status online";
            banner.innerHTML = "● Backend Connected (http://127.0.0.1:5000)";
        } else {
            throw new Error();
        }
    } catch (e) {
        banner.className = "backend-status offline";
        banner.innerHTML = "⚠️ Backend Server Offline — Run: <code>python app.py</code> in terminal";
    }
}

// =======================================
// MODULE 1: PRESET SCENARIOS
// =======================================
function applyPreset(level) {
    if (level === "LOW") {
        document.getElementById("user_id").value = "U0001";
        document.getElementById("amount").value = "1200";
        document.getElementById("type").value = "UPI";
        document.getElementById("time").value = "14:30";
        document.getElementById("transactions").value = "1";
        document.getElementById("location").value = "0";
        document.getElementById("device").value = "0";
        document.getElementById("accountAge").value = "450";
        document.getElementById("failedAttempts").value = "0";
        document.getElementById("international").value = "0";
        document.getElementById("merchantRisk").value = "1";
    } else if (level === "MEDIUM") {
        document.getElementById("user_id").value = "U0001";
        document.getElementById("amount").value = "28500";
        document.getElementById("type").value = "NetBanking";
        document.getElementById("time").value = "02:30";
        document.getElementById("transactions").value = "6";
        document.getElementById("location").value = "1";
        document.getElementById("device").value = "0";
        document.getElementById("accountAge").value = "450";
        document.getElementById("failedAttempts").value = "2";
        document.getElementById("international").value = "0";
        document.getElementById("merchantRisk").value = "3";
    } else if (level === "HIGH") {
        document.getElementById("user_id").value = "U0001";
        document.getElementById("amount").value = "89000";
        document.getElementById("type").value = "Card";
        document.getElementById("time").value = "03:45";
        document.getElementById("transactions").value = "11";
        document.getElementById("location").value = "1";
        document.getElementById("device").value = "1";
        document.getElementById("accountAge").value = "15";
        document.getElementById("failedAttempts").value = "4";
        document.getElementById("international").value = "1";
        document.getElementById("merchantRisk").value = "5";
    }
}

// =======================================
// MODULE 1: CHECK INDIVIDUAL TRANSACTION
// =======================================
async function checkTransaction() {
    const userId = document.getElementById("user_id").value.trim() || "UNKNOWN";
    const amount = Number(document.getElementById("amount").value);
    const transactions = Number(document.getElementById("transactions").value);
    const type = document.getElementById("type").value;
    const time = document.getElementById("time").value;
    const location = Number(document.getElementById("location").value);
    const device = Number(document.getElementById("device").value);
    const accountAge = Number(document.getElementById("accountAge").value);
    const failedAttempts = Number(document.getElementById("failedAttempts").value);
    const international = Number(document.getElementById("international").value);
    const merchantRisk = Number(document.getElementById("merchantRisk").value);

    if (!amount || amount <= 0 || !time || isNaN(accountAge)) {
        alert("Please enter a valid transaction amount, time, and account age.");
        return;
    }

    const transactionData = {
        user_id: userId,
        amount: amount,
        transaction_type: type,
        transaction_hour: Number(time.split(":")[0]),
        recent_transactions: transactions,
        location_changed: location,
        device_changed: device,
        account_age_days: accountAge,
        failed_attempts: failedAttempts,
        is_international: international,
        merchant_risk: merchantRisk
    };

    const resultBox = document.getElementById("result");
    resultBox.innerHTML = `
        <div style="text-align: center; padding: 25px; background: white; border-radius: 12px; margin-top: 20px;">
            ⏳ Analyzing transaction through Random Forest ML pipeline and behavioral anomaly detector...
        </div>
    `;

    try {
        const response = await fetch(`${API_BASE}/predict`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify(transactionData)
        });

        const result = await response.json();
        if (!response.ok) {
            throw new Error(result.error || "Prediction analysis failed.");
        }

        displayResult(result, transactionData);
        await updateDashboard();
        await loadHistory();

    } catch (error) {
        console.error("Prediction error:", error);
        resultBox.innerHTML = `
            <div style="padding: 20px; background: #fee2e2; color: #991b1b; border-radius: 12px; margin-top: 20px;">
                ❌ <b>Backend Connection Error:</b> ${error.message}<br/>
                <small>Please ensure the Flask backend server is running: <code>python app.py</code></small>
            </div>
        `;
    }
}

// =======================================
// MODULE 1: RENDER RESULT CARD
// =======================================
function displayResult(result, transaction) {
    const resultBox = document.getElementById("result");

    const probability = Number(result.fraud_probability) || 0;
    const prediction = Number(result.prediction);
    const behaviorScore = Number(result.behavior_score) || 0;
    const behaviorRisk = result.behavior_risk || "UNKNOWN";
    const behaviorFactors = Array.isArray(result.behavior_factors) ? result.behavior_factors : [];
    const overallRiskScore = Number(result.overall_risk_score) || 0;
    const overallRiskLevel = result.overall_risk_level || "UNKNOWN";

    let riskIcon, badgeBg, badgeColor;
    if (overallRiskLevel === "LOW") {
        riskIcon = "🟢";
        badgeBg = "#dcfce7";
        badgeColor = "#166534";
    } else if (overallRiskLevel === "MEDIUM") {
        riskIcon = "🟡";
        badgeBg = "#fef3c7";
        badgeColor = "#854d0e";
    } else {
        riskIcon = "🔴";
        badgeBg = "#fee2e2";
        badgeColor = "#991b1b";
    }

    const behaviorFactorsHTML = behaviorFactors.length > 0
        ? behaviorFactors.map(f => `<li>${f}</li>`).join("")
        : "<li>Behavior patterns are fully consistent with historical user profile</li>";

    resultBox.innerHTML = `
        <div class="result-card" style="margin-top: 25px; border-left: 6px solid ${badgeColor};">
            <div style="display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 10px;">
                <h2 style="margin: 0; color: #123b59;">${riskIcon} ${overallRiskLevel} RISK ASSESSMENT</h2>
                <span style="background: ${badgeBg}; color: ${badgeColor}; padding: 6px 14px; border-radius: 20px; font-weight: 700; font-size: 14px;">
                    Risk Level: ${overallRiskLevel}
                </span>
            </div>

            <p class="prediction-status" style="margin-top: 15px;">
                ${
                    prediction === 1
                        ? "🚨 <b>ML Flag:</b> Model identified suspicious behavioral markers matching known fraud trajectories."
                        : "✅ <b>ML Clearance:</b> Model determined transaction features align with legitimate baseline patterns."
                }
            </p>

            <!-- Combined 60% / 40% Score Grid -->
            <div style="display: grid; grid-template-columns: repeat(3, 1fr); gap: 14px; margin: 20px 0; background: #f8fafc; padding: 16px; border-radius: 12px; border: 1px solid #e2e8f0; text-align: center;">
                <div>
                    <span style="font-size: 11px; color: #64748b; font-weight: 600; text-transform: uppercase;">1. ML Fraud Probability (60%)</span>
                    <strong style="display: block; font-size: 24px; color: #1e293b; margin-top: 4px;">${probability.toFixed(1)}%</strong>
                    <small style="color: #64748b;">Random Forest Model</small>
                </div>
                <div>
                    <span style="font-size: 11px; color: #64748b; font-weight: 600; text-transform: uppercase;">2. Behavior Anomaly (40%)</span>
                    <strong style="display: block; font-size: 24px; color: #1e293b; margin-top: 4px;">${behaviorScore.toFixed(0)}/100</strong>
                    <small style="color: #64748b;">${behaviorRisk} Deviation</small>
                </div>
                <div>
                    <span style="font-size: 11px; color: #64748b; font-weight: 600; text-transform: uppercase;">Combined Overall Risk</span>
                    <strong style="display: block; font-size: 24px; color: ${badgeColor}; margin-top: 4px;">${overallRiskScore.toFixed(1)}/100</strong>
                    <small style="color: ${badgeColor}; font-weight: 600;">(ML × 0.6) + (Beh × 0.4)</small>
                </div>
            </div>

            <!-- Risk Progress Bar -->
            <div class="risk-bar" style="margin-bottom: 20px;">
                <div class="risk-progress" style="width: ${Math.min(100, overallRiskScore)}%; background: ${badgeColor};"></div>
            </div>

            <!-- Behavioral Anomaly Factors -->
            <div class="behavior-analysis" style="background: #ffffff; border: 1px solid #e2e8f0; border-radius: 10px; padding: 18px; margin-top: 15px;">
                <h3 style="color: #123b59; margin-top: 0; font-size: 16px;">
                    🧠 Behavioral Pattern & Anomaly Diagnostics
                </h3>
                <p style="font-size: 13px; color: #64748b; margin-bottom: 10px;">
                    Evaluated against historical transaction volume, typical time-of-day, transaction frequencies, channel preferences, and security authentication limits.
                </p>
                <ul style="padding-left: 20px; font-size: 14px; line-height: 1.8; color: #334155;">
                    ${behaviorFactorsHTML}
                </ul>
            </div>
        </div>
    `;

    resultBox.scrollIntoView({ behavior: "smooth", block: "nearest" });
}

// =======================================
// DASHBOARD METRICS LOADER
// =======================================
async function updateDashboard() {
    try {
        const response = await fetch(`${API_BASE}/dashboard`);
        if (!response.ok) return;

        const data = await response.json();
        document.getElementById("totalTransactions").innerText = data.total ?? 0;
        document.getElementById("suspiciousTransactions").innerText = data.suspicious ?? 0;
        document.getElementById("normalTransactions").innerText = data.normal ?? 0;
        document.getElementById("averageProbability").innerText = `${data.average_probability ?? 0}%`;
        document.getElementById("fraudDetectionRate").innerText = `${data.fraud_detection_rate ?? 0}%`;

        const totalVolElem = document.getElementById("totalVolume");
        if (totalVolElem) {
            const vol = Number(data.total_volume || 0);
            totalVolElem.innerText = "₹" + vol.toLocaleString("en-IN", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
        }
    } catch (error) {
        console.error("Dashboard update error:", error);
    }
}

async function loadDashboard() {
    await checkBackendStatus();
    await updateDashboard();
}

// =======================================
// TRANSACTION HISTORY LOADER
// =======================================
async function loadHistory() {
    try {
        const response = await fetch(`${API_BASE}/history`);
        if (!response.ok) return;

        const transactions = await response.json();
        const table = document.getElementById("historyTable");
        if (!table) return;

        if (!Array.isArray(transactions) || transactions.length === 0) {
            table.innerHTML = `<tr><td colspan="8" style="text-align: center;">No transactions found in database.</td></tr>`;
            return;
        }

        let rowsHtml = "";
        transactions.forEach(t => {
            const isSuspicious = Number(t.prediction) === 1;
            const resBadge = isSuspicious
                ? `<span class="fraud-result">🚨 Flagged</span>`
                : `<span class="normal-result">✅ Cleared</span>`;

            const riskLvl = t.overall_risk_level || "UNKNOWN";
            let riskBadge = `<span class="bulk-risk bulk-low">🟢 LOW</span>`;
            if (riskLvl === "MEDIUM") {
                riskBadge = `<span class="bulk-risk bulk-medium">🟡 MEDIUM</span>`;
            } else if (riskLvl === "HIGH") {
                riskBadge = `<span class="bulk-risk bulk-high">🔴 HIGH</span>`;
            }

            rowsHtml += `
                <tr>
                    <td><b>${t.user_id || "Unknown"}</b></td>
                    <td>₹${Number(t.amount || 0).toLocaleString("en-IN", { minimumFractionDigits: 2 })}</td>
                    <td>${t.transaction_type || "—"}</td>
                    <td>${resBadge}</td>
                    <td><b>${Number(t.fraud_probability || 0).toFixed(1)}%</b></td>
                    <td>${t.behavior_score !== null ? Number(t.behavior_score).toFixed(0) + "/100" : "—"}</td>
                    <td>${riskBadge}</td>
                    <td style="font-size: 12px; color: #64748b;">${t.created_at || "—"}</td>
                </tr>
            `;
        });
        table.innerHTML = rowsHtml;

    } catch (error) {
        console.error("History load error:", error);
    }
}

// =======================================
// MODULE 2: BULK TRANSACTION ANALYSIS
// =======================================
async function analyzeBulkTransactions() {
    const fileInput = document.getElementById("csvFile");
    const file = fileInput.files[0];
    const resultBox = document.getElementById("bulkResult");

    if (!file) {
        alert("Please select a transaction file (.csv, .xlsx, or .pdf) first.");
        return;
    }

    const formData = new FormData();
    formData.append("file", file);

    resultBox.innerHTML = `
        <div class="bulk-loading">
            ⏳ Analyzing batch dataset through Random Forest model and calculating organizational risk distribution...
        </div>
    `;

    try {
        const response = await fetch(`${API_BASE}/bulk-predict`, {
            method: "POST",
            body: formData
        });

        const result = await response.json();
        if (!response.ok) {
            throw new Error(result.error || "Batch analysis failed.");
        }

        bulkTransactions = result.results || [];
        bulkSummary = result.summary || {};

        displayBulkResults(result.summary);

    } catch (error) {
        console.error("Bulk analysis error:", error);
        resultBox.innerHTML = `
            <div class="bulk-error">
                ❌ <b>Batch Analysis Error:</b> ${error.message}
            </div>
        `;
    }
}

// Quick Sample Load Helper
async function loadSampleFile(format) {
    const filename = format === "csv"
        ? "test_transactions.csv"
        : (format === "xlsx" ? "test_transactions.xlsx" : "test_transactions.pdf");

    const resultBox = document.getElementById("bulkResult");
    resultBox.innerHTML = `
        <div class="bulk-loading">
            ⏳ Loading sample <b>${filename}</b> for batch demonstration...
        </div>
    `;

    try {
        const fileRes = await fetch(`${API_BASE}/${filename}`);
        if (!fileRes.ok) throw new Error(`Could not locate ${filename} from backend server.`);

        const blob = await fileRes.blob();
        const testFile = new File([blob], filename);

        const formData = new FormData();
        formData.append("file", testFile);

        const res = await fetch(`${API_BASE}/bulk-predict`, {
            method: "POST",
            body: formData
        });

        const result = await res.json();
        if (!res.ok) throw new Error(result.error);

        bulkTransactions = result.results || [];
        bulkSummary = result.summary || {};

        displayBulkResults(result.summary);

    } catch (error) {
        resultBox.innerHTML = `<div class="bulk-error">❌ ${error.message}</div>`;
    }
}

// Display Bulk Summary, Distribution Bar, Controls, and Results Table
function displayBulkResults(summary) {
    const resultBox = document.getElementById("bulkResult");

    const total = summary.total || bulkTransactions.length;
    const low = summary.low || 0;
    const med = summary.medium || 0;
    const high = summary.high || 0;
    const totalVol = summary.total_volume || 0;
    const highVol = summary.high_risk_volume || 0;

    const lowPct = total > 0 ? ((low / total) * 100).toFixed(1) : 0;
    const medPct = total > 0 ? ((med / total) * 100).toFixed(1) : 0;
    const highPct = total > 0 ? ((high / total) * 100).toFixed(1) : 0;

    const methods = summary.method_breakdown || {};

    resultBox.innerHTML = `
        <div class="bulk-summary">
            <h3 style="color: #123b59;">✅ Batch Transaction Risk Assessment Complete</h3>

            <!-- 4 Statistical Summary Cards -->
            <div class="bulk-stats">
                <div>
                    <strong>${total}</strong>
                    <span>Total Transactions</span>
                </div>
                <div>
                    <strong style="color: #166534;">${low} <small style="font-size: 13px;">(${lowPct}%)</small></strong>
                    <span>🟢 Low Risk</span>
                </div>
                <div>
                    <strong style="color: #854d0e;">${med} <small style="font-size: 13px;">(${medPct}%)</small></strong>
                    <span>🟡 Medium Risk</span>
                </div>
                <div>
                    <strong style="color: #991b1b;">${high} <small style="font-size: 13px;">(${highPct}%)</small></strong>
                    <span>🔴 High Suspicion</span>
                </div>
            </div>

            <!-- Financial Volume Cards -->
            <div style="display: grid; grid-template-columns: repeat(2, 1fr); gap: 15px; margin-top: 15px;">
                <div style="background: #f8fafc; border: 1px solid #e2e8f0; padding: 16px; border-radius: 10px; text-align: center;">
                    <span style="font-size: 12px; color: #64748b; font-weight: 600; text-transform: uppercase;">Total Batch Financial Volume</span>
                    <strong style="display: block; font-size: 22px; color: #123b59; margin-top: 4px;">
                        ₹${totalVol.toLocaleString("en-IN", { minimumFractionDigits: 2 })}
                    </strong>
                </div>
                <div style="background: #fef2f2; border: 1px solid #fecaca; padding: 16px; border-radius: 10px; text-align: center;">
                    <span style="font-size: 12px; color: #991b1b; font-weight: 600; text-transform: uppercase;">Suspicious Exposure Volume (High Risk)</span>
                    <strong style="display: block; font-size: 22px; color: #b91c1c; margin-top: 4px;">
                        ₹${highVol.toLocaleString("en-IN", { minimumFractionDigits: 2 })}
                    </strong>
                </div>
            </div>

            <!-- Visual Risk Distribution Stacked Bar -->
            <div class="risk-dist-container">
                <div class="risk-dist-header">
                    <span>Organizational Risk Distribution</span>
                    <span>Safe: ${lowPct}% | Exposure: ${(parseFloat(medPct) + parseFloat(highPct)).toFixed(1)}%</span>
                </div>
                <div class="risk-dist-bar">
                    <div class="dist-segment dist-low" style="width: ${lowPct}%;" title="Low Risk: ${lowPct}%"></div>
                    <div class="dist-segment dist-med" style="width: ${medPct}%;" title="Medium Risk: ${medPct}%"></div>
                    <div class="dist-segment dist-high" style="width: ${highPct}%;" title="High Risk: ${highPct}%"></div>
                </div>
                <div class="dist-legend">
                    <div class="legend-item"><span class="legend-dot" style="background: #22c55e;"></span> Low Risk (${low})</div>
                    <div class="legend-item"><span class="legend-dot" style="background: #eab308;"></span> Medium Risk (${med})</div>
                    <div class="legend-item"><span class="legend-dot" style="background: #ef4444;"></span> High Risk (${high})</div>
                </div>

                <!-- Method Breakdown -->
                <div class="method-pills-row">
                    <span style="font-weight: 600; color: #64748b; display: flex; align-items: center;">Channel Distribution:</span>
                    <span class="method-pill">UPI: ${methods.UPI || 0}</span>
                    <span class="method-pill">Card: ${methods.Card || 0}</span>
                    <span class="method-pill">NetBanking: ${methods.NetBanking || 0}</span>
                    <span class="method-pill">Wallet: ${methods.Wallet || 0}</span>
                </div>
            </div>

            <!-- Download Buttons Row (CSV and PDF) -->
            <div class="bulk-download-group">
                <button type="button" class="download-button" onclick="downloadFraudReport()">
                    📥 Download Detailed CSV Report
                </button>
                <button type="button" class="download-button btn-pdf" onclick="downloadBulkPDF()">
                    📄 Download PDF Audit Report
                </button>
            </div>

            <!-- Filter, Sort and Search Controls -->
            <div class="bulk-controls">
                <label for="bulkSearch">🔍 Search:</label>
                <input type="text" id="bulkSearch" class="bulk-search-input" placeholder="Search user ID, amount, channel..." oninput="filterBulkResults()">

                <label for="riskFilter">Risk Filter:</label>
                <select id="riskFilter" onchange="filterBulkResults()">
                    <option value="ALL">All Risk Levels</option>
                    <option value="LOW">🟢 Low Risk</option>
                    <option value="MEDIUM">🟡 Medium Risk</option>
                    <option value="HIGH">🔴 High Risk</option>
                </select>

                <label for="sortOption">Sort By:</label>
                <select id="sortOption" onchange="filterBulkResults()">
                    <option value="default">Default Order</option>
                    <option value="highest">Highest Fraud Probability</option>
                    <option value="lowest">Lowest Fraud Probability</option>
                    <option value="amountHigh">Highest Amount (₹)</option>
                    <option value="amountLow">Lowest Amount (₹)</option>
                </select>
            </div>

            <!-- Transaction-level Results Table -->
            <div class="bulk-table-container">
                <h3>Transaction-Level Evaluation Records</h3>
                <table class="bulk-table">
                    <thead>
                        <tr>
                            <th>#</th>
                            <th>User / ID</th>
                            <th>Amount (₹)</th>
                            <th>Channel</th>
                            <th>ML Fraud Prob.</th>
                            <th>Overall Risk</th>
                            <th>Key Signals</th>
                            <th>Actions</th>
                        </tr>
                    </thead>
                    <tbody id="bulkTableBody"></tbody>
                </table>
            </div>
        </div>
    `;

    renderBulkTable(bulkTransactions);
}

// Filter, Sort, and Search
function filterBulkResults() {
    const filter = document.getElementById("riskFilter").value;
    const sort = document.getElementById("sortOption").value;
    const search = document.getElementById("bulkSearch").value.toLowerCase().trim();

    let filtered = [...bulkTransactions];

    if (filter !== "ALL") {
        filtered = filtered.filter(t => t.risk_level === filter);
    }

    if (search) {
        filtered = filtered.filter(t => {
            const userStr = String(t.user_id || "").toLowerCase();
            const amtStr = String(t.amount || "");
            const typeStr = String(t.transaction_type || "").toLowerCase();
            const sigStr = String(t.signals || "").toLowerCase();
            return userStr.includes(search) || amtStr.includes(search) || typeStr.includes(search) || sigStr.includes(search);
        });
    }

    if (sort === "highest") {
        filtered.sort((a, b) => Number(b.fraud_probability) - Number(a.fraud_probability));
    } else if (sort === "lowest") {
        filtered.sort((a, b) => Number(a.fraud_probability) - Number(b.fraud_probability));
    } else if (sort === "amountHigh") {
        filtered.sort((a, b) => Number(b.amount) - Number(a.amount));
    } else if (sort === "amountLow") {
        filtered.sort((a, b) => Number(a.amount) - Number(b.amount));
    }

    renderBulkTable(filtered);
}

// Render Results Table Rows with "Inspect" button
function renderBulkTable(transactions) {
    const tableBody = document.getElementById("bulkTableBody");
    if (!tableBody) return;

    if (transactions.length === 0) {
        tableBody.innerHTML = `
            <tr>
                <td colspan="8" style="text-align:center; padding: 20px; color: #64748b;">
                    No transactions match the selected filter criteria.
                </td>
            </tr>
        `;
        return;
    }

    let rowsHtml = "";
    transactions.forEach((t, index) => {
        let riskClass, riskIcon;
        if (t.risk_level === "LOW") {
            riskClass = "bulk-low"; riskIcon = "🟢";
        } else if (t.risk_level === "MEDIUM") {
            riskClass = "bulk-medium"; riskIcon = "🟡";
        } else {
            riskClass = "bulk-high"; riskIcon = "🔴";
        }

        rowsHtml += `
            <tr>
                <td>${index + 1}</td>
                <td><b>${t.user_id || "TXN-" + t.id}</b></td>
                <td>₹${Number(t.amount || 0).toLocaleString("en-IN", { minimumFractionDigits: 2 })}</td>
                <td>${t.transaction_type || "—"}</td>
                <td><b>${Number(t.fraud_probability || 0).toFixed(1)}%</b></td>
                <td>
                    <span class="bulk-risk ${riskClass}">
                        ${riskIcon} ${t.risk_level}
                    </span>
                </td>
                <td style="font-size: 12px; color: #475569;">${t.signals || "Normal Pattern"}</td>
                <td>
                    <button type="button" class="btn-inspect" onclick="inspectTransaction(${t.id - 1})">
                        🔍 Inspect
                    </button>
                </td>
            </tr>
        `;
    });

    tableBody.innerHTML = rowsHtml;
}

// Inspect Modal
function inspectTransaction(idx) {
    const t = bulkTransactions[idx];
    if (!t) return;

    const modal = document.getElementById("txInspectModal");
    const modalBody = document.getElementById("inspectModalBody");

    const amt = Number(t.amount || 0);
    const prob = Number(t.fraud_probability || 0);
    const score = Number(t.overall_risk_score || prob);
    const beh = Number(t.behavior_score || 0);

    modalBody.innerHTML = `
        <div class="inspect-grid">
            <div class="inspect-item"><span>User / Account ID</span><strong>${t.user_id || "N/A"}</strong></div>
            <div class="inspect-item"><span>Transaction Amount</span><strong>₹${amt.toLocaleString("en-IN", { minimumFractionDigits: 2 })}</strong></div>
            <div class="inspect-item"><span>Payment Channel</span><strong>${t.transaction_type}</strong></div>
            <div class="inspect-item"><span>Transaction Hour</span><strong>${t.transaction_hour}:00 hrs</strong></div>
            <div class="inspect-item"><span>Burst Frequency (Recent Tx)</span><strong>${t.recent_transactions} transactions</strong></div>
            <div class="inspect-item"><span>Failed Authentication Attempts</span><strong>${t.failed_attempts} attempts</strong></div>
            <div class="inspect-item"><span>Cross-Border Flag</span><strong>${t.is_international === 1 ? "Yes (International)" : "No (Domestic)"}</strong></div>
            <div class="inspect-item"><span>Merchant Risk Rating</span><strong>Level ${t.merchant_risk} of 5</strong></div>
        </div>

        <div style="background: #f8fafc; border: 1px solid #e2e8f0; border-radius: 10px; padding: 16px; margin-bottom: 16px;">
            <h4 style="margin: 0 0 10px; color: #123b59;">Risk Diagnostics</h4>
            <div style="display: flex; justify-content: space-between; font-size: 13px; margin-bottom: 6px;">
                <span>ML Fraud Probability (60%):</span>
                <b>${prob.toFixed(1)}%</b>
            </div>
            <div style="display: flex; justify-content: space-between; font-size: 13px; margin-bottom: 6px;">
                <span>Behavior Deviation Score (40%):</span>
                <b>${beh.toFixed(0)}/100</b>
            </div>
            <div style="display: flex; justify-content: space-between; font-size: 14px; font-weight: 700; color: #123b59; border-top: 1px solid #cbd5e1; padding-top: 6px;">
                <span>Combined Risk Score:</span>
                <span>${score.toFixed(1)}/100 (${t.risk_level})</span>
            </div>
        </div>

        <div style="background: #f1f5f9; padding: 12px 16px; border-radius: 8px; font-size: 13px; color: #334155;">
            <b>Flagged Indicators:</b> ${t.signals || "None (Transaction conforms to standard baselines)"}
        </div>
    `;

    modal.hidden = false;
    modal.classList.add("active");
    modal.style.display = "flex";
}

function closeInspectModal() {
    const modal = document.getElementById("txInspectModal");
    if (modal) {
        modal.hidden = true;
        modal.classList.remove("active");
        modal.style.display = "none";
    }
}

// Download CSV Report
function downloadFraudReport() {
    if (!bulkTransactions || bulkTransactions.length === 0) {
        alert("Please analyze a dataset first.");
        return;
    }

    let csv = "ID,User ID,Amount (INR),Channel,Hour,Recent Transactions,Failed Attempts,International,Merchant Risk,ML Fraud Probability,Behavior Score,Overall Risk Score,Risk Level,Flagged Signals\n";

    bulkTransactions.forEach((t, i) => {
        const escapeCSV = val => `"${String(val ?? '').replace(/"/g, '""')}"`;
        csv += [
            i + 1,
            escapeCSV(t.user_id),
            escapeCSV(t.amount),
            escapeCSV(t.transaction_type),
            escapeCSV(t.transaction_hour),
            escapeCSV(t.recent_transactions),
            escapeCSV(t.failed_attempts),
            escapeCSV(t.is_international === 1 ? 'Yes' : 'No'),
            escapeCSV(t.merchant_risk),
            escapeCSV(`${Number(t.fraud_probability || 0).toFixed(1)}%`),
            escapeCSV(t.behavior_score ?? 0),
            escapeCSV(t.overall_risk_score ?? t.fraud_probability),
            escapeCSV(t.risk_level),
            escapeCSV(t.signals || '')
        ].join(",") + "\n";
    });

    const blob = new Blob(["\uFEFF" + csv], { type: "text/csv;charset=utf-8;" });
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.download = `fraud_analysis_report_${new Date().toISOString().slice(0, 10)}.csv`;
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
    URL.revokeObjectURL(url);
}

// Download PDF Audit Report
function downloadBulkPDF() {
    if (!bulkTransactions || bulkTransactions.length === 0) {
        alert("Please analyze a dataset first.");
        return;
    }

    window.location.href = `${API_BASE}/bulk-download-pdf`;
}

// Close modal on escape or background click
window.addEventListener("click", (e) => {
    const modal = document.getElementById("txInspectModal");
    if (e.target === modal) closeInspectModal();
});

document.addEventListener("keydown", (e) => {
    if (e.key === "Escape") closeInspectModal();
});

// Initial boot
closeInspectModal();
loadDashboard();
loadHistory();
