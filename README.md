# VVCE MCA E-Certificate System

Generates and verifies e-certificates for Department of MCA events (Hackathon, workshops, seminars) at Vidyavardhaka College of Engineering.

| Layer | Tech |
|---|---|
| Web UI (live preview, forms) | HTML5, CSS3, JavaScript |
| API + PDF + QR generation | Python (Flask, ReportLab) |
| Batch client | Java 11 (`java/BulkClient.java`) |
| Database | MongoDB (local or Atlas) |
| Cloud | Docker, docker-compose, deploy on Render / AWS / Azure |
| IoT | Raspberry Pi / ESP32 gateway + QR/RFID reader marks attendance (`iot/scanner.py`) |

## Run locally (no MongoDB needed for a quick demo)
```
cd backend
pip install -r requirements.txt
USE_MOCK=1 python app.py          # Windows: set USE_MOCK=1 && python app.py
```
Open http://localhost:5000

## Run with MongoDB + Docker
```
docker compose up --build
```

## Flow
1. Create the event (e.g. "MCA Hackathon 2026").
2. Issue one certificate, or upload `sample/participants.csv` to get a ZIP of PDFs.
3. Every PDF has a QR code that opens `/verify.html?id=<cert id>`.
4. IoT option: `iot/scanner.py` marks attendance at the gate, then call `POST /api/events/<id>/issue-to-attendees`.

## Java batch client
```
cd java && javac BulkClient.java
java BulkClient http://localhost:5000 <EVENT_ID> ../sample/participants.csv out.zip
```
Get `<EVENT_ID>` from `GET /api/events`.

## Cloud deploy (summary)
- Create a free MongoDB Atlas cluster, copy the connection string to `MONGO_URI`.
- Push this folder to GitHub, create a Render "Web Service" with Docker, set `MONGO_URI`, `BASE_URL` (your public URL) and `DEVICE_KEY`.

## Before real use
Change `DEVICE_KEY`, add admin login on the issuing endpoints, and replace the signatory labels with real names/signature images.
# VVCECERTIFICATES
