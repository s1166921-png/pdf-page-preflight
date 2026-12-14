from pathlib import Path
from reportlab.lib import colors
from reportlab.pdfgen import canvas
from reportlab.platypus import Table,TableStyle

here=Path(__file__).parent
path=here/"fictional-net-zero-continuation.pdf"
c=canvas.Canvas(str(path), pagesize=(430,470), invariant=1)
c.setTitle("Fictional net-zero continuation")
pages=[[("Platform fee","+40.00"),("Fee reversal","-40.00"),("Advertising","+100.00")],
       [("Platform fee","+40.00"),("Fee reversal","-40.00"),("Handling","+5.00")]]
for idx, rows in enumerate(pages):
    if idx==0:
        c.setFont("Helvetica-Bold",16)
        c.drawString(40,403,"Fictional warehouse statement")
    table=Table([["Description","USD"],*rows],colWidths=[240,110],rowHeights=[26]*4)
    table.setStyle(TableStyle([
        ("FONTNAME",(0,0),(-1,0),"Helvetica-Bold"),
        ("FONTSIZE",(0,0),(-1,-1),13),
        ("GRID",(0,0),(-1,-1),0.9,colors.HexColor("#1D2532")),
        ("BACKGROUND",(0,0),(-1,0),colors.HexColor("#ECDCC1")),
        ("VALIGN",(0,0),(-1,-1),"MIDDLE"),
        ("ALIGN",(1,1),(1,-1),"RIGHT"),
        ("RIGHTPADDING",(1,0),(1,-1),16)
    ]))
    table.wrapOn(c,350,104)
    table.drawOn(c,40,65 if idx==0 else 315)
    c.showPage()
c.save()
