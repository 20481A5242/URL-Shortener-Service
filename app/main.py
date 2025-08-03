import threading
import string
import random
import time
import datetime
from urllib.parse import urlparse
from flask import Flask, request, jsonify, redirect, abort

url_store = {}
lock = threading.Lock()


app = Flask(__name__)

def generate_short_code():
    """Generates a unique, 6-character alphanumeric short code."""
    characters = string.ascii_letters + string.digits
    while True:
        short_code = ''.join(random.choice(characters) for _ in range(6))
        if short_code not in url_store:
            return short_code

def is_valid_url(url):
    """Checks if a URL is valid."""
    try:
        result = urlparse(url)
        return all([result.scheme, result.netloc])
    except ValueError:
        return False

@app.route('/')
def health_check():
    return jsonify({
        "status": "healthy",
        "service": "URL Shortener API"
    })

@app.route('/api/health')
def api_health():
    return jsonify({
        "status": "ok",
        "message": "URL Shortener API is running"
    })

@app.route('/api/shorten', methods=['POST'])
def shorten_url():
    """Accepts a long URL and returns a unique short code."""
    data = request.get_json()
    long_url = data.get('url')

    if not long_url or not is_valid_url(long_url):
        return jsonify({"error": "Invalid URL provided"}), 400

    with lock:
        # Check if URL already exists
        for short_code, entry in url_store.items():
            if entry['long_url'] == long_url:
                return jsonify({
                    "short_code": short_code,
                    "short_url": request.host_url + short_code
                })
        
        # If not, create a new one
        short_code = generate_short_code()
        url_store[short_code] = {
            "long_url": long_url,
            "clicks": 0,
            "created_at": time.time()
        }
    
    return jsonify({
        "short_code": short_code,
        "short_url": request.host_url + short_code
    })

@app.route('/<short_code>', methods=['GET'])
def redirect_to_url(short_code):
    """Redirects to the original URL and tracks clicks."""
    with lock:
        url_entry = url_store.get(short_code)

    if url_entry:
        with lock:
            url_entry['clicks'] += 1
        return redirect(url_entry['long_url'])
    else:
        abort(404)
        
@app.route('/api/stats/<short_code>', methods=['GET'])
def get_stats(short_code):
    """Returns analytics for a short code."""
    with lock:
        url_entry = url_store.get(short_code)

    if url_entry:
        # Convert the timestamp to a more readable format
        created_at_iso = datetime.datetime.fromtimestamp(url_entry['created_at']).isoformat()
        
        return jsonify({
            "url": url_entry['long_url'],
            "clicks": url_entry['clicks'],
            "created_at": created_at_iso
        })
    else:
        abort(404)

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)