import argparse
import os
import random
import sys
import time
from pathlib import Path

from selenium import webdriver
from selenium.common.exceptions import TimeoutException
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.action_chains import ActionChains
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

from temp_mail import create_inbox, wait_for_otp

BASE_URL = "https://authorized-partner.vercel.app"
DOCS_DIR = Path(__file__).resolve().parent / "sample_docs"


def generate_nepal_phone():
    # Site validates against real Nepal mobile prefixes via /api/validate-mobile-number/
    prefix = random.choice(["984", "985", "986", "980", "981", "982"])
    return f"{prefix}{random.randint(1000000, 9999999)}"


def build_driver(headless=False):
    opts = Options()
    if headless:
        opts.add_argument("--headless=new")
    opts.add_argument("--window-size=1440,900")
    opts.add_argument("--disable-gpu")
    opts.add_argument("--no-sandbox")
    driver = webdriver.Chrome(options=opts)
    driver.implicitly_wait(2)
    return driver


def snap(driver, out_dir, name):
    if out_dir:
        out_dir.mkdir(parents=True, exist_ok=True)
        driver.save_screenshot(str(out_dir / f"{name}.png"))


def click_button(driver, wait, text):
    locator = (By.XPATH, f"//button[normalize-space()='{text}']")
    btn = wait.until(EC.element_to_be_clickable(locator))
    driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", btn)
    btn.click()


def select_popover_options(driver, wait, combobox_xpath, options_to_pick):
    trigger = wait.until(EC.element_to_be_clickable((By.XPATH, combobox_xpath)))
    driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", trigger)
    trigger.click()
    time.sleep(0.6)

    for target in options_to_pick:
        picked = driver.execute_script(
            """
            const wanted = arguments[0].toLowerCase();
            const popover = document.querySelector('[data-radix-popper-content-wrapper], [role="dialog"], [role="listbox"]');
            if (!popover) return false;
            const candidates = popover.querySelectorAll('[role="option"], [data-value], label, li, div.cursor-pointer, button');
            for (const el of candidates) {
                if (el.innerText && el.innerText.trim().toLowerCase() === wanted) {
                    el.click();
                    return true;
                }
            }
            return false;
            """,
            target,
        )
        if not picked:
            raise RuntimeError(f"Could not find option '{target}' inside popover")
        time.sleep(0.25)

    # Popover opens upward over the headings; Escape closes it without triggering intercepted clicks
    ActionChains(driver).send_keys(Keys.ESCAPE).perform()
    time.sleep(0.3)


def accept_terms_and_open_signup(driver, wait, shots_dir):
    print("[1/6] Opening home page and navigating to signup...")
    driver.get(BASE_URL)
    get_started = wait.until(
        EC.element_to_be_clickable((By.XPATH, "//a[@href='/register']//button | //a[@href='/register']"))
    )
    snap(driver, shots_dir, "01_landing")
    get_started.click()

    checkbox = wait.until(EC.element_to_be_clickable((By.ID, "remember")))
    checkbox.click()
    time.sleep(0.3)
    snap(driver, shots_dir, "02_terms_accepted")
    click_button(driver, wait, "Continue")


def fill_account_setup(driver, wait, user_data, shots_dir):
    print("[2/6] Filling Step 1 (Account Setup)...")
    wait.until(EC.presence_of_element_located((By.NAME, "firstName")))

    driver.find_element(By.NAME, "firstName").send_keys(user_data["first_name"])
    driver.find_element(By.NAME, "lastName").send_keys(user_data["last_name"])
    driver.find_element(By.NAME, "email").send_keys(user_data["email"])
    driver.find_element(By.NAME, "phoneNumber").send_keys(user_data["phone"])
    driver.find_element(By.NAME, "password").send_keys(user_data["password"])
    driver.find_element(By.NAME, "confirmPassword").send_keys(user_data["password"])

    # Give the background mobile validation call a moment to settle
    time.sleep(1.0)
    snap(driver, shots_dir, "03_step1_account")
    click_button(driver, wait, "Next")


