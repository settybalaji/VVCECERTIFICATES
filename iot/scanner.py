"""IoT attendance scanner for Raspberry Pi / ESP32-class gateway.
A QR / RFID / barcode reader (USB HID) types the USN + Enter. Each scan is sent to the cloud API.
Only people marked present can later be issued certificates.

  pip install requests
  API=https://your-app.onrender.com EVENT_ID=... DEVICE_KEY=... python scanner.py
Run with SIMULATE=1 to test without hardware (reads USNs from keyboard).
"""
import os, time, requests

API = os.getenv("API", "http://localhost:5000")
EVENT_ID = os.getenv("EVENT_ID", "")
DEVICE_KEY = os.getenv("DEVICE_KEY", "change-me")
DEVICE_ID = os.getenv("DEVICE_ID", "gate-1")


def beep(ok):
    try:  # Raspberry Pi buzzer on GPIO 17 (optional)
        from gpiozero import Buzzer
        b = Buzzer(17); b.on(); time.sleep(0.1 if ok else 0.6); b.off()
    except Exception:
        print("\a", end="")


def send(usn):
    try:
        r = requests.post(f"{API}/api/attendance", timeout=8, json={
            "event_id": EVENT_ID, "usn": usn, "device_key": DEVICE_KEY, "device_id": DEVICE_ID})
        print(usn, "->", r.json().get("status", r.text))
        beep(r.ok)
    except requests.RequestException as e:
        print("Network issue, retry later:", e)


if __name__ == "__main__":
    print("Ready. Scan a student ID (Ctrl+C to stop).")
    while True:
        code = input().strip()
        if code:
            send(code)
