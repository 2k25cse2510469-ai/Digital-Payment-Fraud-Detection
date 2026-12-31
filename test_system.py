import io
import json
import os
import sys
import importlib.util

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

spec = importlib.util.spec_from_file_location("test_app_mod", os.path.join(BASE_DIR, "app.py"))
test_app_mod = importlib.util.module_from_spec(spec)
sys.modules["test_app_mod"] = test_app_mod
spec.loader.exec_module(test_app_mod)
app = test_app_mod.app

client = app.test_client()

print("=== 1. Testing Static Routes ===")
for route in ['/', '/payment-simulator', '/style.css', '/script.js', '/payment.css', '/payment.js', '/health', '/test_transactions.csv', '/test_transactions.xlsx', '/test_transactions.pdf']:
    res = client.get(route)
    assert res.status_code == 200, f"Route {route} failed with {res.status_code}"
    print(f"Route {route:25s}: OK (200)")

print("\n=== 2. Testing Module 1: Individual & Behaviour Prediction ===")
res_low = client.post('/predict', json={
    'user_id': 'U0001',
    'amount': 1200,
    'transaction_type': 'UPI',
    'transaction_hour': 14,
    'recent_transactions': 1,
    'location_changed': 0,
    'device_changed': 0,
    'account_age_days': 450,
    'failed_attempts': 0,
    'is_international': 0,
    'merchant_risk': 1
})
data_low = res_low.get_json()
print("Low Risk Test:", data_low['overall_risk_level'], f"ML: {data_low['fraud_probability']}%, Beh: {data_low['behavior_score']}, Overall: {data_low['overall_risk_score']}")

res_high = client.post('/predict', json={
    'user_id': 'U0001',
    'amount': 89000,
    'transaction_type': 'Card',
    'transaction_hour': 3,
    'recent_transactions': 11,
    'location_changed': 1,
    'device_changed': 1,
    'account_age_days': 15,
    'failed_attempts': 4,
    'is_international': 1,
    'merchant_risk': 5
})
data_high = res_high.get_json()
print("High Risk Test:", data_high['overall_risk_level'], f"ML: {data_high['fraud_probability']}%, Beh: {data_high['behavior_score']}, Overall: {data_high['overall_risk_score']}")

print("\n=== 3. Testing Module 2: Bulk Transaction Analysis (CSV, Excel, PDF) ===")
for fmt, path in [('CSV', 'digitalpaymentfraud/test_transactions.csv'), ('Excel', 'digitalpaymentfraud/test_transactions.xlsx'), ('PDF', 'digitalpaymentfraud/test_transactions.pdf')]:
    with open(path, 'rb') as f:
        res = client.post('/bulk-predict', data={'file': (io.BytesIO(f.read()), path.split('/')[-1])})
    d = res.get_json()
    assert res.status_code == 200, f"Bulk {fmt} failed: {d}"
    print(f"Bulk {fmt:6s}: OK (Total: {d['total']}, Low: {d['low']}, Med: {d['medium']}, High: {d['high']}, Vol: INR {d['summary']['total_volume']})")

# Test PDF report download
res_pdf_dl = client.get('/bulk-download-pdf')
assert res_pdf_dl.status_code == 200
print(f"Bulk PDF Download: OK ({len(res_pdf_dl.data)} bytes)")

print("\n=== 4. Testing Module 3: Payment Protection Simulator ===")
res_sim_low = client.post('/api/simulator/analyze', json={
    'recipient_name': 'Fresh Groceries',
    'recipient_reference': 'fresh@upi',
    'user_id': 'U0001',
    'amount': 450,
    'payment_method': 'UPI',
    'transaction_hour': 14,
    'recent_transactions': 1,
    'location_changed': 0,
    'device_changed': 0,
    'account_age_days': 450,
    'failed_attempts': 0,
    'is_international': 0,
    'merchant_risk': 1
})
sim_low_data = res_sim_low.get_json()
print("Simulator Low Risk:", sim_low_data['overall_risk_level'], "Intervention:", sim_low_data['intervention_type'])
res_conf_low = client.post('/api/simulator/confirm', json={'simulation_id': sim_low_data['simulation_id'], 'risk_acknowledged': 0})
print("Confirm Low Risk:", res_conf_low.get_json()['status'])

res_sim_med = client.post('/api/simulator/analyze', json={
    'recipient_name': 'Tech Store',
    'recipient_reference': 'orders@tech',
    'user_id': 'U0001',
    'amount': 26500,
    'payment_method': 'NetBanking',
    'transaction_hour': 2,
    'recent_transactions': 5,
    'location_changed': 1,
    'device_changed': 0,
    'account_age_days': 450,
    'failed_attempts': 2,
    'is_international': 0,
    'merchant_risk': 3
})
sim_med_data = res_sim_med.get_json()
print("Simulator Medium Risk:", sim_med_data['overall_risk_level'], "Intervention:", sim_med_data['intervention_type'])
res_can_med = client.post('/api/simulator/cancel', json={'simulation_id': sim_med_data['simulation_id'], 'reason': 'User aborted on caution'})
print("Cancel Medium Risk:", res_can_med.get_json()['status'])

res_sim_high = client.post('/api/simulator/analyze', json={
    'recipient_name': 'Offshore Depot',
    'recipient_reference': 'crypto@offshore',
    'user_id': 'U0001',
    'amount': 94500,
    'payment_method': 'Card',
    'transaction_hour': 3,
    'recent_transactions': 12,
    'location_changed': 1,
    'device_changed': 1,
    'account_age_days': 15,
    'failed_attempts': 4,
    'is_international': 1,
    'merchant_risk': 5
})
sim_high_data = res_sim_high.get_json()
print("Simulator High Risk:", sim_high_data['overall_risk_level'], "Intervention:", sim_high_data['intervention_type'])

res_high_no_ack = client.post('/api/simulator/confirm', json={'simulation_id': sim_high_data['simulation_id'], 'risk_acknowledged': 0})
assert res_high_no_ack.status_code == 403
print("Confirm High Risk without Ack: Blocked as expected (HTTP 403)")

res_high_ack = client.post('/api/simulator/confirm', json={'simulation_id': sim_high_data['simulation_id'], 'risk_acknowledged': 1, 'override_reason': 'Urgent transfer'})
print("Confirm High Risk with Ack:", res_high_ack.get_json()['status'])

res_hist = client.get('/api/simulator/history')
hist_data = res_hist.get_json()
print("Simulator Audit Records Count:", len(hist_data['history']), "Stats:", hist_data['stats'])

print("\n=== ALL END-TO-END VERIFICATION CHECKS PASSED SUCCESSFULLY! ===")
