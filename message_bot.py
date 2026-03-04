import logging
import yaml
import os
import sys
import random
import time
from utils.db import get_leads_for_messaging, update_message_status
from utils.bot_logic import LinkedInConnector

def main():
    os.makedirs('logs', exist_ok=True)
    
    # Logging setup (inside main to ensure 'logs' exists)
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler('logs/message_bot.log', encoding='utf-8'),
            logging.StreamHandler(sys.stdout)
        ]
    )
    logger = logging.getLogger(__name__)
    
    # Load config
    try:
        with open("config.yaml", "r", encoding='utf-8') as f:
            config = yaml.safe_load(f) or {}
    except Exception:
        config = {}
        
    outreach_msg_template = config.get("OUTREACH_MESSAGE", "Hi {name}, thanks for connecting!")
    batch_size = config.get("MESSAGE_BATCH_SIZE", 20)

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

    # Fetch leads to message
    leads = get_leads_for_messaging(limit=batch_size)
    if not leads:
        logger.info("No 'accepted' leads with 'not_sent' message status found.")
        return

    logger.info(f"Found {len(leads)} leads to message.")

    bot = LinkedInConnector(username, password, chrome_profile)
    try:
        bot.start_browser()
        if not bot.login(): return

        for lead in leads:
            lead_id = lead['id']
            full_name = lead['full_name']
            li_id = lead['linkedin_id']
            
            if not li_id: continue

            profile_url = li_id if li_id.startswith('http') else f"https://www.linkedin.com/in/{li_id}"
            
            # Personalize message
            first_name = full_name.split(' ')[0]
            message = outreach_msg_template.replace("{name}", first_name)
            
            logger.info(f"Sending message to: {full_name} ({profile_url})")
            
            result = bot.send_message(profile_url, message)
            
            if result == 'sent':
                logger.info(f"Successfully sent message to {full_name}")
                update_message_status(lead_id, 'sent')
            elif result == 'not_connected':
                 logger.warning(f"Connection lost with {full_name}. Skipping.")
                 # Maybe mark as 'sent' in connection_status to re-track?
                 # For now just skip.
            else:
                logger.warning(f"Failed to send message to {full_name}")
            
            # Delay between messages
            time.sleep(random.uniform(10, 20))

    except Exception as e:
        logger.error(f"Fatal error in messaging bot: {e}", exc_info=True)
    finally:
        bot.close()

if __name__ == "__main__":
    main()