def verify_email_otp(driver, wait, mail_token, shots_dir):
    print("[3/6] Waiting for 6-digit email OTP...")
    try:
        wait.until(EC.presence_of_element_located((By.XPATH, "//button[normalize-space()='Verify Code']")))
    except TimeoutException as exc:
        body_snippet = driver.execute_script("return document.body.innerText.slice(0, 300);")
        raise RuntimeError(f"Did not reach OTP screen. Page text: {body_snippet}") from exc

    otp = wait_for_otp(mail_token, timeout=60)
    print(f"      Received OTP: {otp}")

    otp_input = wait.until(
        EC.presence_of_element_located(
            (By.CSS_SELECTOR, "input[data-input-otp='true'], input[autocomplete='one-time-code'], form input")
        )
    )
    otp_input.click()
    otp_input.send_keys(otp)
    time.sleep(0.3)
    snap(driver, shots_dir, "04_email_otp")
    click_button(driver, wait, "Verify Code")


def fill_agency_details(driver, wait, agency_data, shots_dir):
    print("[4/6] Filling Step 2 (Agency Details)...")
    wait.until(EC.presence_of_element_located((By.NAME, "agency_name")))

    driver.find_element(By.NAME, "agency_name").send_keys(agency_data["name"])
    driver.find_element(By.NAME, "role_in_agency").send_keys(agency_data["role"])
    driver.find_element(By.NAME, "agency_email").send_keys(agency_data["email"])
    # UI already renders the https:// prefix, so enter only the domain
    driver.find_element(By.NAME, "agency_website").send_keys(agency_data["website"])
    driver.find_element(By.NAME, "agency_address").send_keys(agency_data["address"])

    select_popover_options(
        driver,
        wait,
        "//button[@role='combobox' and contains(., 'Region of Operation')]",
        agency_data["regions"],
    )
    snap(driver, shots_dir, "05_step2_agency")
    click_button(driver, wait, "Next")


def fill_professional_experience(driver, wait, exp_data, shots_dir):
    print("[5/6] Filling Step 3 (Professional Experience)...")
    wait.until(EC.presence_of_element_located((By.NAME, "number_of_students_recruited_annually")))

    exp_combo = wait.until(EC.element_to_be_clickable((By.XPATH, "//button[@role='combobox']")))
    exp_combo.click()
    time.sleep(0.4)
    option = wait.until(
        EC.element_to_be_clickable((By.XPATH, f"//div[@role='option' and normalize-space()='{exp_data['years']}']"))
    )
    option.click()
    time.sleep(0.25)

    driver.find_element(By.NAME, "number_of_students_recruited_annually").send_keys(str(exp_data["students_per_year"]))
    driver.find_element(By.NAME, "focus_area").send_keys(exp_data["focus_area"])
    driver.find_element(By.NAME, "success_metrics").send_keys(str(exp_data["success_rate"]))

    for service_label in exp_data["services"]:
        lbl = wait.until(EC.element_to_be_clickable((By.XPATH, f"//label[normalize-space()='{service_label}']")))
        lbl.click()

    snap(driver, shots_dir, "06_step3_experience")
    click_button(driver, wait, "Next")


def fill_verification_and_submit(driver, wait, biz_data, shots_dir):
    print("[6/6] Filling Step 4 (Verification & Preferences) and submitting...")
    wait.until(EC.presence_of_element_located((By.NAME, "business_registration_number")))

    driver.find_element(By.NAME, "business_registration_number").send_keys(biz_data["reg_number"])

    select_popover_options(
        driver,
        wait,
        "//button[@role='combobox' and contains(., 'Preferred Countries')]",
        biz_data["preferred_countries"],
    )

    for inst in biz_data["institution_types"]:
        lbl = wait.until(EC.element_to_be_clickable((By.XPATH, f"//label[normalize-space()='{inst}']")))
        lbl.click()

    if biz_data.get("certification"):
        driver.find_element(By.NAME, "certification_details").send_keys(biz_data["certification"])

    file_inputs = driver.find_elements(By.CSS_SELECTOR, "input[type='file']")
    if len(file_inputs) < 2:
        raise RuntimeError(f"Expected 2 file upload inputs, found {len(file_inputs)}")

    for idx, doc_path in enumerate(biz_data["documents"][:2]):
        if not os.path.exists(doc_path):
            raise FileNotFoundError(f"Sample document missing: {doc_path}")
        file_inputs[idx].send_keys(str(Path(doc_path).resolve()))
        time.sleep(0.5)

    time.sleep(0.8)
    snap(driver, shots_dir, "07_step4_verification")
    click_button(driver, wait, "Submit")


