import logging

import resend

from app.core.config import Settings, get_settings

logger = logging.getLogger(__name__)


class EmailService:
    def __init__(self, settings: Settings | None = None) -> None:
        self.settings = settings or get_settings()
        if self.settings.resend_api_key:
            resend.api_key = self.settings.resend_api_key

    def send(self, *, to: str, subject: str, html: str) -> None:
        if self.settings.email_dry_run or not self.settings.resend_api_key:
            logger.info(
                "email_dry_run to=%s subject=%s html=%s",
                to,
                subject,
                html[:500],
            )
            return

        params: resend.Emails.SendParams = {
            "from": self.settings.email_from,
            "to": [to],
            "subject": subject,
            "html": html,
        }
        resend.Emails.send(params)

    def send_invitation(self, *, to: str, invite_url: str) -> None:
        self.send(
            to=to,
            subject="You're invited to EatWell",
            html=(
                "<p>You have been invited to join EatWell.</p>"
                f'<p><a href="{invite_url}">Accept your invitation</a></p>'
                f"<p>Or open: {invite_url}</p>"
            ),
        )

    def send_password_reset(self, *, to: str, reset_url: str) -> None:
        self.send(
            to=to,
            subject="Reset your EatWell password",
            html=(
                "<p>We received a request to reset your password.</p>"
                f'<p><a href="{reset_url}">Reset password</a></p>'
                f"<p>Or open: {reset_url}</p>"
            ),
        )
