import time
import unittest
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

from signup_automation_script import BASE_URL, build_driver, click_button


class SignupValidationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.driver = build_driver(headless=True)
        cls.wait = WebDriverWait(cls.driver, 20)

    @classmethod
    def tearDownClass(cls):
        cls.driver.quit()

    def test_01_terms_gate_blocks_unchecked_continue(self):
        self.driver.get(f"{BASE_URL}/register")
        checkbox = self.wait.until(EC.presence_of_element_located((By.ID, "remember")))
        self.assertEqual(checkbox.get_attribute("aria-checked"), "false")

        continue_btn = self.driver.find_element(By.XPATH, "//button[normalize-space()='Continue']")
        self.assertIn("cursor-not-allowed", continue_btn.get_attribute("class"))
        continue_btn.click()
        time.sleep(0.5)
        self.assertNotIn("step=setup", self.driver.current_url)

    def test_02_step1_rejects_invalid_nepal_phone_prefix(self):
        self.driver.get(f"{BASE_URL}/register")
        self.wait.until(EC.element_to_be_clickable((By.ID, "remember"))).click()
        time.sleep(0.2)
        click_button(self.driver, self.wait, "Continue")

        self.wait.until(EC.presence_of_element_located((By.NAME, "firstName")))
        self.driver.find_element(By.NAME, "firstName").send_keys("Aarav")
        self.driver.find_element(By.NAME, "lastName").send_keys("Sharma")
        self.driver.find_element(By.NAME, "email").send_keys("invalid.phone.check@example.com")
        # 12345 is not a valid 10-digit Nepal mobile number
        self.driver.find_element(By.NAME, "phoneNumber").send_keys("12345")
        self.driver.find_element(By.NAME, "password").send_keys("QaPartner@2026")
        self.driver.find_element(By.NAME, "confirmPassword").send_keys("QaPartner@2026")

        time.sleep(2.0)
        click_button(self.driver, self.wait, "Next")
        err = self.wait.until(
            EC.presence_of_element_located((By.XPATH, "//*[contains(translate(text(), 'PHONE', 'phone'), 'phone')]"))
        )
        # Verify we remained on setup step and a phone validation message is shown
        self.assertIn("step=setup", self.driver.current_url)
        body = self.driver.execute_script("return document.body.innerText;")
        self.assertRegex(body.lower(), r"valid phone|phone number")

    def test_03_step1_rejects_mismatched_passwords(self):
        self.driver.get(f"{BASE_URL}/register?step=setup")
        self.wait.until(EC.presence_of_element_located((By.NAME, "firstName")))
        self.driver.find_element(By.NAME, "firstName").send_keys("Aarav")
        self.driver.find_element(By.NAME, "lastName").send_keys("Sharma")
        self.driver.find_element(By.NAME, "email").send_keys("mismatch.check@example.com")
        self.driver.find_element(By.NAME, "phoneNumber").send_keys("9841234567")
        self.driver.find_element(By.NAME, "password").send_keys("QaPartner@2026")
        self.driver.find_element(By.NAME, "confirmPassword").send_keys("Different@2026")

        click_button(self.driver, self.wait, "Next")
        time.sleep(0.5)
        self.assertIn("step=setup", self.driver.current_url)


if __name__ == "__main__":
    unittest.main(verbosity=2)
