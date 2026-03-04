import requests
import os
import logging
from dotenv import load_dotenv

load_dotenv()

logger = logging.getLogger(__name__)

class WhiteboxAPIClient:
    def __init__(self):
        self.base_url = os.getenv("API_BASE_URL", "https://whitebox-learning.com").rstrip('/')
        self.email = os.getenv("API_EMAIL")
        self.password = os.getenv("API_PASSWORD")
        self.token = None
        self._authenticate()

    def _authenticate(self):
        """Authenticates using OAuth2 Password Flow (Form Data)."""
        try:
            logger.info(f"Authenticating with {self.base_url}...")
            # The endpoint is /login based on the shared router code
            auth_url = f"{self.base_url}/login" 
            
            # FastAPI OAuth2PasswordRequestForm expects form-data, not JSON
            payload = {
                "username": self.email,
                "password": self.password
            }
            
            response = requests.post(auth_url, data=payload)
            response.raise_for_status()
            
            data = response.json()
            self.token = data.get("access_token")
            
            if not self.token:
                logger.error("Authentication succeeded but access_token was missing.")
            else:
                logger.info("Authentication successful.")
        except Exception as e:
            logger.error(f"Authentication failed: {e}")
            if hasattr(e, 'response') and e.response is not None:
                logger.error(f"Server Response: {e.response.text}")

    def get_headers(self):
        return {
            "Authorization": f"Bearer {self.token}",
            "Content-Type": "application/json"
        }

    def fetch_leads(self, search=None, filters=None):
        """Wraps GET /potential-leads"""
        try:
            url = f"{self.base_url}/potential-leads"
            params = {}
            if search: params['search'] = search
            if filters: params['filters'] = filters
            
            response = requests.get(url, params=params, headers=self.get_headers())
            response.raise_for_status()
            return response.json()
        except Exception as e:
            logger.error(f"Error fetching leads: {e}")
            return []

    def update_lead(self, lead_id, data):
        """Wraps PUT /potential-leads/{lead_id}"""
        try:
            url = f"{self.base_url}/potential-leads/{lead_id}"
            response = requests.put(url, json=data, headers=self.get_headers())
            response.raise_for_status()
            return response.json()
        except Exception as e:
            logger.error(f"Error updating lead {lead_id}: {e}")
            return None

    def get_leads_by_status(self, connection_status=None, message_status=None):
        """Utility to filter leads by their status via the API."""
        # This assumes your /potential-leads GET supports filters string format
        # e.g. "outreach_connection_status:sent"
        filter_str = []
        if connection_status:
            filter_str.append(f"outreach_connection_status:{connection_status}")
        if message_status:
            filter_str.append(f"outreach_message_status:{message_status}")
        
        return self.fetch_leads(filters=",".join(filter_str))
