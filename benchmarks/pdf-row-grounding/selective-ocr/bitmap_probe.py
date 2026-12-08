# Original synthetic research fixture. See the repository LICENSE.
"""Private synthetic falsification probe, not a production OCR router."""
import io, json, re, hashlib, subprocess, time
from pathlib import Path

import fitz
from PIL import Image, ImageFont, ImageDraw, ImageOps
from reportlab.pdfgen import canvas
from reportlab.lib.utils import ImageReader

W,H=612,792
HEADER=(36,55,106,75)
SLOTS=((442,220,512,240),(442,280,512,300))
ROW_Y=(235,295)
AMOUNT=re.compile(r'[+-][0-9]+\.[0-9]{2}')
FORM='SYNTH-ROI-FORM-V1'
FONT=__import__("os").environ.get("DEJAVU_MONO_FONT", "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf")
def bitmap(text, color):
    im=Image.new("RGB",(280,80),"white")
    ImageDraw.Draw(im).text((14,39),text,font=ImageFont.truetype(FONT,54),fill=color,anchor="lm")
    fh=io.BytesIO(); im.save(fh,format="PNG"); fh.seek(0)
    return ImageReader(fh)
def pdf(name):
    c=canvas.Canvas(name+'.pdf',pagesize=(W,H),invariant=1)
    def txt(x,y,s,font='Helvetica',size=12):
        c.setFont(font,size); c.drawString(x,H-y,s)
    def img(box,string,color):
        x,y,x1,y1=box
        c.drawImage(bitmap(string,color),x,H-y1,x1-x,y1-y)
    txt(42,96,FORM if name!='unknown' else 'UNREGISTERED FORM')
    txt(42,130,'FICTITIOUS STATEMENT     USD',size=19)
    txt(42,199,'Reference'); txt(160,199,'Description'); txt(444,199,'Amount')
    for y,ref,label,value in zip(ROW_Y,('R41','R52'),('Storage rebate','Shipment fee'),('+1250.00','-450.00')):
        txt(42,y,ref); txt(160,y,label)
        c.setStrokeColorRGB(.8,.8,.8)
        c.line(40,H-y-9,545,H-y-9)
        if ref=='R41' and name=='missing':
            img(SLOTS[0],value,'black')
        elif ref=="R41" and name=="covered":
            txt(445,y,'-1250.00','Courier',11)
            img(SLOTS[0],value,"black")
        elif ref=='R41' and name=='blank':
            pass
        else: txt(445,y,value,'Courier',11)
    if name in ('logo','unknown'): img(HEADER,'FICT','#184278')
    txt(42,746,'Specimen only. No real organization or account.')
    c.save()
def run(cmd):
    return subprocess.check_output(cmd,text=True)
def inspect(name):
    started=time.perf_counter()
    with fitz.open(name+'.pdf') as d:
        p=d[0]
        # All rectangles are top-left points; fixed unrotated full-page form.
        fmt=(tuple(p.rect)==(0,0,W,H) and p.rotation==0 and not p.get_xobjects()
             and len(p.get_text('blocks',clip=fitz.Rect(38,80,255,105)))==1
             and p.get_text(clip=fitz.Rect(38,80,255,105)).strip()==FORM)
        images=[tuple(im['bbox']) for im in p.get_image_info()]
        native=[p.get_text(clip=fitz.Rect(slot)).strip() for slot in SLOTS]
        rows=[p.get_text(clip=fitz.Rect(38,y-16,95,y+4)).strip() for y in ROW_Y]
        raw_poppler=run(['pdftotext','-layout',name+'.pdf','-'])
        Path(name+'.txt').write_text(raw_poppler)
    if not fmt or rows!=['R41','R52']:
        route='scope_review'
    elif any(fitz.Rect(i).intersects(fitz.Rect(s)) for i in images for s in SLOTS) or not all(AMOUNT.fullmatch(x) for x in native):
        route='ocr_candidate'
    else:
        route='native_candidate'
    native_seconds=time.perf_counter()-started
    # Render every page for independent cross-check; router never sees this or the oracle.
    run(['pdftoppm','-r','288','-png','-singlefile',name+'.pdf',name])
    image=Image.open(name+'.png')
    assert image.size==(W*4,H*4)
    ocr=[]; ocr_seconds=None
    if route=='ocr_candidate':
        start=time.perf_counter()
        for i,s in enumerate(SLOTS):
            crop=str(Path(f'{name}-slot{i}.png'))
            ImageOps.expand(image.crop(tuple(4*x for x in s)),border=25,fill='white').save(crop)
            ocr.append(run(['tesseract',crop,'stdout','--psm','7','-l','eng','-c','tessedit_char_whitelist=+-0123456789.']).strip())
        ocr_seconds=round(time.perf_counter()-start,4)
    return dict(name=name,route=route,rows=rows,native=native,ocr=ocr,images=images,area_percent=sum((x1-x)*(y1-y) for x,y,x1,y1 in images)/(W*H)*100,native_seconds=round(native_seconds,4),ocr_seconds=ocr_seconds,sha256=hashlib.sha256(Path(name+'.pdf').read_bytes()).hexdigest())
names=('logo','missing','covered','blank','unknown')
for n in names: pdf(n)
results={n:inspect(n) for n in names}
Path('results.json').write_text(json.dumps(results,indent=2)+"\n")
print(json.dumps(results,indent=2))
# Run independently stated outcomes against the saved observations.
assert results['logo']['area_percent']==results['missing']['area_percent']==results['covered']['area_percent']
assert [results[n]['route'] for n in names]==['native_candidate','ocr_candidate','ocr_candidate','ocr_candidate','scope_review']
assert results['logo']['native']==['+1250.00','-450.00']
assert results['missing']['native']==['','-450.00']
assert results['covered']['native']==['-1250.00','-450.00']
assert results['missing']['ocr']==results['covered']['ocr']==['+1250.00','-450.00']
assert results['blank']['ocr']==['','-450.00']
assert Image.open('missing.png').tobytes()==Image.open('covered.png').tobytes()
print('PASS: 8 observations; missing and covered are visually identical.')
matched = [results[n] for n in ('logo', 'missing', 'covered')]
assert [r['area_percent'] >= 0.5 for r in matched] == [False, False, False]
assert [bool(r['images']) for r in matched] == [True, True, True]
print('Matched images: area-only calls 0/3, any-image 3/3, registered slot rule 2/3.')
