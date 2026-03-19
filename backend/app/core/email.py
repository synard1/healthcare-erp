"""
Async email sending utility with SMTP support.
Provides both async and sync sending methods for flexibility.
"""

import asyncio
import logging
from typing import Optional, Dict, Any, List
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.header import Header
import smtplib

from app.core.config import settings

logger = logging.getLogger(__name__)


class EmailSendError(Exception):
    """Raised when email sending fails."""
    pass


class EmailTemplateRenderer:
    """Simple template renderer for email templates."""

    @staticmethod
    def render_template(template_name: str, context: Dict[str, Any]) -> str:
        """
        Render an email template with the given context.
        For now, we use simple string formatting. Later can be upgraded to Jinja2.
        """
        templates = {
            "password_reset": """
<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <title>Password Reset</title>
    <style>
        body {{ font-family: Arial, sans-serif; margin: 40px; }}
        .container {{ max-width: 600px; margin: 0 auto; }}
        .button {{ display: inline-block; padding: 12px 24px; background-color: #007bff; color: white; text-decoration: none; border-radius: 4px; margin: 20px 0; }}
        .footer {{ margin-top: 30px; color: #666; font-size: 12px; }}
    </style>
</head>
<body>
    <div class="container">
        <h2>Password Reset Request</h2>
        <p>Hello {{ name }},</p>
        <p>You requested to reset your password. Click the button below to proceed:</p>
        <p><a href="{{ reset_url }}" class="button">Reset Password</a></p>
        <p>Or copy and paste this link in your browser:</p>
        <p>{{ reset_url }}</p>
        <p>This link will expire in 1 hour.</p>
        <p>If you did not request this reset, please ignore this email.</p>
        <div class="footer">
            <p>Best regards,<br>{{ app_name }} Team</p>
        </div>
    </div>
</body>
</html>
""".strip(),
            "password_reset_text": """
Password Reset Request

Hello {name},

You requested to reset your password. Click the link below to proceed:

{reset_url}

This link will expire in 1 hour.

If you did not request this reset, please ignore this email.

Best regards,
{app_name} Team
""".strip(),
        }

        template = templates.get(template_name)
        if not template:
            raise ValueError(f"Template '{template_name}' not found")

        # Simple formatting with context dict
        # For HTML, use a simple substitution
        for key, value in context.items():
            placeholder = "{{ " + key + " }}"
            template = template.replace(placeholder, str(value))

        return template


async def send_email_async(
    to_email: str,
    subject: str,
    html_body: str,
    text_body: Optional[str] = None,
    from_email: Optional[str] = None,
    from_name: Optional[str] = None,
    reply_to: Optional[str] = None,
    attachments: Optional[List[Dict[str, Any]]] = None,
) -> bool:
    """
    Send an email asynchronously using the configured SMTP settings.

    Args:
        to_email: Recipient email address
        subject: Email subject
        html_body: HTML formatted body
        text_body: Plain text body (optional, will be generated from html if not provided)
        from_email: Sender email (uses config default if None)
        from_name: Sender name (uses config default if None)
        reply_to: Reply-to email address
        attachments: List of attachment dicts with 'filename', 'content', 'mime_type'

    Returns:
        True if sent successfully, False otherwise
    """
    if not settings.EMAIL_ENABLED:
        logger.info("Email sending disabled (EMAIL_ENABLED=False). Would have sent to: %s", to_email)
        return True  # Simulate success in dev mode

    if not settings.SMTP_HOST:
        logger.warning("SMTP not configured. Email not sent.")
        return False

    try:
        # Build email message
        msg = MIMEMultipart("alternative")
        msg["Subject"] = Header(subject, "utf-8")
        msg["To"] = to_email

        # From header
        sender_email = from_email or settings.SMTP_FROM_EMAIL or settings.SMTP_USER
        sender_name = from_name or settings.SMTP_FROM_NAME or ""
        if sender_name:
            msg["From"] = f"{Header(sender_name, 'utf-8').encode()} <{sender_email}>"
        else:
            msg["From"] = sender_email

        if reply_to:
            msg["Reply-To"] = reply_to

        # Plain text version (generate if not provided)
        if text_body is None:
            # Very basic HTML-to-text conversion
            text_body = html_body.replace("<br>", "\n").replace("<p>", "\n").replace("</p>", "\n")
            import re
            text_body = re.sub(r"<[^>]+>", "", text_body)
            text_body = "\n".join(line.strip() for line in text_body.split("\n") if line.strip())

        # Attach both versions
        msg.attach(MIMEText(text_body, "plain", "utf-8"))
        msg.attach(MIMEText(html_body, "html", "utf-8"))

        # Attachments
        if attachments:
            from email.mime.base import MIMEBase
            from email import encoders
            for attachment in attachments:
                part = MIMEBase("application", "octet-stream")
                part.set_payload(attachment["content"])
                encoders.encode_base64(part)
                part.add_header(
                    "Content-Disposition",
                    f"attachment; filename={attachment['filename']}",
                )
                msg.attach(part)

        # Connect to SMTP server and send
        async with asyncio.to_thread(
            smtplib.SMTP if not settings.SMTP_USE_SSL else smtplib.SMTP_SSL,
            settings.SMTP_HOST,
            settings.SMTP_PORT,
            timeout=30
        ) as server:

            if settings.SMTP_USE_TLS and not settings.SMTP_USE_SSL:
                await asyncio.to_thread(server.starttls)

            if settings.SMTP_USER and settings.SMTP_PASSWORD:
                await asyncio.to_thread(server.login, settings.SMTP_USER, settings.SMTP_PASSWORD)

            await asyncio.to_thread(server.send_message, msg)
            logger.info(f"Email sent successfully to {to_email}")

        return True

    except Exception as e:
        logger.error(f"Failed to send email to {to_email}: {e}", exc_info=True)
        return False


def send_email_sync(
    to_email: str,
    subject: str,
    html_body: str,
    text_body: Optional[str] = None,
    **kwargs
) -> bool:
    """
    Synchronous wrapper for send_email_async.
    Useful for background tasks or when called from sync code.
    """
    return asyncio.run(send_email_async(to_email, subject, html_body, text_body, **kwargs))
