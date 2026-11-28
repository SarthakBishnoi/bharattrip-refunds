"""Deterministic reconciliation engine (no AI; numbers must be exact)."""
import re, datetime, pandas as pd

SNAPSHOT = pd.Timestamp("2026-06-30")

def norm_id(x):
    m = re.search(r"(\d+)", str(x))
    return f"RF-{int(m.group(1))}" if m else None

def parse_date(x):
    if pd.isna(x): return pd.NaT
    if isinstance(x, (pd.Timestamp, datetime.datetime)): return pd.Timestamp(x)
    t = str(x).strip()
    for fmt in ("%d-%m-%Y", "%d/%m/%y", "%d/%m/%Y", "%Y-%m-%d"):
        try: return pd.to_datetime(t, format=fmt)
        except Exception: pass
    return pd.to_datetime(t, dayfirst=True, errors="coerce")

def load(file):
    s = pd.read_excel(file, sheet_name="Support_Tracker")
    f = pd.read_excel(file, sheet_name="Finance_Tracker")
    e = pd.read_excel(file, sheet_name="Escalations")
    s["id"] = s["Ticket ID"].map(norm_id); f["id"] = f["Ref No"].map(norm_id)
    e["id"] = e["Related Ticket / Ref"].map(norm_id)
    s["Status"] = s["Status"].astype(str).str.strip()
    s["req"] = s["Request Date"].map(parse_date)
    f["recv"] = f["Received On"].map(parse_date); f["proc"] = f["Processed On"].map(parse_date)
    e["raised"] = e["Raised On"].map(parse_date)
    # exact duplicate pastes removed; conflicting duplicates keep latest row but are flagged
    s = s.drop_duplicates(["id","Agent","Route","Refund Amount (INR)","req","Status"])
    f = f.drop_duplicates(["id","Agent Name","Sector","Amount Paid (INR)","recv","Payout Status"])
    s["conflicting_dup"] = s.id.duplicated(keep=False)
    return s.drop_duplicates("id", keep="last"), f.drop_duplicates("id", keep="last"), e

CATS = {
 "A": "Support closed - Finance has NO record",
 "B": "Finance paid/handling - NO Support record",
 "C": "Support closed - Finance still unpaid",
 "D": "Support closed - Finance declined",
 "F": "Amount mismatch (unexplained)",
 "H": "Paid short - deduction Support never recorded",
 "G": "Conflicting duplicate in Support tracker",
 "OK": "Consistent",
}

def classify(r):
    if r["_merge"] == "left_only":  return "A" if r["Status"] == "Closed" else "OK"
    if r["_merge"] == "right_only": return "B"
    st, ps = r["Status"], r["Payout Status"]
    if st == "Closed" and ps == "Pending Payout": return "C"
    if st == "Closed" and ps == "Declined": return "D"
    if ps == "Refund Done" and pd.notna(r["Refund Amount (INR)"]):
        ded = r["Deduction (INR)"] if pd.notna(r["Deduction (INR)"]) else 0
        diff = r["Refund Amount (INR)"] - r["Amount Paid (INR)"]
        if diff != 0 and diff != ded: return "F"
        if ded > 0: return "H"
    if r.get("conflicting_dup"): return "G"
    return "OK"

def reconcile(s, f, e):
    m = s.merge(f, on="id", how="outer", indicator=True, suffixes=("_s","_f"))
    m["code"] = m.apply(classify, axis=1)
    m["issue"] = m.code.map(CATS)
    m["value_inr"] = m["Refund Amount (INR)"].fillna(m["Amount Paid (INR)"])
    m["month"] = m["req"].fillna(m["recv"]).dt.to_period("M").astype(str)
    m["escalated"] = m.id.isin(e.id)
    m["age_days"] = (SNAPSHOT - m["req"].fillna(m["recv"])).dt.days
    return m

def kpis(m, e):
    bad = m[m.code != "OK"]
    return {
        "refunds": len(m), "exceptions": len(bad), "exception_pct": round(100*len(bad)/len(m), 1),
        "value_at_risk_inr": float(bad.value_inr.sum()),
        "escalations": len(e), "open_escalations": int((e.Status == "Open").sum()),
        "esc_rate_exceptions_pct": round(100*bad.escalated.mean(), 1),
        "esc_rate_ok_pct": round(100*m[m.code == "OK"].escalated.mean(), 1),
    }
