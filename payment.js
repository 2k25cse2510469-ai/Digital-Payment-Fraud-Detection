// =========================================
// GLOBAL API BASE & SIMULATION STATE
// =========================================
const API_BASE = (window.location.protocol === "file:" || (window.location.port !== "5000" && window.location.port !== ""))
    ? "http://127.0.0.1:5000"
    : "";

let currentSimulationId = null;
let currentSimulationData = null;
let currentRiskLevel = null;

// DOM Elements - Inputs
const recipientNameInput = document.getElementById("recipientName");
const recipientIdInput = document.getElementById("recipientId");
const paymentAmountInput = document.getElementById("paymentAmount");
const paymentMethodInput = document.getElementById("paymentMethod"); 

// DOM Elements - Preview
const previewAmount = document.getElementById("previewAmount");
const previewRecipient = document.getElementById("previewRecipient");
const previewRecipientId = document.getElementById("previewRecipientId");
const previewMethod = document.getElementById("previewMethod");
const liveStatusBadge = document.getElementById("liveStatusBadge");
const previewFlowStatus = document.getElementById("previewFlowStatus");

// =========================================
// METHOD SELECTOR HANDLER
// =========================================
function selectMethod(method) {
    paymentMethodInput.value = method;

    document.querySelectorAll(".method-chip").forEach(chip => {
        if (chip.getAttribute("data-method") === method) {
            chip.classList.add("active");
        } else {
            chip.classList.remove("active");
        }
    });

    const label = document.getElementById("recipientIdLabel");
    if (label) {
        if (method === "UPI") {
            label.innerText = "Recipient UPI ID / VPA";
            recipientIdInput.placeholder = "e.g. merchant@upi";
        } else if (method === "Card") {
            label.innerText = "Recipient Card Number / Token";
            recipientIdInput.placeholder = "e.g. 4532 **** **** 8821";
        } else if (method === "NetBanking") {
            label.innerText = "Beneficiary Account Number / IFSC";
            recipientIdInput.placeholder = "e.g. 982100452391 (HDFC0001)";
        } else if (method === "Wallet") {
            label.innerText = "Recipient Wallet Mobile / ID";
            recipientIdInput.placeholder = "e.g. 9876543210@wallet";
        }
    }

    updatePaymentPreview();
}

function setQuickAmount(amt) {
    paymentAmountInput.value = amt;
    updatePaymentPreview();
}

// =========================================
// UPDATE PREVIEW
// =========================================
function updatePaymentPreview() {
    previewRecipient.textContent = recipientNameInput.value.trim() || "Not entered";
    previewRecipientId.textContent = recipientIdInput.value.trim() || "Not entered";

    const amount = Number(paymentAmountInput.value);
    if (paymentAmountInput.value && amount > 0) {
        previewAmount.textContent = "₹" + amount.toLocaleString("en-IN", {
            minimumFractionDigits: 2,
            maximumFractionDigits: 2
        });
    } else {
        previewAmount.textContent = "₹0.00";
    }

    previewMethod.textContent = paymentMethodInput.value || "UPI";
}

// Attach input listeners
recipientNameInput.addEventListener("input", updatePaymentPreview);
recipientIdInput.addEventListener("input", updatePaymentPreview);
paymentAmountInput.addEventListener("input", updatePaymentPreview);

// =========================================
// QUICK SCENARIO PRESETS
// =========================================
function loadSimScenario(level) {
    if (level === "LOW") {
        selectMethod("UPI");
        recipientNameInput.value = "Fresh Groceries Supermart";
        recipientIdInput.value = "freshgroceries@upi";
        paymentAmountInput.value = "480";

        document.getElementById("simUserId").value = "U0001";
        document.getElementById("simTransactionHour").value = "14";
        document.getElementById("simRecentTransactions").value = "1";
        document.getElementById("simLocationChanged").value = "0";
        document.getElementById("simDeviceChanged").value = "0";
        document.getElementById("simAccountAge").value = "450";
        document.getElementById("simFailedAttempts").value = "0";
        document.getElementById("simInternational").value = "0";
        document.getElementById("simMerchantRisk").value = "1";
    } else if (level === "MEDIUM") {
        selectMethod("NetBanking");
        recipientNameInput.value = "Online Electronics Store";
        recipientIdInput.value = "orders@techhub.net";
        paymentAmountInput.value = "26500";

        document.getElementById("simUserId").value = "U0001";
        document.getElementById("simTransactionHour").value = "2";
        document.getElementById("simRecentTransactions").value = "5";
        document.getElementById("simLocationChanged").value = "1";
        document.getElementById("simDeviceChanged").value = "0";
        document.getElementById("simAccountAge").value = "450";
        document.getElementById("simFailedAttempts").value = "2";
        document.getElementById("simInternational").value = "0";
        document.getElementById("simMerchantRisk").value = "3";
    } else if (level === "HIGH") {
        selectMethod("Card");
        recipientNameInput.value = "Offshore Crypto Depot";
        recipientIdInput.value = "vault99@international";
        paymentAmountInput.value = "94500";

        document.getElementById("simUserId").value = "U0001";
        document.getElementById("simTransactionHour").value = "3";
        document.getElementById("simRecentTransactions").value = "12";
        document.getElementById("simLocationChanged").value = "1";
        document.getElementById("simDeviceChanged").value = "1";
        document.getElementById("simAccountAge").value = "15";
        document.getElementById("simFailedAttempts").value = "4";
        document.getElementById("simInternational").value = "1";
        document.getElementById("simMerchantRisk").value = "5";
    }

    updatePaymentPreview();
}

