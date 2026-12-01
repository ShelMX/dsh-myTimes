"""Deliver: отправка письма через выбранного провайдера с rate-limit.

Провайдеры (TIMES_EMAIL_PROVIDER):
  - smtp      — любой SMTP (Brevo, Gmail, Mailgun, …)
  - brevo-api — Brevo REST API (POST /v3/smtp/email)
  - webhook   — POST JSON на TIMES_WEBHOOK_URL
  - none      — только печать, без отправки

Креды берутся из переменных окружения (приоритет), затем — из .env в
TIMES_ENV_PATH (обратная совместимость со старой схемой BREVO_*).

Провайдер SMTP:
  SMTP_HOST / SMTP_PORT / SMTP_LOGIN / SMTP_PASSWORD / SMTP_SENDER_EMAIL
  (fallback: BREVO_SMTP_Server / BREVO_Port / BREVO_Login / BREVO_SMTP_KEY / BREVO_SENDER_EMAIL)

Brevo API:
  BREVO_API_KEY / BREVO_SENDER_EMAIL

Webhook:
  TIMES_WEBHOOK_URL / TIMES_WEBHOOK_AUTH_HEADER (необязательно, значение Authorization)
"""

from __future__ import annotations

import os
import smtplib
import time
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from pathlib import Path

import httpx

from times import config

MAIL_LOG = config.DATA_DIR / "mail_log"


def _load_env(filepath: Path) -> dict:
    env = {}
    if filepath.exists():
        with open(filepath, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line or line.startswith("#"):
                    continue
                if "=" in line:
                    key, value = line.split("=", 1)
                    env[key.strip()] = value.strip()
    return env


def _env(name: str, env_file: dict, *aliases: str) -> str:
    """Значение из окружения, затем из файла, затем по алиасам."""
    for key in (name, *aliases):
        value = os.environ.get(key, "")
        if value:
            return value
    for key in (name, *aliases):
        value = env_file.get(key, "")
        if value:
            return value
    return ""


def check_rate_limit() -> bool:
    """Возвращает True, если можно отправить (лимит не сработал)."""
    if not MAIL_LOG.exists():
        return True
    try:
        with open(MAIL_LOG, "r", encoding="utf-8") as f:
            last_sent = float(f.read().strip())
        elapsed = time.time() - last_sent
        if elapsed < config.RATE_LIMIT_SECONDS:
            wait_time = int(config.RATE_LIMIT_SECONDS - elapsed)
            print(f"[deliver] Rate limit: последний отправка {int(elapsed)}с назад, ждать {wait_time}s")
            return False
    except Exception:
        return True  # битый лог — разрешаем
    return True


def _update_mail_log() -> None:
    MAIL_LOG.parent.mkdir(parents=True, exist_ok=True)
    with open(MAIL_LOG, "w", encoding="utf-8") as f:
        f.write(str(time.time()))


def _deliver_smtp(recipient: str, subject: str, body: str, env_file: dict) -> bool:
    host = _env("SMTP_HOST", env_file, "BREVO_SMTP_Server")
    port = _env("SMTP_PORT", env_file, "BREVO_Port")
    login = _env("SMTP_LOGIN", env_file, "BREVO_Login")
    password = _env("SMTP_PASSWORD", env_file, "BREVO_SMTP_KEY")
    sender = _env("SMTP_SENDER_EMAIL", env_file, "BREVO_SENDER_EMAIL") or login

    if not all([host, port, login, password]):
        print("[deliver] SMTP credentials not found (SMTP_HOST/SMTP_PORT/SMTP_LOGIN/SMTP_PASSWORD)")
        return False

    try:
        msg = MIMEMultipart()
        msg["From"] = sender
        msg["To"] = recipient
        msg["Subject"] = subject
        msg.attach(MIMEText(body, "plain"))

        with smtplib.SMTP(host, int(port)) as smtp:
            smtp.starttls()
            smtp.login(login, password)
            smtp.send_message(msg)
        return True
    except Exception as e:
        print(f"[deliver] SMTP failed: {e}")
        return False


def _deliver_brevo_api(recipient: str, subject: str, body: str, env_file: dict) -> bool:
    api_key = _env("BREVO_API_KEY", env_file)
    sender = _env("BREVO_SENDER_EMAIL", env_file, "SMTP_SENDER_EMAIL")
    if not api_key:
        print("[deliver] BREVO_API_KEY not found")
        return False
    if not sender:
        print("[deliver] BREVO_SENDER_EMAIL not found")
        return False
    try:
        response = httpx.post(
            "https://api.brevo.com/v3/smtp/email",
            headers={"api-key": api_key, "Content-Type": "application/json"},
            json={
                "sender": {"email": sender},
                "to": [{"email": recipient}],
                "subject": subject,
                "textContent": body,
            },
            timeout=30.0,
        )
        response.raise_for_status()
        return True
    except Exception as e:
        print(f"[deliver] Brevo API failed: {e}")
        return False


def _deliver_webhook(recipient: str, subject: str, body: str, env_file: dict) -> bool:
    url = _env("TIMES_WEBHOOK_URL", env_file)
    if not url:
        print("[deliver] TIMES_WEBHOOK_URL not found")
        return False
    auth = _env("TIMES_WEBHOOK_AUTH_HEADER", env_file)
    headers = {"Content-Type": "application/json"}
    if auth:
        headers["Authorization"] = auth
    try:
        response = httpx.post(
            url,
            headers=headers,
            json={"subject": subject, "body": body, "recipient": recipient},
            timeout=30.0,
        )
        response.raise_for_status()
        return True
    except Exception as e:
        print(f"[deliver] Webhook failed: {e}")
        return False


def deliver_issue(recipient: str, subject: str, body: str, dry_run: bool = False) -> bool:
    """Отправляет письмо выбранным провайдером. Возвращает True при успехе.

    Если dry_run — печатает письмо и не отправляет (для тестов).
    """
    if dry_run:
        print(f"=== DRY RUN: письмо для {recipient} ===")
        print(f"Subject: {subject}\n")
        print(body)
        print("=== END DRY RUN ===")
        return True

    provider = config.EMAIL_PROVIDER
    if provider == "none":
        print("[deliver] Provider 'none': выпуск не отправляется")
        return True

    if not recipient:
        print("[deliver] No recipient configured (TIMES_RECIPIENT)")
        return False

    if not check_rate_limit():
        return False

    env_file = _load_env(config.ENV_PATH)

    if provider == "smtp":
        ok = _deliver_smtp(recipient, subject, body, env_file)
    elif provider == "brevo-api":
        ok = _deliver_brevo_api(recipient, subject, body, env_file)
    elif provider == "webhook":
        ok = _deliver_webhook(recipient, subject, body, env_file)
    else:
        print(f"[deliver] Unknown provider: {provider}")
        return False

    if ok:
        _update_mail_log()
        print(f"[deliver] Delivered via {provider} to {recipient}")
    return ok
