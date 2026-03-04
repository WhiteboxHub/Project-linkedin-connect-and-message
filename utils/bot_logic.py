import random
import time
import logging
import yaml
import sys
import os
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait
from selenium.common.exceptions import (
    WebDriverException, 
    TimeoutException,
    NoSuchElementException,
    ElementClickInterceptedException,
    StaleElementReferenceException
)

# Utils
from utils.browser import setup_browser

logger = logging.getLogger(__name__)

def human_sleep(min_sec=3, max_sec=7):
    base = random.uniform(min_sec, max_sec)
    chunks = random.randint(3, 6)
    for _ in range(chunks):
        sleep_time = (base / chunks) + random.uniform(-0.1, 0.1)
        time.sleep(max(0.01, sleep_time))

def human_type(element, text, min_delay=0.03, max_delay=0.1):
    for char in text:
        element.send_keys(char)
        time.sleep(random.uniform(min_delay, max_delay))

class LinkedInConnector:
    def __init__(self, username, password, chrome_profile):
        self.username = username
        self.password = password
        self.chrome_profile = chrome_profile
        self.driver = None
        self.wait = None
        self.sent_count = 0

    def start_browser(self):
        self.driver, self.wait = setup_browser(self.chrome_profile)

    def login(self):
        try:
            self.driver.get("https://www.linkedin.com/feed/")
            human_sleep(3, 5)
            if "feed" in self.driver.current_url and "login" not in self.driver.current_url:
                return True
            
            self.driver.get("https://www.linkedin.com/login")
            human_sleep(2, 4)
            u = self.wait.until(EC.presence_of_element_located((By.ID, "username")))
            human_type(u, self.username)
            p = self.driver.find_element(By.ID, "password")
            human_type(p, self.password)
            self.driver.find_element(By.XPATH, "//button[@type='submit']").click()
            human_sleep(5, 8)
            return "feed" in self.driver.current_url
        except:
            return False

    def check_status(self):
        try:
            page_source = self.driver.page_source
            if "Remove your connection" in page_source or "Remove Connection" in page_source:
                return 'connected'
            
            pending_selectors = [
                "//section[@data-member-id]//button[contains(., 'Pending')]",
                "//button[contains(@aria-label, 'Pending')]"
            ]
            for sel in pending_selectors:
                if self.driver.find_elements(By.XPATH, sel):
                    return 'pending'
            
            return 'can_connect'
        except:
            return 'unknown'

    def find_connect_button(self):
        """Find Connect button with robust selectors and 'More' dropdown fallback."""
        logger.info("[CONNECT_BTN] Searching for Connect button...")

        # STEP 1: Direct Button Search (Main Profile Section)
        # We target the primary action button that explicitly says 'Connect'
        direct_selectors = [
            "//section[@data-member-id]//button[contains(@class, 'artdeco-button--primary')][.//span[text()='Connect']]",
            "//section[@data-member-id]//button[contains(@class, 'artdeco-button--primary')][contains(@aria-label, 'Connect')]",
            "//section[@data-member-id]//button[contains(@class, 'artdeco-button--primary')][contains(., 'Connect')]",
            "//button[contains(@class, 'artdeco-button--primary')][contains(@aria-label, 'Connect')][not(ancestor::aside)]"
        ]
        
        for sel in direct_selectors:
            try:
                btns = self.driver.find_elements(By.XPATH, sel)
                for b in btns:
                    if b.is_displayed() and b.is_enabled():
                        logger.info(f"[CONNECT_BTN] Found direct button with: {sel}")
                        return b
            except:
                continue
        
        # STEP 2: Check "More" Dropdown
        logger.info("[CONNECT_BTN] Direct button not found, checking 'More' dropdown...")
        try:
            more_selectors = [
                "//section[@data-member-id]//button[contains(., 'More')]",
                "//section[@data-member-id]//button[contains(@aria-label, 'More')]",
                "//button[contains(@aria-label, 'More actions')][not(ancestor::aside)]"
            ]
            
            more_btn = None
            for sel in more_selectors:
                try:
                    btns = self.driver.find_elements(By.XPATH, sel)
                    for b in btns:
                        if b.is_displayed():
                            more_btn = b
                            break
                    if more_btn: break
                except: continue
            
            if more_btn:
                logger.info("[CONNECT_BTN] Opening 'More' dropdown...")
                self.driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", more_btn)
                human_sleep(0.5, 1)
                self.driver.execute_script("arguments[0].click();", more_btn)
                human_sleep(2, 3)
                
                # Search for Connect in the dropdown (Case-insensitive)
                # We look for any element containing 'connect' regardless of case
                xpath_connect = "//*[contains(translate(., 'ABCDEFGHIJKLMNOPQRSTUVWXYZ', 'abcdefghijklmnopqrstuvwxyz'), 'connect')]"
                dropdown_items = self.driver.find_elements(By.XPATH, f"//div[contains(@class, 'artdeco-dropdown__content')]//div[@role='button' or @role='menuitem']{xpath_connect}")
                
                for item in dropdown_items:
                    if item.is_displayed():
                        logger.info(f"[CONNECT_BTN] Found 'Connect' inside dropdown")
                        return item
            else:
                logger.warning("[CONNECT_BTN] 'More' button not found")
        except Exception as e:
            logger.error(f"[CONNECT_BTN] Error in 'More' dropdown logic: {e}")
            
        return None

    def send_connection(self, url):
        try:
            self.driver.get(url)
            human_sleep(5, 8)
            status = self.check_status()
            if status in ['connected', 'pending']:
                return status
            
            btn = self.find_connect_button()
            if not btn: return 'failed'
            
            self.driver.execute_script("arguments[0].click();", btn)
            human_sleep(2, 4)
            
            # Modal handling
            try:
                # Check for "How do you know"
                if self.driver.find_elements(By.XPATH, "//h2[contains(., 'How do you know')]"):
                    other = self.driver.find_element(By.XPATH, "//button[contains(., 'Other')]")
                    self.driver.execute_script("arguments[0].click();", other)
                    human_sleep(1, 2)
                    self.driver.find_element(By.XPATH, "//button[contains(., 'Connect')]").click()
                    human_sleep(1, 2)
            except:
                pass

            send = None
            send_selectors = [
                "//button[contains(., 'Send without a note')]",
                "//button[@aria-label='Send now']",
                "//button[.//span[text()='Send']]"
            ]
            for s in send_selectors:
                try:
                    el = self.driver.find_element(By.XPATH, s)
                    if el.is_displayed():
                        send = el
                        break
                except: continue
            
            if send:
                self.driver.execute_script("arguments[0].click();", send)
                human_sleep(2, 4)
                self.sent_count += 1
                return 'sent'
            
            return 'failed'
        except Exception as e:
            logger.error(f"Error sending to {url}: {e}")
            return 'failed'

    def get_accepted_connections(self, max_scrolls=20):
        """Scrape My Network connections with defensive checks for bot detection/redirects."""
        try:
            url = "https://www.linkedin.com/mynetwork/invite-connect/connections/"
            logger.info(f"[TRACKER] Navigating to: {url}")
            self.driver.get(url)
            human_sleep(5, 8)
            
            # DEFENSIVE CHECK: Did we get redirected?
            current_url = self.driver.current_url
            logger.info(f"[TRACKER] Current URL: {current_url}")
            
            if "login" in current_url or "checkpoint" in current_url or "challenge" in current_url:
                logger.error("[TRACKER] DETECTION ALERT: LinkedIn redirected to a login or verification page.")
                return []

            scraped_ids = set()
            no_new_data_count = 0
            
            for i in range(max_scrolls):
                ids_before = len(scraped_ids)
                
                # BROAD SELECTOR: Look for any link that looks like a profile
                # We target links that go to /in/ and are not just 'Settings' or 'Help'
                potential_links = self.driver.find_elements(By.XPATH, "//a[contains(@href, '/in/') and not(contains(@href, 'ACoAA'))]")
                
                # Filter for links that are likely actual profile cards (usually have a name or image)
                connection_links = []
                for link in potential_links:
                    try:
                        href = link.get_attribute("href")
                        if href and "/in/" in href:
                             li_id = href.split('?')[0].rstrip('/').split('/')[-1]
                             if li_id and len(li_id) > 2:
                                 connection_links.append(link)
                                 scraped_ids.add(li_id)
                    except: continue

                ids_after = len(scraped_ids)
                logger.info(f"[TRACKER] Loop {i+1}: {ids_after} unique connections identified.")

                # Scroll logic
                if connection_links:
                    # Scroll to the very last element to trigger lazy load
                    last_el = connection_links[-1]
                    try:
                        logger.info(f"[TRACKER] Triggering lazy load (Step {i+1}/{max_scrolls})...")
                        self.driver.execute_script("arguments[0].scrollIntoView({block: 'end', behavior: 'smooth'});", last_el)
                        human_sleep(2, 4)
                        # Add a series of small scrolls to ensure the dynamic loading threshold is hit
                        for _ in range(5):
                            self.driver.execute_script("window.scrollBy(0, 300);")
                            time.sleep(0.5)
                        human_sleep(1, 2)
                    except:
                        break
                
                # Check if we actually found anything new
                if ids_after > ids_before:
                    no_new_data_count = 0 # Reset
                else:
                    no_new_data_count += 1
                
                # If we've scrolled 4 times and found nothing new, we've likely hit the bottom
                if no_new_data_count >= 4:
                    logger.info("[TRACKER] List bottom detected (no new data after 4 scrolls).")
                    break

            final_list = list(scraped_ids)
            logger.info(f"[TRACKER] SCRAPE COMPLETE: Found {len(final_list)} unique IDs.")
            return final_list
        except Exception as e:
            logger.error(f"[TRACKER] Unexpected error during scraping: {e}")
            return []

    def send_message(self, url, message):
        """Send a message to an accepted connection."""
        try:
            self.driver.get(url)
            human_sleep(5, 8)
            
            status = self.check_status()
            if status != 'connected':
                logger.warning(f"Not connected to {url}. Skipping message.")
                return 'not_connected'
            
            # Find Message button
            msg_btn = None
            selectors = [
                 "//section[@data-member-id]//button[.//span[text()='Message']]",
                 "//button[contains(@class, 'artdeco-button--primary')][contains(@aria-label, 'Message')]"
            ]
            for sel in selectors:
                try:
                    btns = self.driver.find_elements(By.XPATH, sel)
                    for b in btns:
                        if b.is_displayed():
                            msg_btn = b
                            break
                    if msg_btn: break
                except: continue
                
            if not msg_btn:
                logger.warning(f"Message button not found for {url}")
                return 'failed'
                
            self.driver.execute_script("arguments[0].click();", msg_btn)
            human_sleep(2, 4)
            
            # Find message box
            try:
                msg_box = self.wait.until(EC.presence_of_element_located((By.XPATH, "//div[@role='textbox']")))
                msg_box.clear()
                human_type(msg_box, message)
                human_sleep(1, 2)
                
                # Send button
                self.driver.find_element(By.XPATH, "//button[contains(@class, 'msg-form__send-button') or @type='submit']").click()
                human_sleep(2, 4)
                return 'sent'
            except:
                return 'failed'
        except Exception as e:
                logger.error(f"Error sending message to {url}: {e}")
                return 'failed'

    def close(self):
        if self.driver: self.driver.quit()