// =========================================
// REAL-TIME PAYMENT INITIATION & ANALYSIS
// =========================================
async function initiatePaymentAnalysis() {
    const btn = document.getElementById("analyzePaymentBtn");
    const amount = Number(paymentAmountInput.value);

    if (!amount || amount <= 0) {
        alert("Please enter a valid payment amount.");
        return;
    }

    const payload = {
        recipient_name: recipientNameInput.value.trim() || "Anonymous Recipient",
        recipient_reference: recipientIdInput.value.trim() || "payment@sim",
        user_id: document.getElementById("simUserId").value.trim() || "U0001",
        amount: amount,
        payment_method: paymentMethodInput.value || "UPI",
        transaction_hour: Number(document.getElementById("simTransactionHour").value),
        recent_transactions: Number(document.getElementById("simRecentTransactions").value),
        location_changed: Number(document.getElementById("simLocationChanged").value),
        device_changed: Number(document.getElementById("simDeviceChanged").value),
        account_age_days: Number(document.getElementById("simAccountAge").value),
        failed_attempts: Number(document.getElementById("simFailedAttempts").value),
        is_international: Number(document.getElementById("simInternational").value),
        merchant_risk: Number(document.getElementById("simMerchantRisk").value)
    };

    btn.disabled = true;
    btn.innerHTML = "⏳ Evaluating ML Model & Behavioral Signals...";
    liveStatusBadge.textContent = "Analyzing Risk...";
    liveStatusBadge.style.background = "rgba(234, 179, 8, 0.3)";

    try {
        const response = await fetch(`${API_BASE}/api/simulator/analyze`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify(payload)
        });

        const data = await response.json();
        if (!response.ok) {
            throw new Error(data.error || "Simulation analysis failed.");
        }

        currentSimulationId = data.simulation_id;
        currentSimulationData = data;
        currentRiskLevel = data.overall_risk_level;

        handleSimulationIntervention(data);

    } catch (error) {
        console.error("Simulation error:", error);
        alert("Simulation Error: " + error.message + "\nPlease ensure the backend is running (python app.py)");
    } finally {
        btn.disabled = false;
        btn.innerHTML = "🛡️ Pay Now (Simulated Security Check) →";
    }
}

// =========================================
// DYNAMIC INTERVENTION ROUTER
// =========================================
async function handleSimulationIntervention(data) {
    const riskLevel = data.overall_risk_level;

    if (riskLevel === "LOW") {
        liveStatusBadge.textContent = "🟢 Low Risk (Cleared)";
        liveStatusBadge.style.background = "rgba(34, 197, 94, 0.3)";
        previewFlowStatus.textContent = "Approved & Completed";
        previewFlowStatus.style.color = "#86efac";

        // LOW risk: Allow normal simulated completion automatically
        try {
            const confirmRes = await fetch(`${API_BASE}/api/simulator/confirm`, {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({
                    simulation_id: currentSimulationId,
                    risk_acknowledged: 0
                })
            });
            const confirmData = await confirmRes.json();

            showLowRiskReceipt(confirmData);
            loadSimulationHistory();
        } catch (e) {
            console.error("Auto confirm error:", e);
        }

    } else if (riskLevel === "MEDIUM") {
        liveStatusBadge.textContent = "🟡 Caution Required";
        liveStatusBadge.style.background = "rgba(234, 179, 8, 0.4)";
        previewFlowStatus.textContent = "Caution Intervention Active";
        previewFlowStatus.style.color = "#fde047";

        showMediumRiskModal(data);

    } else if (riskLevel === "HIGH") {
        liveStatusBadge.textContent = "🔴 CRITICAL FRAUD ALERT";
        liveStatusBadge.style.background = "rgba(239, 68, 68, 0.4)";
        previewFlowStatus.textContent = "Blocked (Override Required)";
        previewFlowStatus.style.color = "#fca5a5";

        showHighRiskModal(data);
    }
}

