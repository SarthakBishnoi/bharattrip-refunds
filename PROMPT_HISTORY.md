# Prompt history

Only paste prompts you actually ran. Below: the real prompts from this session, then optional extra prompts that are worth running yourself to verify the work (add your own results and edits).

## Prompts used in this session
1. (Pasted the task brief) "now act as seasoned AI Engineer and give me the complete step by step process for building it on completely free tools. And make it as easy as possible for a common man to solve it with as complete accuracy as possible"
   - Result: a step plan and a starter app. Needed the real data to be accurate.
2. (Uploaded the Excel, as a zip of its unpacked XML) "this is the complete file"
   - Result: file rebuilt into .xlsx, profiled, cleaned, reconciled; app, charts and PDF built from the real numbers.

## Prompts to run yourself (recommended, log the output and what you changed)
- "Here are the column names and 5 sample rows of both trackers. Which are the join key, status, amount and date columns, and what data-quality problems do you see?"
- "Review reconcile.py. Find bugs or cases where a refund could be wrongly classified. Do not rewrite it, list the cases."
- "Here are my findings (paste Section 1 of the PDF). What alternative explanations for the May break could I be missing? Which can the data rule out?"
- "Act as a sceptical Finance head. What is wrong with the 'no Closed before Paid' rule?"
- "Draft the WhatsApp reply for RF-1098 using only these facts: [paste row]."
- Mistakes worth logging: my first cut parsed some dates day/month swapped (dates ran to Dec 2026, outside the extract window); caught by checking the min/max dates and fixed.
