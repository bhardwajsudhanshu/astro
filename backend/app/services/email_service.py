"""SMTP email delivery service for transactional password-reset OTPs."""

from __future__ import annotations

import asyncio
import logging
import smtplib
import ssl
from email.message import EmailMessage

from app.core.config import Settings, get_settings

logger = logging.getLogger(__name__)


class EmailNotConfiguredError(RuntimeError):
    """Raised when SMTP settings have not been configured."""


class EmailDeliveryError(RuntimeError):
    """Raised when an SMTP server rejects or fails to deliver a message."""


class EmailService:
    """Dispatches transactional HTML & text emails over configured SMTP."""

    def __init__(self, settings: Settings | None = None) -> None:
        self._settings = settings or get_settings()

    @property
    def is_configured(self) -> bool:
        return bool(
            self._settings.SMTP_HOST.strip()
            and self._settings.SMTP_USER.strip()
            and self._settings.SMTP_PASSWORD
        )

    def _send_sync(self, to_email: str, subject: str, text_body: str, html_body: str) -> None:
        s = self._settings
        from_addr = s.SMTP_FROM_EMAIL.strip() or s.SMTP_USER.strip()
        msg = EmailMessage()
        msg["Subject"] = subject
        msg["From"] = f"AstroAI Support <{from_addr}>"
        msg["To"] = to_email
        msg.set_content(text_body)
        msg.add_alternative(html_body, subtype="html")

        context = ssl.create_default_context()
        if s.SMTP_PORT == 465:
            with smtplib.SMTP_SSL(s.SMTP_HOST.strip(), s.SMTP_PORT, timeout=15, context=context) as server:
                server.login(s.SMTP_USER.strip(), s.SMTP_PASSWORD)
                server.send_message(msg)
        else:
            with smtplib.SMTP(s.SMTP_HOST.strip(), s.SMTP_PORT, timeout=15) as server:
                if s.SMTP_USE_TLS:
                    server.starttls(context=context)
                server.login(s.SMTP_USER.strip(), s.SMTP_PASSWORD)
                server.send_message(msg)

    async def send_password_reset_code(
        self,
        to_email: str,
        full_name: str,
        code: str,
        ttl_minutes: int = 10,
    ) -> None:
        """Send a 6-digit password reset verification code via SMTP."""
        if not self.is_configured:
            raise EmailNotConfiguredError(
                "Password reset email delivery is not configured. Set SMTP_HOST, "
                "SMTP_PORT, SMTP_USER, and SMTP_PASSWORD in backend/.env."
            )

        subject = "Your AstroAI Password Reset Code"
        text_body = (
            f"Namaste {full_name},\n\n"
            f"Your 6-digit AstroAI password reset verification code is: {code}\n"
            f"This code expires in {ttl_minutes} minutes.\n\n"
            "If you did not request a password reset, you can safely ignore this message.\n"
            "- AstroAI"
        )
        html_body = (
            f"<div style='font-family:Arial,sans-serif;max-width:520px;margin:auto;padding:24px;"
            f"background:#0B0D17;color:#F8FAFC;border:1px solid #D4AF37;border-radius:12px;'>"
            f"<h2 style='color:#D4AF37;margin-top:0;'>AstroAI Password Reset</h2>"
            f"<p>Namaste <strong>{full_name}</strong>,</p>"
            f"<p>Use the verification code below to reset your AstroAI password:</p>"
            f"<div style='font-size:28px;font-weight:bold;letter-spacing:6px;color:#FACC15;"
            f"background:#131629;padding:14px 20px;border-radius:8px;text-align:center;"
            f"border:1px solid #D4AF37;'>{code}</div>"
            f"<p style='font-size:13px;color:#94A3B8;margin-top:16px;'>"
            f"This code expires in {ttl_minutes} minutes. If you did not request this, ignore this email.</p>"
            f"</div>"
        )
        try:
            await asyncio.to_thread(self._send_sync, to_email, subject, text_body, html_body)
        except smtplib.SMTPException as exc:
            logger.exception("SMTP send failed for password reset")
            raise EmailDeliveryError("Unable to deliver reset email via SMTP.") from exc
