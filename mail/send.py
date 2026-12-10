"""out フォルダの mail.html と画像を Gmail（SMTP・アプリパスワード）で送る。
環境変数: GMAIL_USER, GMAIL_APP_PASSWORD, MAIL_TO（無ければ GMAIL_USER 宛て）。未設定なら何もしない。
使い方: python3 mail/send.py <outフォルダ>"""
import os, sys, smtplib
from email.message import EmailMessage

out = sys.argv[1]
import datetime as dt
today = dt.datetime.now(dt.timezone(dt.timedelta(hours=9))).date().isoformat()
mark = os.path.join(out, "sent.txt")
if os.environ.get("SKIP_IF_SENT") and os.path.exists(mark) and open(mark).read().strip() == today:
    print("今日はもう送信済みなので送らない"); sys.exit(0)
user, pw = os.environ.get("GMAIL_USER"), os.environ.get("GMAIL_APP_PASSWORD")
if not (user and pw):
    print("GMAIL_USER / GMAIL_APP_PASSWORD が無いので送信しない"); sys.exit(0)
msg = EmailMessage()
msg["Subject"] = open(os.path.join(out, "subject.txt")).read().strip()
msg["From"], msg["To"] = user, os.environ.get("MAIL_TO") or user
msg.set_content("HTMLメールです。")
msg.add_alternative(open(os.path.join(out, "mail.html")).read(), subtype="html")
part = msg.get_payload()[1]
for s in ["STRENGTH", "EURUSD", "USDJPY", "GBPUSD", "AUDUSD"]:
    part.add_related(open(os.path.join(out, s + ".png"), "rb").read(), "image", "png", cid=f"<{s}>")
with smtplib.SMTP_SSL("smtp.gmail.com", 465) as smtp:
    smtp.login(user, pw); smtp.send_message(msg)
open(mark, "w").write(today)
print("sent:", msg["Subject"])
