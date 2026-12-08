# Original synthetic research fixture. See the repository LICENSE.
from fontTools.pens.basePen import BasePen
from fontTools.ttLib import TTFont
from reportlab.pdfgen import canvas
import subprocess, fitz, json
from PIL import Image, ImageOps
from pathlib import Path
font=TTFont(__import__("os").environ.get("DEJAVU_MONO_FONT", "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"))
glyphs=font.getGlyphSet(); cmap=font.getBestCmap()
class PDFPen(BasePen):
 def __init__(self,path,x,y): super().__init__(glyphs); self.p,self.x,self.y=path,x,y
 def pt(self,p): return self.x+p[0]*20/2048,self.y+p[1]*20/2048
 def _moveTo(self,p): self.p.moveTo(*self.pt(p))
 def _lineTo(self,p): self.p.lineTo(*self.pt(p))
 def _curveToOne(self,p,q,r): self.p.curveTo(*self.pt(p),*self.pt(q),*self.pt(r))
 def _closePath(self): self.p.close()
def outlines(c,text,x,y):
 for ch in text:
  path=c.beginPath(); g=glyphs[cmap[ord(ch)]]; g.draw(PDFPen(path,x,y))
  c.drawPath(path,stroke=0,fill=1); x+=g.width*20/2048
c=canvas.Canvas('outline-font.pdf',pagesize=(540,720),invariant=1)
for i in range(4):
 c.setFont('Helvetica',14)
 for x,y,s in [(65,90,'FICTIONAL V2 / USD'),(75,385,'R41 Service charge'),(75,465,'R52 Refund'),(355,465,'-18.30')]: c.drawString(x,720-y,s)
 if i==0:
  c.line(345,356,465,356); outlines(c,'+92.80',75,107)
  c.setFont('Helvetica',20); c.drawString(355,335,'+72.40')
 else:
  if i==2:
   t=c.beginText(355,335);t.setFont('Helvetica',20);t.setTextRenderMode(3);t.textOut('-72.40');c.drawText(t)
  c.saveState()
  if i==3:
   path=c.beginPath();path.rect(367,322,95,35);c.clipPath(path,stroke=0,fill=0)
  outlines(c,'+72.40',355,335)
  c.restoreState()
 c.showPage()
c.save()
subprocess.run(['pdftoppm','-r','360','-png','outline-font.pdf','font'],check=True)
out=[]
with fitz.open('outline-font.pdf') as doc:
 for i,p in enumerate(doc,1):
  r=fitz.Rect(345,362,465,399)
  png=Image.open(f'font-{i}.png'); assert png.size==(2700,3600)
  name=f'font-crop-{i}.png';ImageOps.expand(png.crop(tuple(int(x*5) for x in r)),25,'white').save(name)
  native=p.get_text(clip=r).strip()
  partial=[w[4] for w in p.get_text('words',textpage=p.get_textpage_ocr(dpi=360,full=False)) if r.contains(fitz.Point(w[0],w[1]))]
  ocr=subprocess.check_output(['tesseract',name,'stdout','--psm','7','-c','tessedit_char_whitelist=+-0123456789.'],text=True).strip()
  out.append(dict(page=i,native=native,partial=partial,crop=ocr,images=len(p.get_image_info()),native_r52=p.get_text(clip=fitz.Rect(345,440,465,482)).strip()))
assert Path('font-2.png').read_bytes()==Path('font-3.png').read_bytes()
assert [x['native'] for x in out]==['+72.40','','-72.40','']
assert [x['crop'] for x in out[1:]]==['+72.40','+72.40','72.40']
assert all(x['images']==0 and x['native_r52']=='-18.30' for x in out)
print(json.dumps(out,ensure_ascii=False));Path('font-results.json').write_text(json.dumps(out,indent=2))
