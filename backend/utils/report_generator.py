from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas

def generate_pdf_report(filepath, title, data_list):
    """
    Creates a PDF report.
    data_list = list of dicts, each dict represents a VM or assessment
    """
    c = canvas.Canvas(filepath, pagesize=A4)
    width, height = A4

    c.setFont("Helvetica-Bold", 18)
    c.drawString(50, height - 50, title)

    c.setFont("Helvetica", 12)
    y = height - 100

    for data in data_list:
        for key, value in data.items():
            c.drawString(50, y, f"{key}: {value}")
            y -= 15
        y -= 10
        if y < 50:
            c.showPage()
            y = height - 50
    c.save()
