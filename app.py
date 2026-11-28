import streamlit as st, pandas as pd, json
from reconcile import load, reconcile, kpis, CATS

st.set_page_config(page_title="BharatTrip Refund Control Tower", layout="wide")
st.title("BharatTrip Refund Control Tower")
st.caption("Step 1 matching = plain rules (exact numbers). Step 2 messages = AI (language only), human reviews before sending.")

key = st.sidebar.text_input("Gemini API key (free, optional)", type="password",
                            help="Get one at aistudio.google.com. Without it the app uses built-in templates.")
file = st.sidebar.file_uploader("Upload BharatTrip_Refund_Data.xlsx", type="xlsx")

def ai(prompt):
    from google import genai
    return genai.Client(api_key=key).models.generate_content(model="gemini-2.5-flash", contents=prompt).text

if not file:
    st.info("Upload the Excel file in the sidebar to start."); st.stop()

s, f, e = load(file); m = reconcile(s, f, e); k = kpis(m, e)
tab1, tab2, tab3 = st.tabs(["1. Reconciliation", "2. Agent reply drafter", "3. Informal request to ticket"])

with tab1:
    c = st.columns(5)
    c[0].metric("Refunds (deduped)", k["refunds"]); c[1].metric("Exceptions", f'{k["exceptions"]} ({k["exception_pct"]}%)')
    c[2].metric("INR value at risk", f'{k["value_at_risk_inr"]:,.0f}'); c[3].metric("Open escalations", k["open_escalations"])
    c[4].metric("Escalation rate: exception vs OK", f'{k["esc_rate_exceptions_pct"]}% vs {k["esc_rate_ok_pct"]}%')
    st.subheader("Exceptions by month (volume is flat, exceptions are not)")
    st.bar_chart(pd.crosstab(m.month, m.issue.where(m.code != "OK", "Consistent")))
    pick = st.selectbox("Show exceptions of type", [v for kk, v in CATS.items() if kk != "OK"])
    cols = ["id","Agent","Handled By","Status","Payout Status","Refund Amount (INR)","Amount Paid (INR)","Deduction (INR)","age_days","escalated"]
    st.dataframe(m[m.issue == pick][[c for c in cols if c in m]].sort_values("age_days", ascending=False), use_container_width=True)
    st.download_button("Download full reconciliation (CSV)", m.to_csv(index=False), "reconciled.csv")

def template(r):
    i = r["issue"]; rid = r["id"]
    base = f"Hi, an update on {rid}: "
    if r["code"] == "A": return base + "we are checking this with our Finance team and will confirm the payout status within 1 working day. Apologies for the delay."
    if r["code"] == "C": return base + "your refund is approved on our side and is with Finance for payout. We will confirm once it is released."
    if r["code"] == "D": return base + "Finance could not process this refund (reason on file). We will share the exact reason shortly."
    if r["code"] == "H": return base + f"the refund was paid after a deduction of INR {r['Deduction (INR)']:.0f}. We will send you the breakdown."
    return base + "we are reviewing this and will revert shortly."

with tab2:
    ex = m[m.code != "OK"]
    rid = st.selectbox("Pick an exception refund", ex.id.tolist())
    row = ex[ex.id == rid].iloc[0]
    st.write("**Facts:**", {x: str(row[x]) for x in ["issue","Agent","Status","Payout Status","Refund Amount (INR)","Amount Paid (INR)","Deduction (INR)"] if x in row})
    draft = template(row)
    if key and st.button("Polish with AI"):
        draft = ai("Rewrite as a short, polite WhatsApp message to a travel agent. Use ONLY these facts, invent no dates or promises.\n"
                   f"Facts: {row[['id','issue','Status','Payout Status','Refund Amount (INR)','Amount Paid (INR)','Deduction (INR)']].to_dict()}\nDraft: {draft}")
    st.text_area("Draft (human reviews before sending)", draft, height=140)

with tab3:
    st.write("Paste a raw email/WhatsApp message (Hinglish OK). Example: *Bhai refund ka kya hua? BLR-MAA wala. 2 hafte ho gaye, koi jawab nahi.*")
    msg = st.text_area("Message", height=120)
    agent = st.text_input("Sender / agency (if known)")
    if st.button("Create ticket") and msg:
        if key:
            out = ai('Return ONLY JSON with keys route, days_waiting (number or null), urgency (low/med/high), '
                     'issue, suggested_action. Do not guess missing values, use null. Message: ' + msg)
            st.code(out.replace("```json","").replace("```","").strip(), language="json")
        else:
            st.code(json.dumps({"route": None, "urgency": "high" if any(w in msg.lower() for w in ["week","hafte","urgent","client"]) else "med",
                                "issue": "refund status chase, no ref number", "suggested_action": "Assign new RF id, send to Finance, reply with id (add Gemini key for full parsing)"}, indent=2), language="json")
        nxt = int(m.id.str.extract(r"(\d+)")[0].astype(float).max()) + 1
        st.success(f"New ticket ID reserved: RF-{nxt} (sender: {agent or 'unknown'})")
