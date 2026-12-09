"""Contract review assistant: clause extraction -> risk flags (explainable rules + LLM explanation) -> conflicts across
documents -> Q&A with clause citations. NOT legal advice.
   python legal.py review data/contracts/saas_agreement.txt
   python legal.py conflicts data/contracts/saas_agreement.txt data/contracts/order_form.txt
   python legal.py ask "Can the supplier end the contract early?"
   python legal.py eval"""
import argparse, json, os, re, sys
from llm import LLM
from ragcore import VectorStore, format_context

CLAUSE_TYPES = {
    "term_renewal": r"\b(term|renew)", "payment": r"\b(payable|invoice|payment|fees)\b", "termination": r"\bterminat",
    "liability": r"\bliabilit", "data_protection": r"personal data|data protection", "confidentiality": r"confidential",
    "non_compete": r"non-compete|competing", "governing_law": r"governing law|governed by",
}


def split_clauses(text):
    """Numbered clauses: '3. Title. body'"""
    out = []
    for m in re.finditer(r"(?m)^\s*(\d+)\.\s+([^.]+)\.\s+(.*?)(?=^\s*\d+\.\s|\Z)", text, re.S):
        body = " ".join(m.group(3).split())
        types = [t for t, p in CLAUSE_TYPES.items() if re.search(p, m.group(2) + " " + body, re.I)]
        out.append({"number": m.group(1), "title": m.group(2).strip(), "text": body, "types": types})
    return out


RISK_RULES = [
    ("auto_renewal_long_notice", "term_renewal", lambda t: "automatically" in t and _days(t) >= 60, "Auto-renews; notice period of 60+ days is easy to miss."),
    ("high_late_interest", "payment", lambda t: bool(re.search(r"(\d+)% per month", t)) and int(re.search(r"(\d+)% per month", t).group(1)) >= 2, "Late interest is very high (per month)."),
    ("one_sided_termination", "termination", lambda t: "supplier may terminate" in t.lower() and "at any time" in t.lower(), "Supplier can exit at will; customer cannot."),
    ("unlimited_customer_liability", "liability", lambda t: re.search(r"customer's liability[^.]*unlimited", t, re.I), "Customer has unlimited liability."),
    ("low_supplier_cap", "liability", lambda t: re.search(r"supplier's total liability[^.]*(1|one) month", t, re.I), "Supplier's cap is only one month of fees."),
    ("unrestricted_data_transfer", "data_protection", lambda t: "without restriction" in t.lower(), "International data transfers without safeguards (UK GDPR risk)."),
    ("long_non_compete", "non_compete", lambda t: _months(t) > 12, "Non-compete longer than 12 months."),
    ("foreign_governing_law", "governing_law", lambda t: not re.search(r"england|wales|scotland|united kingdom", t, re.I), "Governing law outside the UK."),
]


def _days(t):
    m = re.search(r"(\d+)\s+days", t); return int(m.group(1)) if m else 0


def _months(t):
    m = re.search(r"(\d+)\s+months", t); return int(m.group(1)) if m else 0


def review(text, llm=None, explain=True):
    clauses = split_clauses(text); risks = []
    for name, ctype, rule, why in RISK_RULES:
        for c in clauses:
            if ctype in c["types"] and rule(c["text"]):
                r = {"risk": name, "clause": c["number"], "title": c["title"], "why": why}
                if explain and os.getenv("LLM_BACKEND", "ollama") != "mock":
                    r["explanation"] = (llm or LLM()).ask(f"In 2 plain-English sentences, explain the business risk of this clause "
                                                          f"for the customer and one negotiation suggestion. Clause: {c['text']}")
                risks.append(r); break
    return clauses, risks


def extract_terms(text):
    t = " ".join(text.split())
    fee = re.search(r"([\d,]+) pounds per month", t); days = re.search(r"payable within (\d+) days", t)
    law = re.search(r"laws of (?:the )?([A-Z][\w ]+?)(?:,|\.|$)", t)
    return {"fees": fee.group(1).replace(",", "") if fee else None, "payment_days": days.group(1) if days else None,
            "governing_law": law.group(1).strip() if law else None}


def conflicts(texts):
    terms = {n: extract_terms(t) for n, t in texts.items()}
    out = []
    for key in ["fees", "payment_days", "governing_law"]:
        vals = {n: v[key] for n, v in terms.items() if v[key]}
        if len(set(vals.values())) > 1:
            out.append({"term": key, "values": vals})
    return out


def qa(question, files, k=3):
    chunks = []
    for f in files:
        for c in split_clauses(open(f).read()):
            chunks.append({"id": f"{os.path.basename(f)} clause {c['number']}", "source": f"{os.path.basename(f)} clause {c['number']}",
                           "text": f"{c['title']}. {c['text']}"})
    hits = VectorStore().add(chunks).search(question, k)
    if os.getenv("LLM_BACKEND", "ollama") == "mock":
        return {"answer": hits[0]["text"] + f" (see {hits[0]['source']})", "sources": [h["source"] for h in hits]}
    ans = LLM().ask(f"Answer using only these contract clauses and cite them. This is not legal advice.\n{format_context(hits)}\n\nQuestion: {question}")
    return {"answer": ans, "sources": [h["source"] for h in hits]}


def evaluate():
    lab = json.load(open("data/labels.json"))
    text = open("data/contracts/saas_agreement.txt").read()
    clauses, risks = review(text, explain=False)
    found_types = {t for c in clauses for t in c["types"]}; gold = set(lab["saas_agreement.txt"]["clauses"])
    found_risks = {r["risk"] for r in risks}; gold_r = set(lab["saas_agreement.txt"]["risks"])
    conf = {c["term"] for c in conflicts({f: open(f"data/contracts/{f}").read() for f in os.listdir("data/contracts")})}
    pr = lambda f, g: {"precision": round(len(f & g) / max(1, len(f)), 3), "recall": round(len(f & g) / max(1, len(g)), 3)}
    res = {"clause_types": pr(found_types, gold), "risks": pr(found_risks, gold_r), "conflicts": pr(conf, set(lab["conflicts"]))}
    print(json.dumps(res, indent=2)); os.makedirs("results", exist_ok=True); json.dump(res, open("results/eval.json", "w"), indent=2)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("cmd", choices=["review", "conflicts", "ask", "eval"]); ap.add_argument("args", nargs="*")
    a = ap.parse_args()
    if a.cmd == "review":
        cl, rs = review(open(a.args[0]).read())
        print(f"{len(cl)} clauses found."); [print(f"- RISK {r['risk']} (clause {r['clause']} {r['title']}): {r['why']}") for r in rs]
    elif a.cmd == "conflicts":
        print(json.dumps(conflicts({f: open(f).read() for f in a.args}), indent=2))
    elif a.cmd == "ask":
        files = [os.path.join("data/contracts", f) for f in os.listdir("data/contracts")]
        r = qa(a.args[0], files); print(r["answer"]); print("Sources:", r["sources"])
    else:
        evaluate()
    print("\nDisclaimer: automated review for learning purposes, not legal advice.")