// =========================================
// MODAL CONTROLLERS
// =========================================
function showLowRiskReceipt(confirmData) {
    document.getElementById("receiptRef").textContent = confirmData.reference_code || `SIM-TXN-${currentSimulationId}`;
    document.getElementById("receiptRecipient").textContent = confirmData.recipient_name || currentSimulationData.recipient_name;
    document.getElementById("receiptAmount").textContent = "₹" + Number(confirmData.amount || currentSimulationData.amount).toLocaleString("en-IN", { minimumFractionDigits: 2 });
    document.getElementById("receiptMethod").textContent = confirmData.payment_method || currentSimulationData.payment_method;
    document.getElementById("receiptTime").textContent = confirmData.decided_at || new Date().toLocaleString("en-IN");
    document.getElementById("receiptScore").textContent = `LOW (${currentSimulationData.overall_risk_score}/100)`;

    const m = document.getElementById("lowRiskModal");
    m.hidden = false;
    m.classList.add("active");
    m.style.display = "flex";
}

function showMediumRiskModal(data) {
    document.getElementById("medMlProb").textContent = `${data.fraud_probability.toFixed(1)}%`;
    document.getElementById("medBehScore").textContent = `${data.behavior_score.toFixed(0)}/100`;
    document.getElementById("medOverallScore").textContent = `${data.overall_risk_score.toFixed(1)}/100`;

    const list = document.getElementById("medFactorsList");
    list.innerHTML = "";
    const factors = data.behavior_factors || [];
    if (factors.length === 0) {
        list.innerHTML = "<li>Elevated risk patterns detected by Random Forest model.</li>";
    } else {
        factors.forEach(f => {
            const li = document.createElement("li");
            li.textContent = f;
            list.appendChild(li);
        });
    }

    const m = document.getElementById("medRiskModal");
    m.hidden = false;
    m.classList.add("active");
    m.style.display = "flex";
}

function showHighRiskModal(data) {
    document.getElementById("highMlProb").textContent = `${data.fraud_probability.toFixed(1)}%`;
    document.getElementById("highBehScore").textContent = `${data.behavior_score.toFixed(0)}/100`;
    document.getElementById("highOverallScore").textContent = `${data.overall_risk_score.toFixed(1)}/100`;

    const list = document.getElementById("highFactorsList");
    list.innerHTML = "";
    const factors = data.behavior_factors || [];
    if (factors.length === 0) {
        list.innerHTML = "<li>Strong anomalous markers match hostile payment takeover indicators.</li>";
    } else {
        factors.forEach(f => {
            const li = document.createElement("li");
            li.textContent = f;
            list.appendChild(li);
        });
    }

    // Reset mandatory checkbox
    const chk = document.getElementById("mandatoryRiskCheck");
    chk.checked = false;
    document.getElementById("highRiskOverrideBtn").disabled = true;

    const m = document.getElementById("highRiskModal");
    m.hidden = false;
    m.classList.add("active");
    m.style.display = "flex";
}

function toggleHighRiskOverrideBtn() {
    const chk = document.getElementById("mandatoryRiskCheck");
    const btn = document.getElementById("highRiskOverrideBtn");
    btn.disabled = !chk.checked;
}

function closeAllModals() {
    ["lowRiskModal", "medRiskModal", "highRiskModal"].forEach(id => {
        const m = document.getElementById(id);
        if (m) {
            m.hidden = true;
            m.classList.remove("active");
            m.style.display = "none";
        }
    });
}

// =========================================
// CONFIRM SIMULATED PAYMENT
// =========================================
async function confirmSimulatedPayment(acknowledged) {
    if (!currentSimulationId) return;

    try {
        const response = await fetch(`${API_BASE}/api/simulator/confirm`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
                simulation_id: currentSimulationId,
                risk_acknowledged: acknowledged,
                override_reason: acknowledged === 1 ? "User explicitly accepted high risk liability via simulator override" : ""
            })
        });

        const data = await response.json();
        if (!response.ok) {
            alert(data.error || "Confirmation rejected.");
            return;
        }

        closeAllModals();
        showLowRiskReceipt(data);
        loadSimulationHistory();

    } catch (error) {
        console.error("Confirm error:", error);
        alert("Failed to confirm simulated payment: " + error.message);
    }
}

