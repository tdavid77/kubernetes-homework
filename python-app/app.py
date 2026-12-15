import os
import socket
import time
import logging
from concurrent.futures import ThreadPoolExecutor
from flask import Flask, jsonify, request
import requests

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s"
)

app = Flask(__name__)
APP_VERSION = os.getenv("APP_VERSION", "1.0")


def get_hostname():
    return socket.gethostname()


def calculate_primes(duration_seconds):
    """CPU-intenzív prímszámkeresés a megadott ideig."""
    end_time = time.time() + duration_seconds
    count = 0
    num = 2
    while time.time() < end_time:
        is_prime = True
        limit = int(num ** 0.5) + 1
        for i in range(2, limit):
            if num % i == 0:
                is_prime = False
                break
        if is_prime:
            count += 1
        num += 1
    return count


@app.route("/api/message")
def api_message():
    return jsonify({
        "message": "Hello from Python! - v2",
        "application": "Kubernetes homework"
    })


@app.route("/api/info")
def api_info():
    return jsonify({
        "hostname": get_hostname(),
        "version": APP_VERSION
    })


@app.route("/api/compute")
def api_compute():
    try:
        seconds = float(request.args.get("seconds", 5))
    except ValueError:
        seconds = 5.0

    # A feladatlap max. 15 másodpercet engedélyez
    seconds = max(0.1, min(seconds, 15.0))

    start = time.time()
    result = calculate_primes(seconds)
    elapsed = round(time.time() - start, 2)

    return jsonify({
        "hostname": get_hostname(),
        "execution_time": elapsed,
        "calculation": "prime numbers",
        "result": result
    })


@app.route("/health")
def health():
    return jsonify({"status": "healthy"}), 200


def send_compute_request(url, duration):
    try:
        resp = requests.get(f"{url}/api/compute", params={"seconds": duration}, timeout=30)
        logging.info(f"Status: {resp.status_code} | Response: {resp.text.strip()}")
    except Exception as e:
        logging.error(f"Connection error: {e}")


def run_load_generator():
    backend_url = os.getenv("BACKEND_URL", "http://python-backend:5000")
    request_interval = float(os.getenv("REQUEST_INTERVAL", "1"))
    compute_duration = float(os.getenv("COMPUTE_DURATION", "5"))
    concurrent_requests = int(os.getenv("CONCURRENT_REQUESTS", "3"))

    logging.info(
        f"Starting load generator -> URL: {backend_url}, "
        f"Interval: {request_interval}s, Duration: {compute_duration}s, "
        f"Concurrency: {concurrent_requests}"
    )

    with ThreadPoolExecutor(max_workers=concurrent_requests) as executor:
        while True:
            futures = [
                executor.submit(send_compute_request, backend_url, compute_duration)
                for _ in range(concurrent_requests)
            ]
            for f in futures:
                f.result()
            time.sleep(request_interval)


if __name__ == "__main__":
    mode = os.getenv("APP_MODE", "server").lower()
    if mode == "load-generator":
        run_load_generator()
    else:
        logging.info("Starting Flask server on port 5000...")
        app.run(host="0.0.0.0", port=5000, threaded=True)