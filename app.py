from flask import Flask, render_template, request, jsonify, send_file
import os
import httpx
from io import BytesIO
from dotenv import load_dotenv
from memory import load_memory
from exports import make_markdown, make_pdf, make_ics
from datetime import datetime

load_dotenv()

app = Flask(__name__, template_folder='templates', static_folder='static')
app.config['JSON_SORT_KEYS'] = False

API_BASE_URL = os.getenv("TRAVEL_PLANNER_API_URL", "http://127.0.0.1:8001").rstrip("/")


def _to_iso(date_str):
    """Convert date string to ISO format if not None"""
    return date_str if date_str else None


def call_api(payload: dict):
    """Call the travel planning API"""
    with httpx.Client(timeout=180) as client:  # Increased from 120 to 180 seconds
        res = client.post(f"{API_BASE_URL}/plan", json=payload)
        res.raise_for_status()
        return res.json()["result"]


@app.route('/')
def index():
    """Main page"""
    trips = load_memory()
    past_trips = [
        {"id": i, "title": f"{i+1}. {t.get('query', '(no query)')}", "data": t}
        for i, t in enumerate(reversed(trips))
    ]
    return render_template('index.html', 
                         api_url=API_BASE_URL,
                         past_trips=past_trips)


@app.route('/api/plan', methods=['POST'])
def plan_trip():
    """API endpoint to plan a trip"""
    data = request.json
    
    payload = {
        "user_input": data.get("user_input"),
        "origin": data.get("origin") or None,
        "destination": data.get("destination") or None,
        "days": int(data.get("days")) if data.get("days") else None,
        "start_date": _to_iso(data.get("start_date")),
        "end_date": _to_iso(data.get("end_date")),
        "budget": data.get("budget") or None,
        "max_steps": 10,
    }
    
    try:
        result = call_api(payload)
        return jsonify({"success": True, "result": result})
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 400


@app.route('/api/trips', methods=['GET'])
def get_trips():
    """Get all saved trips"""
    trips = load_memory()
    past_trips = [
        {"id": i, "title": f"{i+1}. {t.get('query', '(no query)')}", "query": t.get("query")}
        for i, t in enumerate(reversed(trips))
    ]
    return jsonify({"trips": past_trips})


@app.route('/api/trip/<int:trip_id>', methods=['GET'])
def get_trip(trip_id):
    """Get a specific trip"""
    trips = load_memory()
    if trip_id < 0 or trip_id >= len(trips):
        return jsonify({"error": "Trip not found"}), 404
    
    trip = list(reversed(trips))[trip_id]
    return jsonify(trip)


@app.route('/export/markdown', methods=['POST'])
def export_markdown():
    """Export itinerary as markdown"""
    data = request.json
    itinerary_text = data.get("itinerary", "")
    md_bytes = make_markdown(itinerary_text)
    
    return send_file(
        BytesIO(md_bytes),
        mimetype="text/markdown",
        as_attachment=True,
        download_name="itinerary.md"
    )


@app.route('/export/pdf', methods=['POST'])
def export_pdf():
    """Export itinerary as PDF"""
    data = request.json
    itinerary_text = data.get("itinerary", "")
    pdf_bytes = make_pdf(itinerary_text, title="Travel Itinerary")
    
    return send_file(
        BytesIO(pdf_bytes),
        mimetype="application/pdf",
        as_attachment=True,
        download_name="itinerary.pdf"
    )


@app.route('/export/ics', methods=['POST'])
def export_ics():
    """Export itinerary as calendar"""
    data = request.json
    ics_bytes = make_ics(
        origin=data.get("origin"),
        destination=data.get("destination"),
        start_date_iso=data.get("start_date"),
        days=data.get("days"),
        itinerary_text=data.get("itinerary"),
    )
    
    return send_file(
        BytesIO(ics_bytes),
        mimetype="text/calendar",
        as_attachment=True,
        download_name="itinerary.ics"
    )


@app.route('/health')
def health():
    """Health check endpoint"""
    return jsonify({"status": "ok"})


if __name__ == '__main__':
    app.run(debug=True, port=5000)