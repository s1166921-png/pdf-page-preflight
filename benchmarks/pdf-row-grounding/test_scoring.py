import copy, json, pathlib, subprocess, sys, tempfile, unittest
def cli(expected,pred):
    with tempfile.TemporaryDirectory() as d:
        files=[pathlib.Path(d)/f for f in ('expected.jsonl','pred.jsonl')]
        for f,rows in zip(files,(expected,pred)):
            f.write_text(''.join(json.dumps(x)+'\n' for x in rows),encoding='utf-8')
        r=subprocess.run([sys.executable,'score.py',*map(str,files)],capture_output=True,text=True)
        if r.returncode!=0: raise AssertionError(r.stderr)
        return json.loads(r.stdout)
rows=[
    dict(document_id="negative",page_number=1,statement_id="X",row_id="A",label="Opening balance",amount="+120.50",currency="EUR"),
    dict(document_id="negative",page_number=1,statement_id="X",row_id="B",label="Payout",amount="-19.75",currency="EUR"),
]
class Score(unittest.TestCase):
    def test_exact(self):
        self.assertEqual(cli(rows,rows)["grounded_rows"]["true_positive"],2)
    def test_swapped_amounts_do_not_pass(self):
        p=copy.deepcopy(rows); p[0]["amount"],p[1]["amount"]=p[1]["amount"],p[0]["amount"]
        s=cli(rows,p)
        self.assertEqual(s["amount_tokens_on_page"]["recall"],1)
        self.assertEqual(s["grounded_rows"]["recall"],0)
    def test_duplicate_and_conflict_are_not_ambiguous_wins(self):
        for amt in ('+120.50','-120.50'):
            p=rows+[dict(rows[0],amount=amt)]
            s=cli(rows,p)
            self.assertEqual(s["grounded_rows"]["true_positive"],1)
            self.assertEqual(s["duplicate_prediction_keys"],1)
    def test_other_evidence_mismatches(self):
        for field,value in (("amount","120.50"),("amount","-120.50"),("page_number",2),("statement_id","Y"),("currency","USD"),("label","Opening")):
            with self.subTest(field=field,value=value):
                p=[dict(rows[0],**{field:value}),rows[1]]
                self.assertEqual(cli(rows,p)["grounded_rows"]["true_positive"],1)
    def test_whitespace_normalizes_and_minus_normalizes(self):
        p=[dict(rows[0],label=" Opening   balance "),dict(rows[1],amount="−19.75")]
        self.assertEqual(cli(rows,p)["grounded_rows"]["true_positive"],2)
    def test_missing_rows_show_as_false_negatives(self):
        self.assertEqual(cli(rows,[])["grounded_rows"]["false_negative"],2)
if __name__=='__main__':unittest.main()
