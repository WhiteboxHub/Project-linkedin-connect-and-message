import logging
import yaml
import os
import sys
from utils.db import get_leads_for_connection, update_connection_status
from utils.bot_logic import LinkedInConnector

def main():
    os.makedirs('logs', exist_ok=True)
    
    # Logging setup (inside main to ensure 'logs' exists)
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler('logs/connection_bot.log', encoding='utf-8'),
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

    if not accounts:
        logger.error("No accounts found in accounts.yaml")
        return

    # Select single account (for now)
    acc = accounts[0]
    username = acc.get('username')
    password = acc.get('password')
    chrome_profile = acc.get('chrome_profile', 'Default')

    logger.info(f"Using account: {username}")

    # Fetch leads
    leads = get_leads_for_connection(limit=20)
    if not leads:
        logger.info("No leads with 'not_sent' status found.")
        return

    logger.info(f"Found {len(leads)} leads to connect.")

    # Start bot
    bot = LinkedInConnector(username, password, chrome_profile)
    try:
        bot.start_browser()
        if not bot.login():
            logger.error("Login failed. Aborting.")
            return

        for lead in leads:
            lead_id = lead['id']
            full_name = lead['full_name']
            li_id = lead['linkedin_id']
            
            if not li_id:
                logger.warning(f"Lead {full_name} (ID: {lead_id}) has no linkedin_id. Skipping.")
                continue

            # Check if li_id is a URL or just a username
            profile_url = li_id if li_id.startswith('http') else f"https://www.linkedin.com/in/{li_id}"
            
            logger.info(f"Processing lead: {full_name} ({profile_url})")
            
            result = bot.send_connection(profile_url)
            
            if result == 'sent':
                logger.info(f"Successfully sent connection to {full_name}")
                update_connection_status(lead_id, 'sent')
            elif result == 'connected':
                logger.info(f"{full_name} is already connected.")
                update_connection_status(lead_id, 'accepted')
            elif result == 'pending':
                logger.info(f"Connection for {full_name} is already pending.")
                update_connection_status(lead_id, 'sent')
            else:
                logger.warning(f"Failed to send connection to {full_name}")
                # We could mark it as failed or just leave it 'not_sent' to retry later.
                # The user's simplified plan just says "sent".
                # update_connection_status(lead_id, 'failed')
                pass

    except Exception as e:
        logger.error(f"Fatal error in bot run: {e}", exc_info=True)
    finally:
        bot.close()

if __name__ == "__main__":
    main()
