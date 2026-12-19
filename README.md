# Authorized Partner Signup Automation

End-to-end QA automation for the partner registration flow on [https://authorized-partner.vercel.app/](https://authorized-partner.vercel.app/).

The script automates the entire onboarding journey without manual intervention, including dynamic disposable email creation and automatic 6-digit email OTP verification via the `mail.tm` API.

## Project Files

- `signup_automation_script.py` — Main end-to-end Selenium script covering all signup steps through profile completion (`/admin/profile`).
- `temp_mail.py` — Lightweight helper using `api.mail.tm` to provision a fresh inbox and poll for the 6-digit signup OTP.
- `test_validations.py` — Negative/validation checks for the Terms gate, invalid phone prefix handling, and password mismatch behavior.
- `sample_docs/` — Sample PDF files (`company_registration.pdf`, `educational_certificate.pdf`) uploaded during Step 4.
- `test_report.pdf` — Test execution report with test cases, QA observations, and captured screenshots.
- `demo_video.mp4` — Screen recording of the automated browser run from landing page to `/admin/profile`.
- `requirements.txt` — Python dependencies.

## Environment & Setup

Tested on the following environment:

- **OS:** Windows 11
- **Language:** Python 3.13.17
- **Automation Framework:** Selenium `4.52.0` (uses built-in Selenium Manager for driver resolution)
- **HTTP Client:** Requests `2.34.2`
- **Browser:** Google Chrome `159.0.8154.107`

### Prerequisites

1. Python 3.10+ installed and available on `PATH`.
2. Google Chrome installed.
3. Internet access (required to reach `authorized-partner.vercel.app` and `api.mail.tm` for OTP delivery).

### Installation

```bash
git clone <your-github-repo-url>
cd Nepal_Task
python -m venv .venv
```

Activate the virtual environment:

- **Windows (PowerShell):**
  ```powershell
  .\.venv\Scripts\Activate.ps1
  ```
- **macOS / Linux:**
  ```bash
  source .venv/bin/activate
  ```

Install dependencies:

```bash
pip install -r requirements.txt
```

## How to Run

### 1. Run the Full End-to-End Signup Automation

Visible browser window (default):

```bash
python signup_automation_script.py
```

Headless mode (useful for CI):

```bash
python signup_automation_script.py --headless
```

Save step-by-step screenshots to a folder:

```bash
python signup_automation_script.py --screenshots-dir screenshots
```

### 2. Run Validation Tests

```bash
python test_validations.py
```

## Test Data & Accounts Used

Because the backend enforces unique email addresses and phone numbers (and validates `+977` mobile prefixes), each run generates fresh test data dynamically:

- **Email:** Dynamically provisioned disposable address via `api.mail.tm` (e.g., `qa_p95ztes5zf@euploading.com` used in the recorded verification run).
- **Phone Number:** Dynamically generated 10-digit Nepal mobile number with a valid carrier prefix (`984`, `985`, `986`, `980`, `981`, or `982`), e.g., `+977 9869705758`.
- **Default Test Password:** `QaPartner@2026`
- **Agency Name:** `Everest Global Education <3-digit suffix>` (e.g., `Everest Global Education 546`)
- **Uploaded Documents:** `sample_docs/company_registration.pdf` and `sample_docs/educational_certificate.pdf`

## Notes & Observations from Testing

- **Rate Limiting:** Submitting `/api/tempuser/` repeatedly within a few minutes from the same IP can return HTTP `429 (Too Many Requests)`. Wait 1–2 minutes between consecutive end-to-end runs if that happens.
- **Website Field Format (Step 2):** The UI prepends `https://` visually and rejects inputs that include `https://`, so the script passes the domain (`www.everestglobal.com`).
- **UI Typo Observed (Step 3):** The fourth service checkbox is labeled `Test Prepration` on the live site.
