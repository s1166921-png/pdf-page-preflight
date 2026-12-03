"""Score raw amounts separately from signed, page-linked row associations."""
import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path
import re
import unicodedata

KEYS=("document_id","page_number","statement_id","row_id")
def norm(s):
    return " ".join(unicodedata.normalize("NFKC",s).replace("−","-").split())
def load(path):
    out=[]
    for i,line in enumerate(Path(path).read_text(encoding="utf-8").splitlines(),1):
        try:
            r=json.loads(line)
            if type(r.get("page_number")) is not int or r["page_number"]<1:
                raise ValueError("page_number must be a positive integer")
            for field in ("document_id","statement_id","row_id","label","amount","currency"):
                if not isinstance(r.get(field),str) or not norm(r[field]):
                    raise ValueError(f"{field} must be a nonempty string")
                r[field]=norm(r[field])
            if not re.fullmatch(r"[+-]?[0-9]+\.[0-9]{2}",r["amount"]):
                raise ValueError("amount must be a decimal string with optional explicit sign and exactly two decimals")
            if not re.fullmatch(r"[A-Z]{3}",r["currency"]):
                raise ValueError("currency must be three capital letters")
            out.append(r)
        except (ValueError, AttributeError, TypeError) as e:
            raise ValueError(f"{path}:{i}: {e}") from e
    return out
def fields(row,keys):
    return tuple(row[k] for k in keys)
def measure(tp, expected, predicted):
    return dict(true_positive=tp,false_positive=predicted-tp,false_negative=expected-tp,
                recall=tp/expected if expected else None,precision=tp/predicted if predicted else None)
def score(expected,pred):
    truth={fields(r,KEYS):r for r in expected}
    if len(truth)!=len(expected):
        raise ValueError("expected data contains duplicate document/page/statement/row keys")
    seen=defaultdict(list)
    for r in pred: seen[fields(r,KEYS)].append(r)
    exact=0
    errors=[]
    for k in sorted(set(truth)|set(seen)):
        rows=seen[k]
        reason=None
        if len(rows)>1:reason="duplicate_prediction"
        elif not rows:reason="missing_row"
        elif k not in truth:reason="unexpected_row"
        else:
            wrong=[f for f in ("label","amount","currency") if rows[0][f]!=truth[k][f]]
            if wrong: reason="mismatched_"+",".join(wrong)
            else: exact+=1
        if reason: errors.append({**dict(zip(KEYS,k)),"reason":reason})
    tok=lambda data:Counter(fields(r,("document_id","page_number","amount")) for r in data)
    return {"grounded_rows":measure(exact,len(expected),len(pred)),
            "amount_tokens_on_page":measure(sum((tok(expected)&tok(pred)).values()),len(expected),len(pred)),
            "duplicate_prediction_keys":sum(len(v)>1 for v in seen.values()),"findings":errors}
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("expected");p.add_argument("predictions")
    a=p.parse_args()
    try: print(json.dumps(score(load(a.expected),load(a.predictions)),indent=2,ensure_ascii=False))
    except (OSError,ValueError) as e: p.error(str(e))
if __name__=="__main__": main()