def verify_registration_completed(driver, wait, email, shots_dir):
    wait.until(EC.url_contains("/admin/profile"))
    wait.until(EC.presence_of_element_located((By.XPATH, "//*[contains(text(), 'My Profile')]")))
    time.sleep(1.5)
    snap(driver, shots_dir, "08_profile_completed")

    page_text = driver.execute_script("return document.body.innerText;")
    assert email in page_text, f"Expected registered email {email} on profile page"


def run_signup(headless=False, screenshots_dir=None):
    email, mail_token = create_inbox()
    phone = generate_nepal_phone()

    test_payload = {
        "user": {
            "first_name": "Aarav",
            "last_name": "Sharma",
            "email": email,
            "phone": phone,
            "password": "QaPartner@2026",
        },
        "agency": {
            "name": f"Everest Global Education {random.randint(100, 999)}",
            "role": "Managing Director",
            "email": email,
            "website": "www.everestglobal.com",
            "address": "Putalisadak, Kathmandu, Nepal",
            "regions": ["Australia"],
        },
        "experience": {
            "years": "3 years",
            "students_per_year": 120,
            "focus_area": "Undergraduate admissions to Australia and Canada",
            "success_rate": 92,
            # Note: site currently spells "Test Prepration" in the 4th checkbox label
            "services": ["Career Counseling", "Admission Applications", "Visa Processing"],
        },
        "verification": {
            "reg_number": f"REG-NP-2026-{random.randint(1000, 9999)}",
            "preferred_countries": ["Australia", "Canada"],
            "institution_types": ["Universities", "Colleges"],
            "certification": "ICEF Certified Education Agent",
            "documents": [
                str(DOCS_DIR / "company_registration.pdf"),
                str(DOCS_DIR / "educational_certificate.pdf"),
            ],
        },
    }

    driver = build_driver(headless=headless)
    wait = WebDriverWait(driver, 25)
    started = time.time()

    try:
        accept_terms_and_open_signup(driver, wait, screenshots_dir)
        fill_account_setup(driver, wait, test_payload["user"], screenshots_dir)
        verify_email_otp(driver, wait, mail_token, screenshots_dir)
        fill_agency_details(driver, wait, test_payload["agency"], screenshots_dir)
        fill_professional_experience(driver, wait, test_payload["experience"], screenshots_dir)
        fill_verification_and_submit(driver, wait, test_payload["verification"], screenshots_dir)
        verify_registration_completed(driver, wait, email, screenshots_dir)

        elapsed = round(time.time() - started, 2)
        print("\nSignup flow completed successfully!")
        print(f"  Final URL : {driver.current_url}")
        print(f"  Email     : {email}")
        print(f"  Phone     : +977 {phone}")
        print(f"  Password  : {test_payload['user']['password']}")
        print(f"  Duration  : {elapsed}s")
        return test_payload
    except Exception:
        snap(driver, screenshots_dir, "error_failure")
        raise
    finally:
        driver.quit()


def main():
    parser = argparse.ArgumentParser(description="End-to-end signup automation for Authorized Partner")
    parser.add_argument("--headless", action="store_true", help="Run Chrome in headless mode")
    parser.add_argument("--screenshots-dir", type=Path, default=None, help="Optional folder to save step screenshots")
    args = parser.parse_args()

    try:
        run_signup(headless=args.headless, screenshots_dir=args.screenshots_dir)
    except Exception as exc:
        print(f"\nSignup automation failed: {exc}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
