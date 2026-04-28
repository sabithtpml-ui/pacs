import json
from reportlab.lib.pagesizes import letter
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, Image
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib import colors
from reportlab.lib.units import inch
from io import BytesIO
import base64
import os
import logging
from typing import Optional
from minio import Minio
from app.config import settings

logger = logging.getLogger(__name__)

def generate_report_pdf(report_id, patient_name, patient_id, content, sign_type="DIGITAL", signature_data=None):
    buffer = BytesIO()
    doc = SimpleDocTemplate(
        buffer, pagesize=letter,
        rightMargin=40, leftMargin=40,
        topMargin=40, bottomMargin=40
    )

    elements = []
    styles = getSampleStyleSheet()

    # Title
    title_style = ParagraphStyle(
        'TitleStyle',
        parent=styles['Heading1'],
        fontName='Helvetica-Bold',
        fontSize=20,
        textColor=colors.HexColor("#1e3a8a"),
        alignment=1, # Center
        spaceAfter=20
    )
    elements.append(Paragraph("Radiology Report", title_style))

    # Parse content
    try:
        data = json.loads(content)
    except Exception:
        # Fallback if not JSON
        data = {"findings": content}

    # Styles for table
    header_bg = colors.HexColor("#f1f5f9")
    lbl_bg = colors.HexColor("#f8fafc")
    text_color = colors.HexColor("#0f172a")

    # Shared Table Style
    def get_table_style():
        return TableStyle([
            ('BACKGROUND', (0, 0), (-1, -1), lbl_bg),
            ('TEXTCOLOR', (0, 0), (-1, -1), text_color),
            ('FONTNAME', (0, 0), (-1, -1), 'Helvetica'),
            ('FONTSIZE', (0, 0), (-1, -1), 10),
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor("#e2e8f0")),
            ('PADDING', (0, 0), (-1, -1), 6),
        ])

    def add_section_header(title):
        ts = TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), header_bg),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 10),
            ('TEXTCOLOR', (0, 0), (-1, 0), text_color),
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
            ('TOPPADDING', (0, 0), (-1, -1), 6),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor("#e2e8f0")),
        ])
        t = Table([[title]], colWidths=[doc.width])
        t.setStyle(ts)
        elements.append(t)

    # Section 1: Patient Information
    add_section_header("Patient information")
    
    p_style = ParagraphStyle('cell', fontSize=9, fontName='Helvetica-Bold', textColor=text_color)
    v_style = ParagraphStyle('val', fontSize=9, fontName='Helvetica', textColor=text_color)
    
    patient_data = [
        [Paragraph("Name:", p_style), Paragraph(patient_name, v_style), Paragraph("Date of birth:", p_style), Paragraph(data.get('dob', ''), v_style)],
        [Paragraph("Gender:", p_style), Paragraph(data.get('gender', ''), v_style), Paragraph("Medical record number:", p_style), Paragraph(patient_id, v_style)],
        [Paragraph("Referring physician:", p_style), Paragraph(data.get('referring_physician', ''), v_style), Paragraph("Date of study:", p_style), Paragraph(data.get('date_of_study', ''), v_style)],
    ]
    pt_table = Table(patient_data, colWidths=[doc.width*0.2, doc.width*0.3, doc.width*0.25, doc.width*0.25])
    
    ts = get_table_style()
    # Remove top grid to merge with header
    ts.add('LINEABOVE', (0,0), (-1,0), 0, colors.white)
    pt_table.setStyle(ts)
    elements.append(pt_table)

    # Helper for text sections
    def add_text_section(title, text, min_height=40):
        if not text and title != "Findings": return
        if title: add_section_header(title)
        p = Paragraph(text.replace('\n', '<br/>') if text else '', v_style)
        t = Table([[p]], colWidths=[doc.width], rowHeights=[max(min_height, 20)])
        ts = get_table_style()
        ts.add('VALIGN', (0, 0), (-1, -1), 'TOP')
        ts.add('LINEABOVE', (0,0), (-1,0), 0, colors.white)
        t.setStyle(ts)
        elements.append(t)

    add_text_section("Clinical history", data.get('clinical_history', ''), 60)
    add_text_section("Technique", data.get('technique', ''), 60)
    add_text_section("Findings", data.get('findings', ''), 100)
    add_text_section("Impressions", data.get('impressions', ''), 60)
    add_text_section("Recommendations", data.get('recommendations', ''), 60)

    # Footer Section
    # Radiologist's name | Signature
    # License number | Date
    signature_img = ""
    if signature_data:
        try:
            header, encoded = signature_data.split(",", 1)
            img_bytes = base64.b64decode(encoded)
            signature_img = Image(BytesIO(img_bytes), width=100, height=30)
        except:
            pass

    footer_data = [
        [Paragraph("Radiologist's name:", p_style), Paragraph(data.get('radiologist_name', ''), v_style), Paragraph("Signature:", p_style), signature_img or ""],
        [Paragraph("License number:", p_style), Paragraph(data.get('license_number', ''), v_style), Paragraph("Date:", p_style), Paragraph(data.get('date', ''), v_style)],
    ]
    f_table = Table(footer_data, colWidths=[doc.width*0.2, doc.width*0.3, doc.width*0.2, doc.width*0.3])
    f_ts = get_table_style()
    f_table.setStyle(f_ts)
    elements.append(f_table)

    # Other healthcare providers
    add_text_section("Other healthcare providers:", data.get('other_providers', ''), 40)

    doc.build(elements)
    buffer.seek(0)
    return buffer

async def upload_report_pdf(report_id: int, pdf_buffer: BytesIO) -> str:
    client = Minio(
        settings.MINIO_ENDPOINT,
        access_key=settings.MINIO_USER,
        secret_key=settings.MINIO_PASSWORD,
        secure=False
    )
    object_name = f"reports/{report_id}.pdf"
    if not client.bucket_exists("reports"):
        client.make_bucket("reports")
    client.put_object(
        "reports", object_name, pdf_buffer,
        length=pdf_buffer.getbuffer().nbytes,
        content_type="application/pdf"
    )
    return object_name
