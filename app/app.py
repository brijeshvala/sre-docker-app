import time
import requests
from flask import Flask, jsonify, render_template, g
from prometheus_client import Counter, Histogram, generate_latest, CONTENT_TYPE_LATEST

app = Flask(__name__)

# Prometheus Metrics Definition
REQUEST_COUNT = Counter('http_requests_total', 'Total HTTP Requests', ['method', 'endpoint', 'status'])
REQUEST_LATENCY = Histogram('http_request_duration_seconds', 'HTTP Request Latency', ['endpoint'])
EGRESS_COUNT = Counter('egress_requests_total', 'Total Egress External Calls', ['target', 'status'])

@app.before_request
def start_timer():
    # Store start time per-request using thread-safe flask.g
    g.start_time = time.time()

@app.after_request
def log_request(response):
    if hasattr(g, 'start_time'):
        latency = time.time() - g.start_time
        endpoint = response.headers.get('X-Endpoint', 'unknown')
        REQUEST_LATENCY.labels(endpoint=endpoint).observe(latency)
    return response

# Root Route: Serves static template
@app.route('/')
def home():
    REQUEST_COUNT.labels(method='GET', endpoint='/', status='200').inc()
    response = render_template('index.html')
    return response

# Ingress Test Endpoint
@app.route('/ingress')
def ingress_test():
    REQUEST_COUNT.labels(method='GET', endpoint='/ingress', status='200').inc()
    response = jsonify({"type": "ingress", "status": "payload_received"})
    response.headers['X-Endpoint'] = '/ingress'
    return response, 200

# Egress Test Endpoint
@app.route('/egress')
def egress_test():
    # Primary target with a reliable fallback
    target_url = "https://api.github.com/zen"
    headers = {'User-Agent': 'Mozilla/5.0'}
    
    try:
        # Increased timeout to 10s to account for external network jitter
        ext_response = requests.get(target_url, headers=headers, timeout=10)
        EGRESS_COUNT.labels(target='github', status=str(ext_response.status_code)).inc()
        REQUEST_COUNT.labels(method='GET', endpoint='/egress', status='200').inc()

        response = jsonify({
            "type": "egress",
            "outbound_status": ext_response.status_code,
            "data": ext_response.text.strip()
        })
        response.headers['X-Endpoint'] = '/egress'
        return response, 200

    except requests.exceptions.Timeout:
        # Handle timeout specifically without throwing a 500
        EGRESS_COUNT.labels(target='github', status='timeout').inc()
        REQUEST_COUNT.labels(method='GET', endpoint='/egress', status='504').inc()

        response = jsonify({
            "type": "egress",
            "error": "Outbound request timed out. External service was too slow."
        })
        response.headers['X-Endpoint'] = '/egress'
        return response, 504

    except Exception as e:
        EGRESS_COUNT.labels(target='github', status='failed').inc()
        REQUEST_COUNT.labels(method='GET', endpoint='/egress', status='500').inc()

        response = jsonify({"type": "egress", "error": str(e)})
        response.headers['X-Endpoint'] = '/egress'
        return response, 500

# Prometheus Metrics Scraping Endpoint
@app.route('/metrics')
def metrics():
    return generate_latest(), 200, {'Content-Type': CONTENT_TYPE_LATEST}

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000)
