import logging

import resend

from app.core.config import Settings, get_settings
from app.services import email_templates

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
        subject, html = email_templates.invitation_email(
            invite_url=invite_url,
            frontend_url=self.settings.frontend_url,
            expire_days=self.settings.invitation_expire_days,
        )
        self.send(to=to, subject=subject, html=html)

    def send_password_reset(self, *, to: str, reset_url: str) -> None:
        subject, html = email_templates.password_reset_email(
            reset_url=reset_url,
            frontend_url=self.settings.frontend_url,
            expire_hours=self.settings.password_reset_expire_hours,
        )
        self.send(to=to, subject=subject, html=html)

    def send_welcome(self, *, to: str, first_name: str | None = None) -> None:
        subject, html = email_templates.welcome_email(
            frontend_url=self.settings.frontend_url,
            first_name=first_name,
        )
        self.send(to=to, subject=subject, html=html)

    def send_password_changed(self, *, to: str) -> None:
        subject, html = email_templates.password_changed_email(
            frontend_url=self.settings.frontend_url,
        )
        self.send(to=to, subject=subject, html=html)
