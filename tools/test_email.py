#!/usr/bin/env python3
"""
Send a test notification email and print exactly what happens.

Run on the server (inside the venv, from the project root):
    cd /var/www/usedcars && . venv/bin/activate && python tools/test_email.py

It reads the same .env / SMTP settings the live site uses, so whatever it
prints is the real reason emails do or don't arrive.
"""
import asyncio
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from dotenv import load_dotenv
load_dotenv()

from backend.services.email import _cfg, _is_configured, _send  # noqa: E402


async def main() -> int:
    cfg = _cfg()
    print("SMTP config the site is using:")
    print(f"  host        : {cfg['host']!r}")
    print(f"  port        : {cfg['port']}")
    print(f"  user        : {cfg['user']!r}")
    print(f"  password len: {len(cfg['password'])}  (Gmail app passwords are 16)")
    print(f"  owner_email : {cfg['owner_email']!r}  (this is who gets notified)")
    print(f"  configured  : {_is_configured(cfg)}")
    if not _is_configured(cfg):
        print("\n>> SMTP is NOT configured — check SMTP_USER / SMTP_PASSWORD / OWNER_EMAIL in .env")
        return 1

    print("\nSending a test email now...\n")
    ok = await _send(
        subject="✅ Test email from your website",
        html="<h2>It works!</h2><p>Your website can send notification emails.</p>",
        reply_to=cfg["owner_email"],
    )
    print(f"\nResult: {'SENT — check the inbox (and Spam) of ' + cfg['owner_email'] if ok else 'FAILED — see the error line above'}")
    return 0 if ok else 2


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
