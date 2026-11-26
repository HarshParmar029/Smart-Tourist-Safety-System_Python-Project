import base64
import html
import io
import json
import math
import os
import smtplib
import ssl
import urllib.request
from datetime import datetime, timezone
from email.message import EmailMessage
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import (
    Image as RLImage,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

BASE_DIR = Path(__file__).parent
ASSETS_DIR = BASE_DIR / "assets"
PDF_DIR = BASE_DIR / "generated_pdfs"
ASSETS_DIR.mkdir(parents=True, exist_ok=True)
PDF_DIR.mkdir(parents=True, exist_ok=True)

SIGNATURE_PATH = ASSETS_DIR / "signature.png"
STAMP_PATH = ASSETS_DIR / "official_stamp.png"


def _load_font(size: int, bold: bool = False):
    candidates = (
        ["C:/Windows/Fonts/georgiab.ttf", "C:/Windows/Fonts/arialbd.ttf"]
        if bold
        else ["C:/Windows/Fonts/georgiai.ttf", "C:/Windows/Fonts/segoepr.ttf", "C:/Windows/Fonts/arial.ttf"]
    )
    for path in candidates:
        if os.path.exists(path):
            try:
                return ImageFont.truetype(path, size)
            except Exception:
                pass
    return ImageFont.load_default()


def ensure_signature_and_stamp() -> tuple[Path, Path]:
    """
    Ensures Harsh Parmar's digital signature and circular authority stamp exist.
    If the user places their own scanned PNG at backend/assets/signature.png, it is preserved.
    """
    if not SIGNATURE_PATH.exists():
        img = Image.new("RGBA", (460, 140), (255, 255, 255, 0))
        draw = ImageDraw.Draw(img)
        font_sig = _load_font(44, bold=False)
        font_sub = _load_font(15, bold=True)
        ink = (12, 36, 78, 255)
        draw.text((24, 18), "Harsh Parmar", fill=ink, font=font_sig)
        draw.arc([20, 66, 360, 96], start=190, end=350, fill=(0, 130, 135, 255), width=3)
        draw.line([(28, 92), (390, 88)], fill=ink, width=2)
        draw.text((26, 102), "DEMO SIGNATURE • PWP", fill=(51, 65, 85, 255), font=font_sub)
        img.save(SIGNATURE_PATH, "PNG")

    owner_phone = os.environ.get("OWNER_PHONE", "Not configured")
    size = 440
    cx = cy = size // 2
    stamp = Image.new("RGBA", (size, size), (255, 255, 255, 0))
    draw = ImageDraw.Draw(stamp)
    navy = (15, 44, 89, 235)
    teal = (0, 118, 122, 235)

    draw.ellipse([14, 14, size - 14, size - 14], outline=navy, width=6)
    draw.ellipse([26, 26, size - 26, size - 26], outline=teal, width=2)
    draw.ellipse([96, 96, size - 96, size - 96], outline=navy, width=3)

    ring_font = _load_font(18, bold=True)
    top_text = "PWP DEMO • HARSH PARMAR • ICT SEM 3 •"
    radius = 160
    start_angle = -168
    step = 336 / max(len(top_text), 1)
    for idx, ch in enumerate(top_text):
        angle_deg = start_angle + idx * step
        rad = math.radians(angle_deg)
        x = cx + radius * math.cos(rad)
        y = cy + radius * math.sin(rad)
        ch_img = Image.new("RGBA", (36, 36), (255, 255, 255, 0))
        ch_draw = ImageDraw.Draw(ch_img)
        ch_draw.text((8, 6), ch, fill=navy, font=ring_font)
        rotated = ch_img.rotate(-(angle_deg + 90), resample=Image.Resampling.BICUBIC, expand=True)
        stamp.alpha_composite(rotated, (int(x - rotated.width / 2), int(y - rotated.height / 2)))

    draw.line([(106, cy - 34), (size - 106, cy - 34)], fill=teal, width=2)
    draw.line([(106, cy + 38), (size - 106, cy + 38)], fill=teal, width=2)

    f_title = _load_font(20, bold=True)
    f_mid = _load_font(16, bold=True)
    f_small = _load_font(14, bold=True)

    def _center_text(y_pos: int, txt: str, fnt, col):
        bbox = draw.textbbox((0, 0), txt, font=fnt)
        w = bbox[2] - bbox[0]
        draw.text((cx - w // 2, y_pos), txt, fill=col, font=fnt)

    _center_text(cy - 68, "VERIFIED", f_mid, teal)
    _center_text(cy - 24, "PWP DEMO", f_title, navy)
    _center_text(cy + 4, "NOT GOVERNMENT ID", f_small, navy)
    _center_text(cy + 46, owner_phone, f_small, teal)

    stamp.save(STAMP_PATH, "PNG")
    return SIGNATURE_PATH, STAMP_PATH


def generate_rules_content(tourist: dict) -> tuple[list[dict], str]:
    """
    Generates 6 personalized paragraphs of Rules & Regulations for the verified applicant.
    Uses Claude only for generic rule wording; personal applicant data stays local.
    """
    name = tourist.get("name", "Verified Tourist")
    phone = tourist.get("phone", "-")
    email = tourist.get("email", "-")
    nationality = tourist.get("nationality", "India")
    id_type = (tourist.get("id_type") or "ID").upper()
    id_masked = tourist.get("id_masked") or "****"
    itinerary = tourist.get("itinerary") or "Approved Regional Circuit"
    accommodation = tourist.get("accommodation") or "Registered Stay"
    trip_start = str(tourist.get("trip_start", ""))[:10]
    trip_end = str(tourist.get("trip_end", ""))[:10]

    api_key = os.environ.get("ANTHROPIC_API_KEY")
    if api_key:
        try:
            prompt = (
                "Write exactly six concise, plain-language rules for a tourist-safety software prototype in India. "
                "Cover trip-date ID validity, geofence cautions, SOS use, location consent and privacy, "
                "emergency escalation, and responsible tourism. Do not invent legal authority or claim this is "
                "a government-issued document. Return only a JSON array of six objects with title and body."
            )
            req_body = json.dumps({
                "model": "claude-sonnet-4-20250514",
                "max_tokens": 1100,
                "messages": [{"role": "user", "content": prompt}],
            }).encode("utf-8")
            req = urllib.request.Request(
                "https://api.anthropic.com/v1/messages",
                data=req_body,
                headers={
                    "x-api-key": api_key,
                    "anthropic-version": "2023-06-01",
                    "content-type": "application/json",
                },
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=12) as resp:
                raw = json.loads(resp.read().decode("utf-8"))
                text = raw["content"][0]["text"].strip()
                if text.startswith("```"):
                    text = text.strip("`").replace("json", "", 1).strip()
                parsed = json.loads(text)
                if isinstance(parsed, list) and len(parsed) == 6 and all(
                    isinstance(item, dict) and isinstance(item.get("title"), str) and isinstance(item.get("body"), str)
                    for item in parsed
                ):
                    return parsed[:6], "AI-Assisted (Claude API)"
        except Exception as exc:
            print(f"[rules-pdf] Claude API unavailable ({exc}), using built-in policy engine.")

    paragraphs = [
        {
            "title": "1. Scope & Time-Bound Validity of Tourist Digital ID",
            "body": (
                f"This PWP prototype Application of Rules and Regulations is prepared for {name} (Registered Mobile: {phone}, "
                f"Verified Email: {email}, Nationality: {nationality}, {id_type}: {id_masked}). Your cryptographic "
                f"Tourist Digital ID is strictly valid from {trip_start} through {trip_end} for your declared itinerary "
                f"({itinerary}) and registered accommodation ({accommodation}). Upon trip expiration or early cancellation, "
                f"active telemetry tracking automatically terminates."
            ),
        },
        {
            "title": "2. Geo-Fencing Zone Adherence & Boundary Alerts",
            "body": (
                "The prototype can compare a submitted GPS ping with configured circular risk zones and return a zone result. "
                "Tourists should follow local authority guidance and avoid restricted areas. This software demo does not "
                "guarantee that a warning will be delivered or that a response unit will be dispatched."
            ),
        },
        {
            "title": "3. Mandatory SOS Protocol & Unattended Phone Protection",
            "body": (
                "Use the SOS feature for genuine emergencies and contact local emergency services when needed. The current "
                "prototype records SOS requests for its demo workflow; it does not provide a guaranteed dispatch service or "
                "automatically detect a lost or powered-off phone."
            ),
        },
        {
            "title": "4. Telemetry Consent, Data Minimization & Privacy Guarantee",
            "body": (
                "Location pings and anomaly checks are intended for the active trip workflow. Government ID values are "
                "validated at registration and stored as a masked value plus a keyed digest for duplicate detection. "
                "Do not submit location data unless you consent to the prototype's tracking workflow."
            ),
        },
        {
            "title": "5. Checkpoint Verification & Local Law Compliance",
            "body": (
                "The QR represents a signed prototype Digital ID token and can be checked by the demo verification endpoint. "
                "It is not a government-issued credential and should not be used in place of official travel documents."
            ),
        },
        {
            "title": "6. Applicant Declaration & Prototype Scope",
            "body": (
                f"By completing dual OTP verification on both {phone} and {email}, {name} affirms that all submitted travel "
                f"and emergency contact records are accurate and agrees to abide by regional safety advisories. Prepared for "
                f"PWP — Programming With Python by Harsh Parmar, ICT Semester 3, Marwadi University."
            ),
        },
    ]
    return paragraphs, "Template (built-in rules)"


def build_application_pdf(tourist: dict, qr_base64: str) -> Path:
    """Builds and saves the signed-and-stamped PWP prototype report."""
    sig_path, stamp_path = ensure_signature_and_stamp()
    paragraphs, gen_mode = generate_rules_content(tourist)

    tourist_id = tourist["id"]
    ref_no = f"TSM-2026-{tourist_id[:8].upper()}"
    pdf_path = PDF_DIR / f"{ref_no}.pdf"

    doc = SimpleDocTemplate(
        str(pdf_path),
        pagesize=A4,
        leftMargin=16 * mm,
        rightMargin=16 * mm,
        topMargin=14 * mm,
        bottomMargin=14 * mm,
    )

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "DocTitle",
        parent=styles["Heading1"],
        fontName="Helvetica-Bold",
        fontSize=15,
        textColor=colors.HexColor("#06142e"),
        spaceAfter=2,
    )
    sub_style = ParagraphStyle(
        "DocSub",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=8.5,
        textColor=colors.HexColor("#0f766e"),
        spaceAfter=8,
    )
    sec_style = ParagraphStyle(
        "SecHead",
        parent=styles["Heading3"],
        fontName="Helvetica-Bold",
        fontSize=10,
        textColor=colors.HexColor("#0f2c59"),
        spaceBefore=7,
        spaceAfter=2,
    )
    body_style = ParagraphStyle(
        "BodyCopy",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=8.7,
        leading=12.2,
        textColor=colors.HexColor("#1e293b"),
        spaceAfter=4,
    )
    meta_style = ParagraphStyle(
        "Meta",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=8,
        leading=10.5,
        textColor=colors.HexColor("#334155"),
    )

    story = []
    now_str = datetime.now(timezone.utc).strftime("%d %b %Y, %H:%M UTC")
    owner_phone = os.environ.get("OWNER_PHONE", "Not configured")
    owner_email = os.environ.get("OWNER_EMAIL", "Not configured")

    story.append(Paragraph("TOURIST SAFETY MONITORING &amp; INCIDENT RESPONSE SYSTEM", title_style))
    story.append(
        Paragraph(
            f"PWP PROTOTYPE • NOT GOVERNMENT-ISSUED &bull; REF: <b>{ref_no}</b> &bull; ISSUED: {now_str} &bull; STATUS: <b>DUAL OTP VERIFIED</b>",
            sub_style,
        )
    )

    profile_data = [
        [
            Paragraph(f"<b>Applicant Full Name:</b><br/>{html.escape(str(tourist.get('name', '-')))}", meta_style),
            Paragraph(f"<b>Verified Mobile Number:</b><br/>{html.escape(str(tourist.get('phone', '-')))} (OTP Verified)", meta_style),
        ],
        [
            Paragraph(f"<b>Verified Email ID:</b><br/>{html.escape(str(tourist.get('email', '-')))} (OTP Verified)", meta_style),
            Paragraph(
                f"<b>Nationality &amp; Masked ID:</b><br/>{html.escape(str(tourist.get('nationality', '-')))} &bull; "
                f"{html.escape(str(tourist.get('id_type') or '').upper())} ({html.escape(str(tourist.get('id_masked') or '****'))})",
                meta_style,
            ),
        ],
        [
            Paragraph(
                f"<b>Trip Validity Dates:</b><br/>{html.escape(str(tourist.get('trip_start', ''))[:10])} to {html.escape(str(tourist.get('trip_end', ''))[:10])}",
                meta_style,
            ),
            Paragraph(
                f"<b>Emergency Contact:</b><br/>{html.escape(str(tourist.get('emergency_contact_name') or '-'))} ({html.escape(str(tourist.get('emergency_contact_phone') or '-'))})",
                meta_style,
            ),
        ],
        [
            Paragraph(f"<b>Planned Itinerary:</b><br/>{html.escape(str(tourist.get('itinerary') or '-'))}", meta_style),
            Paragraph(f"<b>Accommodation:</b><br/>{html.escape(str(tourist.get('accommodation') or '-'))}", meta_style),
        ],
    ]

    profile_tbl = Table(profile_data, colWidths=[89 * mm, 89 * mm])
    profile_tbl.setStyle(
        TableStyle([
            ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#f1f5f9")),
            ("BOX", (0, 0), (-1, -1), 0.8, colors.HexColor("#0f2c59")),
            ("INNERGRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#cbd5e1")),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("LEFTPADDING", (0, 0), (-1, -1), 7),
            ("RIGHTPADDING", (0, 0), (-1, -1), 7),
            ("TOPPADDING", (0, 0), (-1, -1), 5),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ])
    )
    story.append(profile_tbl)
    story.append(Spacer(1, 6))

    for item in paragraphs:
        story.append(Paragraph(html.escape(item["title"]), sec_style))
        story.append(Paragraph(html.escape(item["body"]), body_style))

    story.append(Spacer(1, 8))

    qr_bytes = base64.b64decode(qr_base64)
    qr_img = RLImage(io.BytesIO(qr_bytes), width=26 * mm, height=26 * mm)
    stamp_img = RLImage(str(stamp_path), width=30 * mm, height=30 * mm)
    sig_img = RLImage(str(sig_path), width=46 * mm, height=15 * mm)

    sign_block = [
        sig_img,
        Paragraph(
            f"<b>Harsh Parmar</b><br/>ICT Semester 3, Marwadi University<br/>"
            f"Subject: <b>PWP — Programming With Python</b><br/>Contact: {html.escape(owner_phone)}",
            meta_style,
        ),
    ]

    qr_block = [
        qr_img,
        Paragraph("<b>Scan to Verify ID</b>", meta_style),
    ]

    footer_tbl = Table(
        [[qr_block, stamp_img, sign_block]],
        colWidths=[54 * mm, 54 * mm, 70 * mm],
    )
    footer_tbl.setStyle(
        TableStyle([
            ("BOX", (0, 0), (-1, -1), 0.7, colors.HexColor("#94a3b8")),
            ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#f8fafc")),
            ("ALIGN", (0, 0), (-1, -1), "CENTER"),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("TOPPADDING", (0, 0), (-1, -1), 6),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
        ])
    )
    story.append(footer_tbl)
    story.append(Spacer(1, 5))

    story.append(
        Paragraph(
            f"<i>Document Mode: {html.escape(gen_mode)} &bull; PWP — Programming With Python. Built by Harsh Parmar, "
            f"ICT Semester 3, Marwadi University ({html.escape(owner_email)} | {html.escape(owner_phone)}). "
            "Prototype document; not a government-issued ID.</i>",
            meta_style,
        )
    )

    doc.build(story)
    return pdf_path


def email_application_pdf(to_email: str, applicant_name: str, ref_no: str, pdf_path: Path) -> str:
    """Sends the signed Application of Rules & Regulations PDF to the verified email if SMTP is configured."""
    sender = os.environ.get("SMTP_EMAIL")
    app_pw = os.environ.get("SMTP_APP_PASSWORD")
    if not (sender and app_pw and to_email):
        print(f"[PDF-EMAIL-DEV] PDF ready at {pdf_path} for {to_email} (SMTP not configured, download available on screen).")
        return "dev_mode"

    try:
        msg = EmailMessage()
        msg["Subject"] = f"Verified Tourist Digital ID & Rules Report ({ref_no}) — PWP"
        msg["From"] = f"Tourist Safety PWP Demo <{sender}>"
        msg["To"] = to_email
        msg.set_content(
            f"Dear {applicant_name},\n\n"
            f"Your Phone and Email have been verified and your Tourist Digital ID ({ref_no}) is now active.\n"
            f"Please find attached your signed and stamped 'Application of Rules and Regulations' PDF.\n\n"
            f"— PWP: Programming With Python | Built by Harsh Parmar, ICT Semester 3, Marwadi University"
        )
        msg.add_attachment(
            pdf_path.read_bytes(),
            maintype="application",
            subtype="pdf",
            filename=pdf_path.name,
        )
        ctx = ssl.create_default_context()
        with smtplib.SMTP_SSL("smtp.gmail.com", 465, context=ctx, timeout=15) as server:
            server.login(sender, app_pw)
            server.send_message(msg)
        return "sent"
    except Exception as exc:
        print(f"[PDF-EMAIL-FALLBACK] Could not send PDF email ({exc})")
        return "dev_fallback"


def get_assets_base64() -> dict:
    sig_path, stamp_path = ensure_signature_and_stamp()
    return {
        "signature_base64": base64.b64encode(sig_path.read_bytes()).decode("ascii"),
        "stamp_base64": base64.b64encode(stamp_path.read_bytes()).decode("ascii"),
    }