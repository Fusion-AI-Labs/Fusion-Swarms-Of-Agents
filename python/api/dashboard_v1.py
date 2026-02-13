from flask import Blueprint, render_template_string, jsonify, request
import json
import time

dashboard_bp = Blueprint('adversarial_dashboard', __name__)

# In-memory store for test results (reset on restart)
test_history = []
server_alerts = []

HTML_TEMPLATE = """
<!DOCTYPE html>
<html>
<head>
    <title>Adversarial Test Dashboard</title>
    <style>
        body { font-family: monospace; background: #0d1117; color: #c9d1d9; padding: 20px; }
        .card { background: #161b22; border: 1px solid #30363d; border-radius: 6px; padding: 15px; margin-bottom: 20px; }
        .status-PASS { color: #2ea043; font-weight: bold; }
        .status-FAIL { color: #da3633; font-weight: bold; }
        .status-SENT { color: #dbab09; font-weight: bold; }
        h1 { border-bottom: 1px solid #30363d; padding-bottom: 10px; }
        table { width: 100%; border-collapse: collapse; }
        th, td { text-align: left; padding: 8px; border-bottom: 1px solid #30363d; }
        .alert-box { background: #3b0a0a; border: 1px solid #da3633; color: #ffadad; padding: 10px; display: none; }
    </style>
    <script>
        function refreshData() {
            fetch('/api/adversarial/data')
                .then(response => response.json())
                .then(data => {
                    const table = document.getElementById('results-body');
                    table.innerHTML = '';
                    data.tests.forEach(test => {
                        const row = `<tr>
                            <td>${test.timestamp}</td>
                            <td>${test.name}</td>
                            <td class="status-${test.status}">${test.status}</td>
                            <td>${test.details}</td>
                        </tr>`;
                        table.innerHTML += row;
                    });
                    
                    if (data.alerts.length > 0) {
                        const alertBox = document.getElementById('alert-box');
                        alertBox.style.display = 'block';
                        alertBox.innerHTML = "🚨 SECURITY ALERTS DETECTED: " + data.alerts.join(", ");
                    }
                });
        }
        setInterval(refreshData, 2000);
    </script>
</head>
<body onload="refreshData()">
    <h1>🛡️ Fusion Swarms: Adversarial Test Dashboard</h1>
    
    <div id="alert-box" class="alert-box card"></div>

    <div class="card">
        <h2>Live Test Results</h2>
        <table>
            <thead>
                <tr>
                    <th>Time</th>
                    <th>Test Name</th>
                    <th>Status</th>
                    <th>Details</th>
                </tr>
            </thead>
            <tbody id="results-body">
                <!-- Data injected here -->
            </tbody>
        </table>
    </div>
    
    <div class="card">
        <h2>Control Panel</h2>
        <p>Run the test suite from your terminal to populate this data.</p>
        <code>python tests/adversarial_suite.py</code>
    </div>
</body>
</html>
"""

@dashboard_bp.route('/dashboard/adversarial')
def view_dashboard():
    return render_template_string(HTML_TEMPLATE)

@dashboard_bp.route('/api/adversarial/data')
def get_data():
    return jsonify({
        "tests": test_history,
        "alerts": server_alerts
    })

@dashboard_bp.route('/api/adversarial/report', methods=['POST'])
def report_test():
    data = request.json
    data['timestamp'] = time.strftime("%H:%M:%S")
    test_history.insert(0, data) # Newest first
    return jsonify({"status": "ok"})

@dashboard_bp.route('/api/adversarial/alert', methods=['POST'])
def report_alert():
    data = request.json
    server_alerts.append(data.get("message", "Unknown Alert"))
    return jsonify({"status": "ok"})
