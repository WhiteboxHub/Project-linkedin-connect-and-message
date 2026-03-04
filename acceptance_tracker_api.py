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
            logging.FileHandler('logs/acceptance_tracker.log', encoding='utf-8'),
            logging.StreamHandler(sys.stdout)
        ]
    )
    logger = logging.getLogger(__name__)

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

    try:
        bot.start_browser()
        if not bot.login(): return

        # Scrape connections from LinkedIn
        accepted_li_ids = bot.get_accepted_connections()
        
        if accepted_li_ids:
            logger.info(f"Scraped {len(accepted_li_ids)} IDs. Syncing with API...")
            
            # 1. Fetch leads currently in 'sent' status via API
            response = api.get_leads_by_status(connection_status="sent")
            if isinstance(response, dict):
                sent_leads = response.get('data') or response.get('results') or response.get('leads') or []
            else:
                sent_leads = response or []
            
            update_count = 0
            for lead in sent_leads:
                db_li_id = lead.get('linkedin_id')
                if db_li_id in accepted_li_ids:
                    # 2. Update status via API
                    lead_id = lead.get('id')
                    api.update_lead(lead_id, {"outreach_connection_status": "accepted"})
                    update_count += 1
            
            logger.info(f"API Sync Complete. Updated {update_count} leads to 'accepted'.")
        else:
            logger.info("No connections found on LinkedIn.")

    except Exception as e:
        logger.error(f"Fatal error in tracker: {e}", exc_info=True)
    finally:
        bot.close()

if __name__ == "__main__":
    main()
