"""Shared HTML email layout and content builders for EatWell transactional mail."""

from __future__ import annotations

from html import escape

# Align with eatwell-frontend brand tokens (globals.css light theme).
_PRIMARY = "#009F4F"
_PRIMARY_DARK = "#0a5429"
_PRIMARY_SOFT = "#e8f6ee"
_BG = "#f3f7f4"
_CARD = "#ffffff"
_TEXT = "#202020"
_MUTED = "#5a5a5a"
_BORDER = "#d9e5dd"


def render_layout(
    *,
    title: str,
    preheader: str,
    body_html: str,
    frontend_url: str,
) -> str:
    """Wrap body content in the shared EatWell email chrome."""
    safe_title = escape(title)
    safe_preheader = escape(preheader)
    site = escape(frontend_url.rstrip("/"))
    year = "2026"

    return f"""\
<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <meta name="color-scheme" content="light" />
  <title>{safe_title}</title>
  <!--[if mso]><noscript><xml>
    <o:OfficeDocumentSettings><o:PixelsPerInch>96</o:PixelsPerInch></o:OfficeDocumentSettings>
  </xml></noscript><![endif]-->
</head>
<body style="margin:0;padding:0;background-color:{_BG};-webkit-text-size-adjust:100%;-ms-text-size-adjust:100%;">
  <div style="display:none;max-height:0;overflow:hidden;mso-hide:all;">
    {safe_preheader}
  </div>
  <table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" style="background-color:{_BG};">
    <tr>
      <td align="center" style="padding:32px 16px;">
        <table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" style="max-width:560px;width:100%;">
          <tr>
            <td align="center" style="padding:0 0 24px;">
              <table role="presentation" cellpadding="0" cellspacing="0" border="0">
                <tr>
                  <td style="background-color:{_PRIMARY};border-radius:999px;width:48px;height:48px;text-align:center;vertical-align:middle;">
                    <span style="display:inline-block;font-family:Georgia,'Times New Roman',serif;font-size:18px;font-weight:700;line-height:48px;color:#ffffff;letter-spacing:0.02em;">EW</span>
                  </td>
                  <td style="padding-left:12px;font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,Helvetica,Arial,sans-serif;font-size:20px;font-weight:700;color:{_PRIMARY_DARK};letter-spacing:-0.02em;">
                    EatWell
                  </td>
                </tr>
              </table>
            </td>
          </tr>
          <tr>
            <td style="background-color:{_CARD};border:1px solid {_BORDER};border-radius:16px;padding:36px 32px;box-shadow:0 8px 24px rgba(10,84,41,0.06);">
              {body_html}
            </td>
          </tr>
          <tr>
            <td align="center" style="padding:28px 8px 0;font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,Helvetica,Arial,sans-serif;font-size:12px;line-height:1.6;color:{_MUTED};">
              <p style="margin:0 0 8px;">Sent by EatWell · <a href="{site}" style="color:{_PRIMARY};text-decoration:none;">Visit the app</a></p>
              <p style="margin:0;">© {year} EatWell. All rights reserved.</p>
            </td>
          </tr>
        </table>
      </td>
    </tr>
  </table>
</body>
</html>
"""


def _heading(text: str) -> str:
    return (
        f'<h1 style="margin:0 0 16px;font-family:-apple-system,BlinkMacSystemFont,'
        f"'Segoe UI',Roboto,Helvetica,Arial,sans-serif;font-size:24px;font-weight:700;"
        f'line-height:1.3;color:{_TEXT};letter-spacing:-0.02em;">{escape(text)}</h1>'
    )


def _paragraph(text: str) -> str:
    return (
        f'<p style="margin:0 0 16px;font-family:-apple-system,BlinkMacSystemFont,'
        f"'Segoe UI',Roboto,Helvetica,Arial,sans-serif;font-size:16px;line-height:1.6;"
        f'color:{_MUTED};">{text}</p>'
    )


def _cta_button(*, label: str, url: str) -> str:
    safe_url = escape(url, quote=True)
    safe_label = escape(label)
    return f"""\
<table role="presentation" cellpadding="0" cellspacing="0" border="0" style="margin:8px 0 24px;">
  <tr>
    <td align="center" style="border-radius:10px;background-color:{_PRIMARY};">
      <a href="{safe_url}" target="_blank" style="display:inline-block;padding:14px 28px;font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,Helvetica,Arial,sans-serif;font-size:15px;font-weight:600;line-height:1;color:#ffffff;text-decoration:none;border-radius:10px;">
        {safe_label}
      </a>
    </td>
  </tr>
</table>
"""


