import os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, ROOT); os.chdir(ROOT)
os.environ["LLM_BACKEND"] = "mock"
from legal import split_clauses, review, conflicts, qa

TEXT = open("data/contracts/saas_agreement.txt").read()

def test_clauses():
    assert len(split_clauses(TEXT)) == 9

def test_risks_found():
    _, risks = review(TEXT, explain=False)
    names = {r["risk"] for r in risks}
    assert {"unlimited_customer_liability", "long_non_compete", "foreign_governing_law"} <= names

def test_conflicts():
    c = conflicts({f: open(f"data/contracts/{f}").read() for f in os.listdir("data/contracts")})
    assert {x["term"] for x in c} == {"fees", "payment_days", "governing_law"}

def test_qa_cites_termination():
    r = qa("Can the supplier terminate the agreement early?", ["data/contracts/saas_agreement.txt"])
    assert any("clause 4" in s for s in r["sources"])
