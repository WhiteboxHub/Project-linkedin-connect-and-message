# LinkedIn Potential Lead - Hybrid Automation

This project implements a **Semi-Automated Hybrid Flow** for LinkedIn outreach. It leverages manual effort for initial connection requests (the highest risk activity) and automates the tracking of acceptances and follow-up messaging. It supports both direct Database access and Production API access.

##  The Workflow

1.  **Manual Connection**: You manually send connection requests on LinkedIn.
2.  **Frontend Mark**: You mark those leads as `sent` in your Lead Management frontend (setting `outreach_connection_status = 'sent'`).
3.  **Acceptance Tracking**: Run the tracker script to scrape your new connections. If a lead has accepted, the DB/API is updated to `accepted`.
4.  **Auto Messaging**: Run the messaging script to send personalized follow-up messages to all `accepted` leads.

---

##  Project Structure

### Automation Scripts (Dual Support)
- **Direct Database Versions**:
    - `connection_bot.py`: Connects with leads marked `not_sent` in local DB.
    - `acceptance_tracker.py`: Scrapes new connections and updates local DB.
    - `message_bot.py`: Sends messages to `accepted` leads in local DB.
- **Production API Versions**:
    - `connection_bot_api.py`: Connects with leads via Whitebox API.
    - `acceptance_tracker_api.py`: Scrapes new connections and updates Whitebox API.
    - `message_bot_api.py`: Sends messages to `accepted` leads via Whitebox API.

### Infrastructure
- `utils/`:
    - `api_client.py`: Centralized API Client for Whitebox Learning platform.
    - `db.py`: Direct MySQL database operations.
    - `bot_logic.py`: Core Selenium actions (Login, Scrape, Message).
    - `browser.py`: Browser setup with profile isolation.
- `config.yaml`: Message templates and batch sizes.
- `credentials/accounts.yaml`: LinkedIn account credentials.
- `.env`: Database and API connection settings.

---

##  Setup

1.  **Install Dependencies**:
    ```bash
    pip install -r requirements.txt
    ```
2.  **Environment Variables**:
    Copy `.env.example` to `.env` and update with your credentials.
    ```bash
    cp .env.example .env
    ```
3.  **LinkedIn Credentials**:
    Copy `credentials/accounts.yaml.example` to `credentials/accounts.yaml` and update with your LinkedIn login.
    ```bash
    cp credentials/accounts.yaml.example credentials/accounts.yaml
    ```
    *Note: Use `chrome://version/` in Chrome to find your profile name.*

---

##  Recommended Schedule

| Phase | Time | Script | Description |
| :--- | :--- | :--- | :--- |
| **P1: Sync** | 09:30 AM | `acceptance_tracker_api.py` | Sync DB/API with overnight acceptances. |
| **P2: Blast** | 10:15 AM | `message_bot_api.py` | Message the newly accepted leads. |
| **P3: Sync** | 02:00 PM | `acceptance_tracker_api.py` | Mid-day sync of acceptances. |
| **P4: Blast** | 02:45 PM | `message_bot_api.py` | Afternoon messaging batch. |

---

## ⚠️ Important Notes

- **Personalization**: The `OUTREACH_MESSAGE` in `config.yaml` uses `{name}` as a placeholder. The bot automatically replaces this with the lead's first name.
- **Browser Profiles**: **Close Chrome** before running the bots to avoid profile lock errors.
- **Anti-Detection**: The system includes random delays (`human_sleep`) and human-like typing speeds. Avoid over-running the bots.
