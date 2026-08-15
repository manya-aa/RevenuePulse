import os, smtplib
from email.message import EmailMessage
from pathlib import Path
from dotenv import load_dotenv
load_dotenv()

def _smtp():
    return smtplib.SMTP(os.getenv("SMTP_HOST","smtp.gmail.com"), int(os.getenv("SMTP_PORT","587")))

def send_report(report_path, metrics, start, end, anomalies=None):
    if os.getenv("SEND_EMAIL","false").lower() != "true":
        print("Email disabled: SEND_EMAIL is not true.")
        return False
    required=[os.getenv("SMTP_HOST"),os.getenv("SMTP_USER"),os.getenv("SMTP_PASSWORD"),os.getenv("REPORT_TO")]
    if not all(required): raise ValueError("SMTP configuration is incomplete.")
    anomaly_text = ""
    if anomalies is not None and not anomalies.empty:
        flagged = anomalies[anomalies.status=="ANOMALY"]
        if not flagged.empty:
            anomaly_text = "\nANOMALIES:\n" + "\n".join(
                f"- {r.metric}: {r.month:%Y-%m}, z={r.z_score:.2f}, value={r.value:,.2f}"
                for _,r in flagged.iterrows()
            )
    msg=EmailMessage()
    msg["Subject"]=f"RevenuePulse Report | {start} to {end}"
    msg["From"]=os.getenv("SMTP_USER"); msg["To"]=os.getenv("REPORT_TO")
    msg.set_content(f"""RevenuePulse automated report

Period: {start} to {end}
Beginning MRR: ${metrics['Beginning MRR']:,.2f}
Ending MRR: ${metrics['Ending MRR']:,.2f}
New MRR: ${metrics['New MRR']:,.2f}
Expansion MRR: ${metrics['Expansion MRR']:,.2f}
Contraction MRR: ${metrics['Contraction MRR']:,.2f}
Churned MRR: ${metrics['Churned MRR']:,.2f}
Reactivation MRR: ${metrics['Reactivation MRR']:,.2f}
NRR: {metrics['NRR %']:.2f}%
{anomaly_text}

The Excel dashboard is attached.
""")
    p=Path(report_path)
    msg.add_attachment(p.read_bytes(),maintype="application",subtype="vnd.openxmlformats-officedocument.spreadsheetml.sheet",filename=p.name)
    with _smtp() as s:
        s.starttls(); s.login(os.getenv("SMTP_USER"),os.getenv("SMTP_PASSWORD")); s.send_message(msg)
    return True

def send_failure_alert(error_text, start, end):
    if os.getenv("SEND_EMAIL","false").lower() != "true":
        return False
    if not all([os.getenv("SMTP_USER"),os.getenv("SMTP_PASSWORD"),os.getenv("REPORT_TO")]):
        return False
    msg=EmailMessage()
    msg["Subject"]=f"RevenuePulse FAILED | {start} to {end}"
    msg["From"]=os.getenv("SMTP_USER"); msg["To"]=os.getenv("REPORT_TO")
    msg.set_content(f"RevenuePulse failed for {start} → {end}.\n\nError:\n{error_text}")
    with _smtp() as s:
        s.starttls(); s.login(os.getenv("SMTP_USER"),os.getenv("SMTP_PASSWORD")); s.send_message(msg)
    return True
