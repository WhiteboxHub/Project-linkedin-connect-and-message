import mysql.connector
from mysql.connector import Error
import logging
import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

logger = logging.getLogger(__name__)

def get_db_connection():
    """Create and return database connection using environment variables"""
    try:
        connection = mysql.connector.connect(
            host=os.getenv('DB_HOST', 'localhost'),
            database=os.getenv('DB_NAME', 'whitebox_learning'),
            user=os.getenv('DB_USER', 'root'),
            password=os.getenv('DB_PASSWORD', 'Reddy@123!'),
            autocommit=True
        )
        return connection
    except Error as e:
        logger.error(f"Database connection error: {e}")
        return None

def get_leads_for_connection(limit=20):
    """Fetch leads where connection status is 'not_sent'"""
    try:
        conn = get_db_connection()
        if not conn: return []
        
        cursor = conn.cursor(dictionary=True)
        query = "SELECT * FROM potential_leads WHERE outreach_connection_status = 'not_sent' LIMIT %s"
        cursor.execute(query, (limit,))
        leads = cursor.fetchall()
        cursor.close()
        conn.close()
        return leads
    except Exception as e:
        logger.error(f"Error fetching leads for connection: {e}")
        return []

def update_connection_status(lead_id, status):
    """Update outreach_connection_status for a lead"""
    try:
        conn = get_db_connection()
        if not conn: return False
        
        cursor = conn.cursor()
        query = "UPDATE potential_leads SET outreach_connection_status = %s WHERE id = %s"
        cursor.execute(query, (status, lead_id))
        conn.commit()
        cursor.close()
        conn.close()
        return True
    except Exception as e:
        logger.error(f"Error updating connection status for lead {lead_id}: {e}")
        return False

def get_leads_for_messaging(limit=20):
    """Fetch leads where connection status is 'accepted' and message status is 'not_sent'"""
    try:
        conn = get_db_connection()
        if not conn: return []
        
        cursor = conn.cursor(dictionary=True)
        query = """
            SELECT * FROM potential_leads 
            WHERE outreach_connection_status = 'accepted' 
            AND outreach_message_status = 'not_sent' 
            LIMIT %s
        """
        cursor.execute(query, (limit,))
        leads = cursor.fetchall()
        cursor.close()
        conn.close()
        return leads
    except Exception as e:
        logger.error(f"Error fetching leads for messaging: {e}")
        return []

def update_message_status(lead_id, status):
    """Update outreach_message_status for a lead"""
    try:
        conn = get_db_connection()
        if not conn: return False
        
        cursor = conn.cursor()
        query = "UPDATE potential_leads SET outreach_message_status = %s WHERE id = %s"
        cursor.execute(query, (status, lead_id))
        conn.commit()
        cursor.close()
        conn.close()
        return True
    except Exception as e:
        logger.error(f"Error updating message status for lead {lead_id}: {e}")
        return False

def update_accepted_leads(linkedin_ids):
    """
    Bulk update connection status to 'accepted' ONLY for leads that were previously 'sent'.
    This ensures we only track leads currently in our pipeline.
    """
    if not linkedin_ids: return True
    
    try:
        conn = get_db_connection()
        if not conn: return False
        
        cursor = conn.cursor()
        # Create the comma-separated placeholders for the IN clause
        placeholders = ', '.join(['%s'] * len(linkedin_ids))
        
        # We only update leads that are currently 'sent' to 'accepted'
        # This prevents us from accidentally re-processing or incorrectly tagging other leads
        query = f"""
            UPDATE potential_leads 
            SET outreach_connection_status = 'accepted' 
            WHERE outreach_connection_status = 'sent' 
            AND linkedin_id IN ({placeholders})
        """
        
        cursor.execute(query, tuple(linkedin_ids))
        updated_count = cursor.rowcount
        conn.commit()
        
        cursor.close()
        conn.close()
        
        logger.info(f"Summary: Scraped {len(linkedin_ids)} connections. DB Match & Updated: {updated_count} leads to 'accepted'")
        return True
    except Exception as e:
        logger.error(f"Error bulk updating accepted leads: {e}")
        return False
