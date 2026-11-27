"""Certificate PDF + QR generation (ReportLab)."""
import io
import qrcode
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.colors import HexColor
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen import canvas

INK, BRASS, PAPER = HexColor("#1F2A44"), HexColor("#B8862F"), HexColor("#FFFDF7")
COLLEGE = "Vidyavardhaka College of Engineering, Mysuru"
DEPT = "Department of Master of Computer Applications (MCA)"


def _qr(url):
    img = qrcode.make(url)
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    buf.seek(0)
    return ImageReader(buf)


def make_pdf(cert, event, verify_url):
    buf = io.BytesIO()
    w, h = landscape(A4)
    c = canvas.Canvas(buf, pagesize=(w, h))
    c.setFillColor(PAPER); c.rect(0, 0, w, h, fill=1, stroke=0)
    c.setStrokeColor(INK); c.setLineWidth(4); c.rect(24, 24, w - 48, h - 48)
    c.setStrokeColor(BRASS); c.setLineWidth(1.2); c.rect(34, 34, w - 68, h - 68)

    c.setFillColor(INK); c.setFont("Times-Bold", 22)
    c.drawCentredString(w / 2, h - 90, COLLEGE)
    c.setFont("Times-Roman", 14); c.drawCentredString(w / 2, h - 112, DEPT)
    c.setFillColor(BRASS); c.setFont("Times-BoldItalic", 38)
    c.drawCentredString(w / 2, h - 170, "Certificate of " + cert["kind"].title())

    c.setFillColor(INK); c.setFont("Times-Roman", 15)
    c.drawCentredString(w / 2, h - 215, "This is to certify that")
    c.setFont("Times-Bold", 32); c.drawCentredString(w / 2, h - 258, cert["name"])
    c.setStrokeColor(BRASS); c.line(w / 2 - 170, h - 266, w / 2 + 170, h - 266)
    c.setFont("Times-Roman", 13)
    c.drawCentredString(w / 2, h - 290, f"USN: {cert['usn']}")

    c.setFont("Times-Roman", 15)
    verb = {"participation": "participated in", "winner": "secured a winning position in",
            "organizer": "served as an organizer of", "volunteer": "volunteered at"}
    line1 = f"has {verb.get(cert['kind'], 'participated in')} {event['title']}"
    line2 = f"held on {event['date']} at {event.get('venue', 'VVCE, Mysuru')}."
    c.drawCentredString(w / 2, h - 325, line1)
    c.drawCentredString(w / 2, h - 347, line2)
    if cert.get("role"):
        c.setFont("Times-Italic", 14); c.drawCentredString(w / 2, h - 372, cert["role"])

    c.setFont("Times-Roman", 12); c.setFillColor(INK)
    for x, label in ((130, "Event Coordinator"), (w / 2, "Head of Department, MCA"), (w - 130, "Principal")):
        c.line(x - 70, 95, x + 70, 95); c.drawCentredString(x, 80, label)

    c.drawImage(_qr(verify_url), 40, 40, 60, 60)
    c.setFont("Helvetica", 7); c.drawString(104, 48, f"ID: {cert['cert_id']}")
    c.setFont("Helvetica", 7); c.drawString(104, 58, "Scan to verify")
    c.showPage(); c.save()
    return buf.getvalue()