// =========================================
// CANCEL SIMULATED PAYMENT
// =========================================
async function cancelSimulatedPayment(reason) {
    if (!currentSimulationId) {
        closeAllModals();
        return;
    }

    try {
        const response = await fetch(`${API_BASE}/api/simulator/cancel`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
                simulation_id: currentSimulationId,
                reason: reason || "User declined after fraud intervention"
            })
        });

        const data = await response.json();
        closeAllModals();

        liveStatusBadge.textContent = "🛑 Cancelled / Declined";
        liveStatusBadge.style.background = "rgba(239, 68, 68, 0.3)";
        previewFlowStatus.textContent = "Aborted";
        previewFlowStatus.style.color = "#f87171";

        loadSimulationHistory();

        alert("🛡️ Protection Activated: Payment safely cancelled. Record logged in audit trail.");

    } catch (error) {
        console.error("Cancel error:", error);
        closeAllModals();
    }
}

// =========================================
// LOAD SIMULATION AUDIT HISTORY
// =========================================
async function loadSimulationHistory() {
    try {
        const response = await fetch(`${API_BASE}/api/simulator/history`);
        if (!response.ok) return;

        const data = await response.json();
        const stats = data.stats || {};
        const history = data.history || [];

        // Update Counters
        document.getElementById("cntTotal").textContent = stats.total_attempts || 0;
        document.getElementById("cntCompleted").textContent = stats.total_completed || 0;
        document.getElementById("cntCancelled").textContent = stats.total_cancelled || 0;
        document.getElementById("cntOverridden").textContent = stats.total_overridden || 0;

        // Render Table
        const tbody = document.getElementById("simAuditTableBody");
        if (!tbody) return;

        if (history.length === 0) {
            tbody.innerHTML = `<tr><td colspan="9" style="text-align: center; padding: 20px; color: #64748b;">No simulation sessions recorded yet. Run a payment above to test.</td></tr>`;
            return;
        }

        let html = "";
        history.forEach(item => {
            const status = item.payment_status || "PENDING_REVIEW";
            let badgeClass = "badge-pending";
            let badgeText = status;

            if (status === "COMPLETED") {
                badgeClass = "badge-completed";
                badgeText = "✅ Completed Normal";
            } else if (status === "COMPLETED_AFTER_WARNING") {
                badgeClass = "badge-warning-completed";
                badgeText = "⚠️ Completed Caution";
            } else if (status === "OVERRIDDEN_HIGH_RISK") {
                badgeClass = "badge-override";
                badgeText = "🛑 High-Risk Override";
            } else if (status.startsWith("CANCELLED")) {
                badgeClass = "badge-cancelled";
                badgeText = status === "CANCELLED_HIGH_RISK" ? "🚫 Blocked / Declined" : "❌ Cancelled by User";
            }

            const riskLvl = item.overall_risk_level || "UNKNOWN";
            let riskBadge = `<span style="color: #166534; font-weight: 700;">🟢 LOW</span>`;
            if (riskLvl === "MEDIUM") {
                riskBadge = `<span style="color: #b45309; font-weight: 700;">🟡 MEDIUM</span>`;
            } else if (riskLvl === "HIGH") {
                riskBadge = `<span style="color: #b91c1c; font-weight: 700;">🔴 HIGH</span>`;
            }

            const ref = item.reference_code || `SIM-${item.payment_id}`;
            const ack = item.risk_acknowledged === 1 ? `<span style="color: #b45309; font-weight: 700;">Yes</span>` : `No`;

            html += `
                <tr>
                    <td><code>${ref}</code></td>
                    <td><b>${item.recipient_name || "—"}</b><br/><small style="color: #64748b;">${item.recipient_reference || ""}</small></td>
                    <td>₹${Number(item.amount || 0).toLocaleString("en-IN", { minimumFractionDigits: 2 })}</td>
                    <td>${item.transaction_type || "—"}</td>
                    <td><b>${Number(item.fraud_probability || 0).toFixed(1)}%</b></td>
                    <td>${riskBadge}</td>
                    <td><span class="status-badge ${badgeClass}">${badgeText}</span></td>
                    <td>${ack}</td>
                    <td style="font-size: 11px; color: #64748b;">${item.decided_at || item.created_at || "—"}</td>
                </tr>
            `;
        });

        tbody.innerHTML = html;

    } catch (error) {
        console.error("Audit load error:", error);
    }
}

// Clear Audit Log
async function clearSimulationHistory() {
    if (!confirm("Are you sure you want to clear the simulation audit history?")) return;

    try {
        const response = await fetch(`${API_BASE}/api/simulator/clear-history`, { method: "POST" });
        if (response.ok) {
            loadSimulationHistory();
        }
    } catch (error) {
        console.error("Clear error:", error);
    }
}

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

// Initial preview, status check, and audit log load
closeAllModals();
updatePaymentPreview();
checkBackendStatus();
loadSimulationHistory();
