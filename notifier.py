import os
import smtplib
from email.mime.text import MIMEText

CARRIER_GATEWAYS = {
    "verizon": "vtext.com",
    "att": "txt.att.net",
    "tmobile": "tmomail.net",
    "cricket": "sms.cricketwireless.net",
    "sprint": "messaging.sprintpcs.com",
    "boost": "sms.myboostmobile.com",
    "metropcs": "mymetropcs.com",
    "uscellular": "email.uscc.net",
}

MAX_INDIVIDUAL_TEXTS_PER_RUN = 8


def _gateway_address() -> str:
    phone = os.environ["NOTIFY_PHONE_NUMBER"]
    digits = "".join(ch for ch in phone if ch.isdigit())
    if len(digits) == 11 and digits.startswith("1"):
        digits = digits[1:]  # strip US country code -- carrier gateways expect 10 digits
    carrier = os.environ.get("NOTIFY_CARRIER", "cricket").lower()
    domain = CARRIER_GATEWAYS.get(carrier)
    if not domain:
        raise ValueError(f"Unknown carrier '{carrier}'. Known carriers: {list(CARRIER_GATEWAYS)}")
    return f"{digits}@{domain}"


def _send_raw(to_addr: str, subject: str, body: str) -> None:
    gmail_address = os.environ["GMAIL_ADDRESS"]
    gmail_app_password = os.environ["GMAIL_APP_PASSWORD"]

    msg = MIMEText(body)
    msg["From"] = gmail_address
    msg["To"] = to_addr
    msg["Subject"] = subject

    with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
        server.login(gmail_address, gmail_app_password)
        server.sendmail(gmail_address, [to_addr], msg.as_string())


def _format_listing(listing) -> str:
    star = "★ " if listing.preferred_neighborhood else ""
    price = f"${listing.price:,}" if listing.price else "price n/a"
    return (
        f"{star}{listing.tier}BR match ({listing.source}): {listing.title[:60]}\n"
        f"{price} - {listing.location}\n"
        f"{listing.url}"
    )


def _notify_method() -> str:
    return os.environ.get("NOTIFY_METHOD", "sms").strip().lower()


def notify_new_listings(listings) -> None:
    """Notify about new listings via whichever method NOTIFY_METHOD selects."""
    if not listings:
        return
    if _notify_method() == "email":
        _notify_via_email(listings)
    else:
        _notify_via_sms(listings)


def _notify_via_email(listings) -> None:
    to_addr = os.environ["NOTIFY_EMAIL_ADDRESS"]
    subject = f"SF Apartment Agent: {len(listings)} new match{'es' if len(listings) != 1 else ''}"
    body = "\n\n".join(_format_listing(listing) for listing in listings)
    _send_raw(to_addr, subject, body)


def _notify_via_sms(listings) -> None:
    to_addr = _gateway_address()

    individual = listings[:MAX_INDIVIDUAL_TEXTS_PER_RUN]
    for listing in individual:
        _send_raw(to_addr, "", _format_listing(listing))

    remaining = listings[MAX_INDIVIDUAL_TEXTS_PER_RUN:]
    if remaining:
        lines = [f"+{len(remaining)} more new matches this run:"]
        for listing in remaining[:15]:
            price = f"${listing.price:,}" if listing.price else "n/a"
            lines.append(f"- {listing.tier}BR {price} {listing.title[:40]}")
        _send_raw(to_addr, "", "\n".join(lines))
