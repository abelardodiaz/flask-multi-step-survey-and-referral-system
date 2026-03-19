# CLAUDE.md - Flask Multi-Step Survey & Referral System

## Description
Multi-step survey system with referral tracking and WhatsApp OTP verification.

## Stack
- Flask 2.3 + Flask-WTF
- SQLite (via sqlite3)
- Tailwind CSS (CDN)
- n8n webhooks for automation
- WhatsApp API integration via webhooks

## Structure
- app.py - Main Flask application
- database.py - SQLite database module
- wsgi.py - WSGI entry point
- static/ - CSS, JS, images
- templates/ - Jinja2 HTML templates
- docs/ - Technical documentation

## Running
1. Create virtual environment: python -m venv venv
2. Activate: source venv/bin/activate (Linux/Mac) or venv\Scripts\activate (Windows)
3. Install: pip install -r requirements.txt
4. Copy .env.example to .env and configure
5. Run: python app.py

## Key Concepts
- Multi-step form with 6 steps and progress tracking
- WhatsApp OTP verification via n8n webhooks
- Referral system with UUID-based tracking
- QR code generation for sharing
- Dark mode support
- Mobile-first responsive design