def _link_fallback(url: str) -> str:
    safe = escape(url)
    return (
        f'<p style="margin:0 0 8px;font-family:-apple-system,BlinkMacSystemFont,'
        f"'Segoe UI',Roboto,Helvetica,Arial,sans-serif;font-size:13px;line-height:1.5;"
        f'color:{_MUTED};">If the button does not work, copy and paste this link into your browser:</p>'
        f'<p style="margin:0 0 20px;font-family:ui-monospace,SFMono-Regular,Menlo,Monaco,Consolas,monospace;'
        f'font-size:12px;line-height:1.5;word-break:break-all;">'
        f'<a href="{escape(url, quote=True)}" style="color:{_PRIMARY};text-decoration:none;">{safe}</a></p>'
    )


def _note(text: str) -> str:
    return (
        f'<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" '
        f'style="margin:8px 0 0;background-color:{_PRIMARY_SOFT};border-radius:10px;">'
        f'<tr><td style="padding:14px 16px;font-family:-apple-system,BlinkMacSystemFont,'
        f"'Segoe UI',Roboto,Helvetica,Arial,sans-serif;font-size:13px;line-height:1.5;"
        f'color:{_PRIMARY_DARK};">{text}</td></tr></table>'
    )


def invitation_email(
    *,
    invite_url: str,
    frontend_url: str,
    expire_days: int | None = None,
) -> tuple[str, str]:
    subject = "You're invited to EatWell"
    expiry = (
        f" This invitation expires in {expire_days} day{'s' if expire_days != 1 else ''}."
        if expire_days
        else ""
    )
    body = (
        _heading("You're invited")
        + _paragraph(
            "You've been invited to join <strong style="
            f"'color:{_PRIMARY_DARK};'>EatWell</strong> — your space for recipes, "
            f"programs, and cooking skills.{escape(expiry)}"
        )
        + _cta_button(label="Accept invitation", url=invite_url)
        + _link_fallback(invite_url)
        + _note("If you were not expecting this invitation, you can ignore this email.")
    )
    html = render_layout(
        title=subject,
        preheader="Accept your EatWell invitation to get started.",
        body_html=body,
        frontend_url=frontend_url,
    )
    return subject, html


def password_reset_email(
    *,
    reset_url: str,
    frontend_url: str,
    expire_hours: int | None = None,
) -> tuple[str, str]:
    subject = "Reset your EatWell password"
    expiry = (
        f" This link expires in {expire_hours} hour{'s' if expire_hours != 1 else ''}."
        if expire_hours
        else ""
    )
    body = (
        _heading("Reset your password")
        + _paragraph(
            "We received a request to reset the password for your EatWell account."
            f"{escape(expiry)}"
        )
        + _cta_button(label="Reset password", url=reset_url)
        + _link_fallback(reset_url)
        + _note(
            "If you did not request a password reset, you can safely ignore this email. "
            "Your password will stay the same."
        )
    )
    html = render_layout(
        title=subject,
        preheader="Use this secure link to choose a new password.",
        body_html=body,
        frontend_url=frontend_url,
    )
    return subject, html


def welcome_email(
    *,
    frontend_url: str,
    first_name: str | None = None,
) -> tuple[str, str]:
    subject = "Welcome to EatWell"
    greeting = f"Hi {escape(first_name)}," if first_name and first_name.strip() else "Welcome,"
    login_url = f"{frontend_url.rstrip('/')}/login"
    body = (
        _heading("Welcome to EatWell")
        + _paragraph(
            f"{greeting} your account is ready. Explore recipes, follow your program, "
            "and build cooking skills at your own pace."
        )
        + _cta_button(label="Open EatWell", url=login_url)
        + _link_fallback(login_url)
        + _note("Tip: complete your profile after signing in so your kitchen stays personalized.")
    )
    html = render_layout(
        title=subject,
        preheader="Your EatWell account is ready — let's get cooking.",
        body_html=body,
        frontend_url=frontend_url,
    )
    return subject, html


def password_changed_email(*, frontend_url: str) -> tuple[str, str]:
    subject = "Your EatWell password was changed"
    login_url = f"{frontend_url.rstrip('/')}/login"
    body = (
        _heading("Password updated")
        + _paragraph(
            "This is a confirmation that the password for your EatWell account "
            "was changed successfully."
        )
        + _cta_button(label="Sign in", url=login_url)
        + _note(
            "If you did not make this change, reset your password immediately "
            "and contact support."
        )
    )
    html = render_layout(
        title=subject,
        preheader="Your EatWell password was changed.",
        body_html=body,
        frontend_url=frontend_url,
    )
    return subject, html
