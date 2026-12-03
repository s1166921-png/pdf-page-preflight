"""Fixture-specific Poppler baseline: require each stable row ID and amount on one printed line."""
import argparse,json,re,subprocess
from pathlib import Path
HEADER=re.compile(r"Statement:\s+([A-Z0-9-]+)\s+Currency:\s+([A-Z]{3})")
ROW=re.compile(r"^\s*([A-Z][0-9]{2})\s{2,}(.*?)\s{2,}.+?\s{2,}([+-][0-9]+\.[0-9]{2})\s*$")
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("pdf_folder",type=Path);a=p.parse_args()
    for file in sorted(a.pdf_folder.glob("*.pdf")):
        text=subprocess.run(["pdftotext","-enc","UTF-8","-layout",str(file),"-"],check=True,encoding="utf-8",capture_output=True).stdout
        for page_no,page in enumerate(text.split("\f"),1):
            header=HEADER.search(page)
            if not header: continue
            statement,currency=header.groups()
            for line in page.splitlines():
                m=ROW.match(line)
                if m:
                    key,label,amount=m.groups()
                    print(json.dumps(dict(document_id=file.stem,page_number=page_no,statement_id=statement,
                               row_id=key,label=label,amount=amount,currency=currency),ensure_ascii=False))
if __name__=="__main__":main()
