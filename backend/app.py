"""VVCE MCA E-Certificate API (Flask + MongoDB)."""
import csv, io, os, secrets, zipfile
from datetime import datetime
from bson import ObjectId
from flask import Flask, jsonify, request, send_file, send_from_directory, abort
from flask_cors import CORS

from db import events, certificates, attendance
from certgen import make_pdf

BASE_URL = os.getenv("BASE_URL", "http://localhost:5000")
FRONTEND = os.path.join(os.path.dirname(__file__), "..", "frontend")
app = Flask(__name__, static_folder=None)
CORS(app)


def clean(doc):
    doc = dict(doc)
    doc["_id"] = str(doc["_id"])
    return doc


def new_cert_id():
    return f"VVCE-MCA-{datetime.now().year}-{secrets.token_hex(3).upper()}"


def issue(event, name, usn, kind="participation", role=""):
    usn = usn.strip().upper()
    existing = certificates.find_one({"event_id": str(event["_id"]), "usn": usn, "kind": kind})
    if existing:
        return existing
    cert = {"cert_id": new_cert_id(), "event_id": str(event["_id"]), "name": name.strip().title(),
            "usn": usn, "kind": kind, "role": role.strip(), "issued_at": datetime.utcnow().isoformat()}
    certificates.insert_one(cert)
    return cert


def pdf_for(cert):
    event = events.find_one({"_id": ObjectId(cert["event_id"])})
    return make_pdf(cert, event, f"{BASE_URL}/verify.html?id={cert['cert_id']}")


# ---------- events ----------
@app.post("/api/events")
def create_event():
    d = request.get_json(force=True)
    for k in ("title", "date"):
        if not d.get(k):
            return jsonify(error=f"'{k}' is required"), 400
    res = events.insert_one({"title": d["title"], "date": d["date"],
                             "venue": d.get("venue", "VVCE, Mysuru"), "created_at": datetime.utcnow().isoformat()})
    return jsonify(id=str(res.inserted_id)), 201


@app.get("/api/events")
def list_events():
    return jsonify([clean(e) for e in events.find()])


# ---------- certificates ----------
@app.post("/api/certificates")
def create_certificate():
    d = request.get_json(force=True)
    event = events.find_one({"_id": ObjectId(d["event_id"])})
    if not event:
        return jsonify(error="Event not found"), 404
    if not d.get("name") or not d.get("usn"):
        return jsonify(error="Name and USN are required"), 400
    cert = issue(event, d["name"], d["usn"], d.get("kind", "participation"), d.get("role", ""))
    return jsonify(clean(cert)), 201


@app.post("/api/events/<event_id>/bulk")
def bulk(event_id):
    """Upload CSV (name,usn,kind,role). Returns a ZIP of PDFs."""
    event = events.find_one({"_id": ObjectId(event_id)})
    if not event:
        return jsonify(error="Event not found"), 404
    f = request.files.get("file")
    if not f:
        return jsonify(error="Attach a CSV as 'file'"), 400
    rows = csv.DictReader(io.StringIO(f.read().decode("utf-8-sig")))
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        manifest = io.StringIO(); mw = csv.writer(manifest)
        mw.writerow(["cert_id", "name", "usn", "kind"])
        for r in rows:
            if not r.get("name") or not r.get("usn"):
                continue
            cert = issue(event, r["name"], r["usn"], (r.get("kind") or "participation").lower(), r.get("role") or "")
            z.writestr(f"{cert['usn']}_{cert['cert_id']}.pdf", pdf_for(cert))
            mw.writerow([cert["cert_id"], cert["name"], cert["usn"], cert["kind"]])
        z.writestr("manifest.csv", manifest.getvalue())
    buf.seek(0)
    return send_file(buf, mimetype="application/zip", as_attachment=True, download_name="certificates.zip")


@app.get("/api/events/<event_id>/zip")
def event_zip(event_id):
    """ZIP of every certificate already issued for an event."""
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        for cert in certificates.find({"event_id": event_id}):
            z.writestr(f"{cert['usn']}_{cert['cert_id']}.pdf", pdf_for(cert))
    buf.seek(0)
    return send_file(buf, mimetype="application/zip", as_attachment=True, download_name="event_certificates.zip")


@app.get("/api/certificates/<cert_id>/pdf")
def cert_pdf(cert_id):
    cert = certificates.find_one({"cert_id": cert_id})
    if not cert:
        abort(404)
    return send_file(io.BytesIO(pdf_for(cert)), mimetype="application/pdf", download_name=f"{cert_id}.pdf")


@app.get("/api/verify/<cert_id>")
def verify(cert_id):
    cert = certificates.find_one({"cert_id": cert_id})
    if not cert:
        return jsonify(valid=False), 404
    event = events.find_one({"_id": ObjectId(cert["event_id"])})
    return jsonify(valid=True, name=cert["name"], usn=cert["usn"], kind=cert["kind"],
                   event=event["title"], date=event["date"], issued_at=cert["issued_at"])


# ---------- IoT attendance (QR/RFID scanner at the venue) ----------
@app.post("/api/attendance")
def mark_attendance():
    d = request.get_json(force=True)
    if d.get("device_key") != os.getenv("DEVICE_KEY", "change-me"):
        return jsonify(error="Unauthorized device"), 401
    usn = d["usn"].strip().upper()
    if attendance.find_one({"event_id": d["event_id"], "usn": usn}):
        return jsonify(status="already-marked")
    attendance.insert_one({"event_id": d["event_id"], "usn": usn, "device": d.get("device_id", "unknown"),
                           "at": datetime.utcnow().isoformat()})
    return jsonify(status="marked"), 201


@app.post("/api/events/<event_id>/issue-to-attendees")
def issue_to_attendees(event_id):
    """Issue certificates to everyone the IoT scanner marked present. Body: {"names": {"1VV24MC001": "Name"}}"""
    event = events.find_one({"_id": ObjectId(event_id)})
    names = (request.get_json(silent=True) or {}).get("names", {})
    out = []
    for a in attendance.find({"event_id": event_id}):
        cert = issue(event, names.get(a["usn"], a["usn"]), a["usn"])
        out.append(cert["cert_id"])
    return jsonify(issued=out)


# ---------- frontend ----------
@app.get("/")
def home():
    return send_from_directory(FRONTEND, "index.html")


@app.get("/<path:p>")
def static_files(p):
    return send_from_directory(FRONTEND, p)


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.getenv("PORT", 5000)), debug=True)
