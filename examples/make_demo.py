"""Generate an entirely fictional sample PDF. Requires reportlab and Pillow."""
from pathlib import Path
import sys

from PIL import Image, ImageDraw
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen.canvas import Canvas


def make_demo(path):
    scan = Image.new("RGB", (360, 480), "white")
    draw = ImageDraw.Draw(scan)
    draw.rectangle((22, 22, 338, 145), outline="black", width=3)
    draw.text((34, 48), "FICTIONAL RECEIPT\nDemo unit  |  EUR 12.34", fill="black")
    image = ImageReader(scan)
    pdf = Canvas(str(path), pagesize=(360, 480), invariant=1)
    pdf.drawString(34, 420, "Fictional statement: digitally generated text")
    pdf.drawImage(image, 280, 396, 36, 48)
    pdf.showPage()
    pdf.drawImage(image, 0, 0, 360, 480)
    pdf.showPage()
    pdf.drawImage(image, 0, 28, 360, 450)
    pdf.drawString(34, 12, "Fictional searchable footer, not a transaction")
    pdf.showPage()
    pdf.showPage()
    pdf.save()


if __name__ == "__main__":
    make_demo(Path(sys.argv[1] if len(sys.argv) > 1 else "demo.pdf"))
