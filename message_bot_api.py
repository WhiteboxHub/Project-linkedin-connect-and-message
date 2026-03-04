import logging
import yaml
import os
import sys
import random
import time
from utils.api_client import WhiteboxAPIClient
from utils.bot_logic import LinkedInConnector

def main():
    os.makedirs('logs', exist_ok=True)
    
    # Logging setup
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

    # Initialize API Client
    api = WhiteboxAPIClient()

    # Load LinkedIn accounts
    try:
        with open("credentials/accounts.yaml", "r", encoding='utf-8') as f:
            accounts = yaml.safe_load(f).get("accounts", [])
    except Exception as e:
        logger.error(f"Error loading accounts: {e}")
        return

    if not accounts: return
    acc = accounts[0]
    bot = LinkedInConnector(acc.get('username'), acc.get('password'), acc.get('chrome_profile', 'Default'))

    # Fetch 'accepted' leads who haven't been messaged yet
    response = api.get_leads_by_status(connection_status="accepted", message_status="not_sent")
    if isinstance(response, dict):
        leads = response.get('data') or response.get('results') or response.get('leads') or []
    else:
        leads = response or []
    
    # Limit to batch size
    leads = leads[:batch_size]

    if not leads:
        logger.info("No leads ready for messaging.")
        return

    try:
        bot.start_browser()
        if not bot.login(): return

        for lead in leads:
            lead_id = lead['id']
            full_name = lead['full_name']
            li_id = lead['linkedin_id']
            
            if not li_id: continue
            
            profile_url = li_id if li_id.startswith('http') else f"https://www.linkedin.com/in/{li_id}"
            first_name = full_name.split(' ')[0]
            message = outreach_msg_template.replace("{name}", first_name)
            
            logger.info(f"Sending message to: {full_name}")
            result = bot.send_message(profile_url, message)
            
            if result == 'sent':
                # Update status via API
                api.update_lead(lead_id, {"outreach_message_status": "sent"})
                logger.info(f"Updated status for {full_name}")
            
            time.sleep(random.uniform(10, 20))

    except Exception as e:
        logger.error(f"Fatal error in message bot: {e}", exc_info=True)
    finally:
        bot.close()

if __name__ == "__main__":
    main()
