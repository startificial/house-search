# Housing Automation

Automated apartment search tool that scrapes Craigslist SF Bay Area 3x daily, sends SMS notifications for matching listings, and enables AI-powered landlord outreach via email.

## Features

- **Automated Scraping**: Scrapes Craigslist SF Bay Area (SF, East Bay, South Bay, Peninsula, North Bay) at 8 AM, 2 PM, and 8 PM
- **Smart Filtering**: Match listings against customizable criteria (price, bedrooms, neighborhoods, amenities, keywords)
- **SMS Notifications**: Receive instant SMS alerts via Twilio for matching apartments
- **AI-Powered Outreach**: Generate personalized landlord inquiry messages using Claude API
- **Interactive SMS**: Reply INQUIRE, SEND, SKIP, or EDIT to manage responses
- **Quiet Hours**: Respects user-defined quiet hours for notifications

## Quick Start

### Prerequisites

- Python 3.11+
- PostgreSQL database
- Twilio account (for SMS)
- SendGrid account (for email)
- Anthropic API key (for message generation)

### Installation

```bash
# Clone the repository
git clone <repository-url>
cd housing_automation

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -e .

# Copy environment file and configure
cp .env.example .env
# Edit .env with your credentials
```

### Configuration

1. **Environment Variables** (`.env`):
```bash
DATABASE_URL=postgresql://user:password@localhost:5432/housing_automation
TWILIO_ACCOUNT_SID=your_account_sid
TWILIO_AUTH_TOKEN=your_auth_token
TWILIO_PHONE_NUMBER=+1234567890
SENDGRID_API_KEY=your_sendgrid_api_key
SENDGRID_FROM_EMAIL=noreply@yourdomain.com
ANTHROPIC_API_KEY=your_anthropic_api_key
```

2. **User Configuration** (`config/users.yaml`):
```yaml
users:
  - phone_number: "+14155551234"
    name: "John Smith"
    profile:
      occupation: "Software Engineer"
      move_in_date: "2025-04-01"
      about_me: "Quiet professional..."
    searches:
      - name: "SF Mission"
        cities: ["San Francisco"]
        max_price: 4000
        min_bedrooms: 1
        required_amenities: ["laundry"]
```

### Database Setup

```bash
# Run migrations
alembic upgrade head

# Load users from configuration
python -m src.utils.user_loader config/users.yaml
```

### Running

```bash
# Development
python -m src.main

# Production (with uvicorn)
uvicorn src.main:app --host 0.0.0.0 --port 8000
```

## API Endpoints

- `GET /health` - Health check
- `GET /` - API info
- `POST /webhooks/sms/incoming` - Twilio incoming SMS webhook
- `POST /webhooks/sms/status` - Twilio delivery status webhook
- `POST /admin/scrape` - Trigger manual scrape
- `GET /admin/jobs` - List scheduled jobs

## SMS Commands

When you receive a listing notification, reply with:

- **INQUIRE** - Generate a personalized inquiry message
- **SEND** - Send your inquiry to the landlord
- **SKIP** - Skip this listing
- **EDIT** - Modify your inquiry message
- **HELP** - Show all commands
- **STOP** - Unsubscribe from notifications

## Deployment

### Railway

1. Connect your GitHub repository to Railway
2. Add a PostgreSQL database
3. Set environment variables in Railway dashboard
4. Deploy!

The included `railway.toml` configures automatic migrations and health checks.

### Docker

```bash
# Build
docker build -t housing-automation .

# Run
docker run -p 8000:8000 --env-file .env housing-automation
```

## Project Structure

```
housing_automation/
├── src/
│   ├── main.py                 # FastAPI app entry point
│   ├── config.py               # Pydantic settings
│   ├── scraper/
│   │   └── craigslist.py       # Craigslist scraper
│   ├── models/
│   │   ├── database.py         # SQLAlchemy setup
│   │   ├── apartment.py        # Apartment model
│   │   ├── user.py             # User model
│   │   ├── search_criteria.py  # Search filters
│   │   └── conversation.py     # SMS state machine
│   ├── services/
│   │   ├── filter_service.py   # Listing filtering
│   │   ├── notification_service.py  # Twilio SMS
│   │   ├── message_generator.py     # Claude API
│   │   ├── outreach_service.py      # Email sending
│   │   └── scheduler_service.py     # APScheduler
│   ├── api/
│   │   ├── webhooks.py         # Twilio webhooks
│   │   └── health.py           # Health endpoints
│   └── utils/
│       ├── text_parser.py      # SMS parsing
│       └── user_loader.py      # YAML config loader
├── config/
│   └── users.yaml              # User configuration
├── alembic/                    # Database migrations
├── pyproject.toml
├── Dockerfile
└── railway.toml
```

## Development

```bash
# Install dev dependencies
pip install -e ".[dev]"

# Run tests
pytest

# Format code
ruff format .

# Type checking
mypy src/
```

## License

MIT
