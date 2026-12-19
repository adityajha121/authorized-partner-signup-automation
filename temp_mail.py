import re
import time
import random
import string
import requests

MAIL_TM_BASE = "https://api.mail.tm"


def _random_handle(length=10):
    chars = string.ascii_lowercase + string.digits
    return "qa_" + "".join(random.choices(chars, k=length))


def create_inbox(timeout=15):
    """Register a disposable mail.tm inbox and return (address, jwt_token)."""
    resp = requests.get(f"{MAIL_TM_BASE}/domains", timeout=timeout)
    resp.raise_for_status()
    domains = resp.json().get("hydra:member", [])
    if not domains:
        raise RuntimeError("No active mail.tm domains returned")

    domain = domains[0]["domain"]
    address = f"{_random_handle()}@{domain}"
    password = f"QaMail#{random.randint(10000, 99999)}"

    create_resp = requests.post(
        f"{MAIL_TM_BASE}/accounts",
        json={"address": address, "password": password},
        timeout=timeout,
    )
    create_resp.raise_for_status()

    tok_resp = requests.post(
        f"{MAIL_TM_BASE}/token",
        json={"address": address, "password": password},
        timeout=timeout,
    )
    tok_resp.raise_for_status()
    return address, tok_resp.json()["token"]


def wait_for_otp(token, timeout=60, poll_interval=2.5):
    """Poll the mail.tm inbox until a 6-digit OTP email arrives."""
    headers = {"Authorization": f"Bearer {token}"}
    deadline = time.time() + timeout

    while time.time() < deadline:
        resp = requests.get(f"{MAIL_TM_BASE}/messages", headers=headers, timeout=10)
        resp.raise_for_status()
        messages = resp.json().get("hydra:member", [])

        for msg in messages:
            subject = (msg.get("subject") or "").lower()
            if "otp" not in subject and "verify" not in subject and "confirm" not in subject:
                continue

            detail = requests.get(
                f"{MAIL_TM_BASE}/messages/{msg['id']}", headers=headers, timeout=10
            )
            detail.raise_for_status()
            body = detail.json().get("text") or ""
            match = re.search(r"\b(\d{6})\b", body)
            if match:
                return match.group(1)

        time.sleep(poll_interval)

    raise TimeoutError(f"OTP email did not arrive within {timeout}s")
