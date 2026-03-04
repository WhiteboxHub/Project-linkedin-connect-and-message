import logging
import yaml
import os
import sys
from utils.db import update_accepted_leads
from utils.bot_logic import LinkedInConnector

def main():
    os.makedirs('logs', exist_ok=True)
    
    # Logging setup (inside main to ensure 'logs' exists)
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler('logs/acceptance_tracker.log', encoding='utf-8'),
            logging.StreamHandler(sys.stdout)
        ]
    )
    logger = logging.getLogger(__name__)

    # Load accounts
    try:
        with open("credentials/accounts.yaml", "r", encoding='utf-8') as f:
            accounts = yaml.safe_load(f).get("accounts", [])
    except Exception as e:
        logger.error(f"Error loading accounts: {e}")
        return

    if not accounts: return

    # Use first account
    acc = accounts[0]
    username = acc.get('username')
    password = acc.get('password')
    chrome_profile = acc.get('chrome_profile', 'Default')

    logger.info(f"Using account: {username}")

    bot = LinkedInConnector(username, password, chrome_profile)
    try:
        bot.start_browser()
        if not bot.login(): return

        # Scrape connections
        accepted_li_ids = bot.get_accepted_connections()
        
        if accepted_li_ids:
            logger.info(f"Found {len(accepted_li_ids)} connections. Updating DB...")
            update_accepted_leads(accepted_li_ids)
        else:
            logger.info("No connections found.")

    except Exception as e:
        logger.error(f"Fatal error in tracker run: {e}", exc_info=True)
    finally:
        bot.close()

if __name__ == "__main__":
    main()
