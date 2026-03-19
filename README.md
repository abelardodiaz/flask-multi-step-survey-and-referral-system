# Flask Multi-Step Survey & Referral System

A multi-step survey system with referral tracking and WhatsApp OTP verification, built with Flask. Designed for collecting structured user responses with real-time phone number validation through WhatsApp, automatic referral code generation, and QR code sharing.

---

## Features

- **Multi-step form** -- 6-step survey with progress tracking and client-side validation
- **WhatsApp OTP verification** -- Confirm user phone numbers via WhatsApp one-time passwords
- **Referral system** -- UUID-based referral tracking with unique shareable codes
- **QR code generation** -- Dynamic QR codes for easy referral link sharing
- **Dark mode** -- Full dark/light theme toggle with persistent preference
- **Mobile-first design** -- Responsive layout optimized for mobile devices
- **n8n webhook integration** -- Automate downstream workflows (notifications, CRM, sheets)
- **SQLite database** -- Lightweight storage for tokens, consent records, and survey data
- **CSRF protection** -- Flask-WTF CSRF tokens on all forms
- **Consent tracking** -- Records user opt-in for WhatsApp messaging and privacy policy acceptance

---

## Architecture

```
+-------------------+       +------------------+       +-------------------+
|                   |       |                  |       |                   |
|   Browser/Mobile  +------>+   Flask App      +------>+   n8n Webhooks    |
|   (Tailwind CSS)  |       |   (app.py)       |       |   (automation)    |
|                   |       |                  |       |                   |
+-------------------+       +--------+---------+       +--------+----------+
                                     |                          |
                                     v                          v
                            +--------+---------+       +--------+----------+
                            |                  |       |                   |
                            |   SQLite DB      |       |   WhatsApp API    |
                            |   (survey.db)    |       |   Google Sheets   |
                            |                  |       |   Telegram Bot    |
                            +------------------+       +-------------------+
```

**Flow:**

1. User completes the multi-step survey in the browser
2. Flask validates input and stores data in SQLite
3. Flask sends payload to n8n webhook for automation
4. n8n triggers WhatsApp OTP message to user
5. User confirms via OTP link
6. On confirmation, referral system activates with QR code sharing

---

## Tech Stack

| Component      | Technology                        |
|----------------|-----------------------------------|
| Backend        | Flask 2.3, Flask-WTF              |
| Database       | SQLite (via Python sqlite3)       |
| Frontend       | Tailwind CSS (CDN), Jinja2        |
| Automation     | n8n webhooks                      |
| OTP Delivery   | WhatsApp API (via n8n)            |
| QR Codes       | qrcode + Pillow                   |
| WSGI Server    | Gunicorn                          |

---

## Setup

### Prerequisites

- Python 3.10+
- pip

### Installation

```bash
# Clone the repository
git clone https://github.com/your-username/flask-multi-step-survey-and-referral-system.git
cd flask-multi-step-survey-and-referral-system

# Create virtual environment
python -m venv venv

# Activate virtual environment
# Linux/Mac:
source venv/bin/activate
# Windows:
venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Copy environment configuration
cp .env.example .env
# Edit .env with your values (see Configuration section below)

# Run the application
python app.py
```

The app will start on `http://127.0.0.1:5009` by default.

### Production

```bash
gunicorn wsgi:app --bind 0.0.0.0:5009 --workers 3
```

---

## Configuration

All configuration is done through environment variables in the `.env` file.

| Variable                     | Description                                         | Default     |
|------------------------------|-----------------------------------------------------|-------------|
| `FLASK_ENV`                  | Flask environment (development/production)           | development |
| `SECRET_KEY`                 | Flask secret key for session and CSRF (64-char hex)  | (required)  |
| `DEBUG`                      | Enable Flask debug mode                              | True        |
| `PRODUCTION_MODE`            | Enable production behaviors                          | false       |
| `WEBHOOK_URL`                | n8n webhook URL for survey submission                | (required)  |
| `WEBHOOK_URL_CONFIRMATION`   | n8n webhook URL for OTP confirmation                 | (required)  |
| `EXP`                        | Enable experimental features                         | false       |
| `HOST`                       | Server bind address                                  | 127.0.0.1   |
| `PORT`                       | Server port                                          | 5009        |
| `CONFIRMATION_TOKEN_TTL`     | OTP token time-to-live in seconds                    | 180         |
| `MAX_CONFIRMATION_ATTEMPTS`  | Max OTP verification attempts                        | 3           |
| `RESEND_COOLDOWN`            | Cooldown between OTP resend requests (seconds)       | 60          |

---

## Project Structure

```
flask-multi-step-survey-and-referral-system/
|-- app.py                  # Main Flask application
|-- database.py             # SQLite database module (tokens, consent, survey data)
|-- wsgi.py                 # WSGI entry point for production
|-- requirements.txt        # Python dependencies
|-- .env.example            # Environment variable template
|-- static/
|   |-- survey.css          # Custom styles
|   |-- favicon.ico
|   +-- images/
|       +-- mexico-flag.png
|-- templates/              # Jinja2 HTML templates
|   |-- (survey step templates)
|   +-- (confirmation/thank-you templates)
|-- docs/
|   |-- technical-flow.md       # End-to-end technical flow documentation
|   |-- webhook-json-schema.md  # Webhook JSON payload schema and examples
|   +-- whatsapp-validation.md  # WhatsApp OTP validation system design
+-- CLAUDE.md               # AI assistant project context
```

---

## Screenshots

> Screenshots will be added here. To contribute screenshots, place them in `docs/screenshots/` and reference them below.

---

## Contributing

Contributions are welcome. To get started:

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/your-feature`)
3. Commit your changes (`git commit -m 'feat: add your feature'`)
4. Push to the branch (`git push origin feature/your-feature`)
5. Open a Pull Request

Please follow the existing code style and include appropriate tests for new functionality.

---

## License

This project is licensed under the MIT License. See the [LICENSE](LICENSE) file for details.
