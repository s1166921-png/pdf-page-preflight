"""Generate the author-created synthetic PDF fixtures and labels; no input documents."""
import argparse, hashlib, io, json
from fontTools import subset
from fontTools.ttLib import TTFont
from pathlib import Path
import pymupdf as pdf

# format: visible stable ID, English lines, Chinese lines, signed printed amount
layout=[
 ("X10",("Opening balance",),("期初結餘",),"+500.00"),
 ("X20",("Closing adjustments","for this period"),("期末","本期調整"),"-12.70"),
]
separate=[
 ("Y10",("Opening balance",),("期初結餘",),"+500.00"),
 ("Y20",("Closing adjustments",),("期末調整",),"-12.70"),
 ("Y30",("Separate fee",),("獨立費用",),"+7.30"),
]
scan=[
 ("S10",("Returned deposit",),("退還押金",),"-381.29"),
 ("S20",("Bank credit",),("銀行入帳",),"+562.47"),
]
swap=[
 ("P10",("Deposit retained",),("保留押金",),"+120.50"),
 ("P20",("Fee reversed",),("退回費用",),"-19.75"),
]
shared=[
 ("R10",("Service charge",),("服務費用",),"-8.50"),
 ("R20",("Monthly adjustment",),("月度調整",),"+8.50"),
]
DOCS={
 "row-boundary": [("wrapped", "FICT-A11","EUR",layout),("separate","FICT-A12","EUR",separate)],
 "scan-with-footer": [("raster_body","FICT-B11","EUR",scan)],
 "swap-control": [("swap_negative_control","FICT-C11","EUR",swap)],
 "statement-boundary": [("lookalike_statements","FICT-D11","USD",shared),("lookalike_statements","FICT-D12","EUR",shared)],
}
def english(p,x,y,s,size=11):
    p.insert_text((x,y),s,fontsize=size,fontname="helv",color=(.09,.14,.2))
def body(p,font,currency,rows,mode):
    p.insert_font(fontname="FixtureNoto",fontbuffer=font.buffer)
    def chinese(x,y,s):
        p.insert_text((x,y),s,fontsize=11,fontname="FixtureNoto",color=(.09,.14,.2))
    y=148
    p.draw_rect(pdf.Rect(43,125,568,158),color=(.25,.3,.36),fill=(.90,.94,.97),width=.8)
    english(p,53,y,"Row")
    english(p,106,y,"Description")
    chinese(326,y,"摘要")
    english(p,480,y,f"Amount ({currency})",10)
    for key,labels,cjk,amt in rows:
        y+=30
        english(p,53,y,key)
        for i,(label,other) in enumerate(zip(labels,cjk)):
            english(p,106,y+17*i,label)
            chinese(326,y+17*i,other)
        y+=17*(len(labels)-1)
        english(p,480,y,amt,12)
        p.draw_line((43,y+9),(568,y+9),color=(.55,.6,.65),width=.6)
def build(out,font_path,face):
    glyphs="摘要"+"".join("".join(z for row in rows for z in row[2]) for specs in DOCS.values() for _,_,_,rows in specs)
    source=TTFont(font_path,fontNumber=face,recalcTimestamp=False)
    opt=subset.Options(retain_gids=True)
    sub=subset.Subsetter(options=opt);sub.populate(text=glyphs);sub.subset(source)
    handle=io.BytesIO();source.save(handle)
    font=pdf.Font(fontbuffer=handle.getvalue())
    if any(font.has_glyph(ord(c))==0 for c in glyphs):
        raise ValueError("selected font is missing required synthetic characters")
    d=out/"pdfs";d.mkdir(parents=True,exist_ok=True)
    records=[]
    for document, specs in DOCS.items():
        with pdf.open() as doc:
            for number,(mode,statement,cur,rows) in enumerate(specs,1):
                p=doc.new_page(width=612,height=792)
                english(p,43,65,"NORTH STAR LAB | FICTIONAL STATEMENT",19)
                english(p,43,94,f"Statement: {statement}    Currency: {cur}",12)
                english(p,43,738,"SELECTABLE FOOTER | SYNTHETIC TEST ONLY | NOT A REAL ACCOUNT",10)
                if mode=="raster_body":
                    with pdf.open() as stage:
                        b=stage.new_page(width=612,height=792)
                        body(b,font,cur,rows,mode)
                        rect=pdf.Rect(39,121,573,334)
                        pix=b.get_pixmap(matrix=pdf.Matrix(2,2),clip=rect,alpha=False)
                        p.insert_image(rect,pixmap=pix)
                else:
                    body(p,font,cur,rows,mode)
                for key,en,zh,amt in rows:
                    records.append(dict(document_id=document,page_number=number,statement_id=statement,row_id=key,
                                        label=" ".join(en),label_zh="".join(zh),amount=amt,currency=cur,
                                        case=mode,layout_family=document,split="pilot",
                                        pdf_path=f"pdfs/{document}.pdf"))
            doc.save(d/f"{document}.pdf",no_new_id=True,garbage=4,deflate=True)
    def dump(path,items):
        path.write_text("".join(json.dumps(r,ensure_ascii=False)+"\n" for r in items),encoding="utf-8")
    dump(out/"labels.jsonl",records)
    variant=[{k:r[k] for k in ("document_id","page_number","statement_id","row_id","label","amount","currency")} for r in records]
    dump(out/"oracle.jsonl",variant)
    left,right=[r for r in variant if r["document_id"]=="swap-control"]
    left["amount"],right["amount"]=right["amount"],left["amount"]
    dump(out/"swap-predictions.jsonl",variant)
    manifest={str(p.relative_to(out)):hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted([*d.glob("*.pdf"),out/"labels.jsonl",out/"oracle.jsonl",out/"swap-predictions.jsonl"])}
    (out/"sha256.json").write_text(json.dumps(manifest,indent=2)+"\n",encoding="utf-8")
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--font",type=Path,required=True,help="Path to an installed Noto Sans CJK regular TTC/OTF font")
    p.add_argument("--face",type=int,default=3,help="Traditional Chinese face in Debian Noto Sans CJK TTC; use 0 for single OTF")
    p.add_argument("--out",type=Path,default=Path("."))
    a=p.parse_args();build(a.out,a.font,a.face)
