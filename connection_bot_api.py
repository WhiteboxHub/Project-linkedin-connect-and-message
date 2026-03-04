import logging
import yaml
import os
import sys
from utils.api_client import WhiteboxAPIClient
from utils.bot_logic import LinkedInConnector

def main():
    os.makedirs('logs', exist_ok=True)
    
    # Logging setup
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler('logs/connection_bot.log', encoding='utf-8'),
            logging.StreamHandler(sys.stdout)
        ]
    )
    logger = logging.getLogger(__name__)

    # Initialize API Client
    api = WhiteboxAPIClient()

    # Load config for batch size
    try:
        with open("config.yaml", "r", encoding='utf-8') as f:
            config = yaml.safe_load(f) or {}
    except Exception:
        config = {}
    
    batch_size = config.get("CONNECTION_BATCH_SIZE", 2)

    # Load LinkedIn accounts
    try:
        with open("credentials/accounts.yaml", "r", encoding='utf-8') as f:
            accounts = yaml.safe_load(f).get("accounts", [])
    except Exception as e:
        logger.error(f"Error loading accounts: {e}")
        return

    if not accounts: return
    acc = accounts[0]
    username = acc.get('username')
    password = acc.get('password')
    chrome_profile = acc.get('chrome_profile', 'Default')

    # Fetch leads from API with 'not_sent' status
    response = api.get_leads_by_status(connection_status="not_sent")
    
    # Handle dict response (common in FastAPI with metadata)
    if isinstance(response, dict):
        leads = response.get('data') or response.get('results') or response.get('leads') or []
    else:
        leads = response or []

    leads = leads[:batch_size]

    if not leads:
        logger.info("No leads with 'not_sent' status found via API.")
        return

    logger.info(f"Found {len(leads)} leads to connect via API.")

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
                logger.warning(f"Lead {full_name} has no linkedin_id. Skipping.")
                continue

            profile_url = li_id if li_id.startswith('http') else f"https://www.linkedin.com/in/{li_id}"
            logger.info(f"Processing lead: {full_name} ({profile_url})")
            
            result = bot.send_connection(profile_url)
            
            if result == 'sent':
                logger.info(f"Success. Updating API for {full_name}")
                api.update_lead(lead_id, {"outreach_connection_status": "sent"})
            elif result == 'connected':
                logger.info(f"{full_name} already connected. Updating status to accepted.")
                api.update_lead(lead_id, {"outreach_connection_status": "accepted"})
            elif result == 'pending':
                api.update_lead(lead_id, {"outreach_connection_status": "sent"})
            else:
                logger.warning(f"Failed to send to {full_name}")

    except Exception as e:
        logger.error(f"Fatal error in connection bot: {e}", exc_info=True)
    finally:
        bot.close()

if __name__ == "__main__":
    main()
