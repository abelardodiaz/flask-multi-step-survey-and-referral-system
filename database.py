#!/usr/bin/env python3
"""
Database functions for WhatsApp validation system
SQLite database for confirmation tokens with TTL
"""
import sqlite3
import os
import time
import json
from datetime import datetime, timedelta
import logging
import pytz

logger = logging.getLogger(__name__)

# Zona horaria Mexico
MEXICO_TZ = pytz.timezone('America/Mexico_City')

def get_mexico_timestamp():
    """Obtener timestamp actual en zona horaria Mexico"""
    return datetime.now(MEXICO_TZ).isoformat()

# Database file path
DB_PATH = os.path.join(os.path.dirname(__file__), 'survey.db')

def get_db_connection():
    """Get database connection with row factory"""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row  # Enable column access by name
    return conn

def init_database():
    """Initialize database with confirmation_tokens and consent tables"""
    conn = get_db_connection()
    cursor = conn.cursor()

    # Create confirmation_tokens table as per specification
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS confirmation_tokens (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_uuid TEXT NOT NULL,
        token TEXT UNIQUE NOT NULL,
        otp_code TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        expires_at TIMESTAMP NOT NULL,
        confirmed_at TIMESTAMP NULL,
        status TEXT DEFAULT 'PENDING',
        ip_address TEXT,
        user_agent TEXT,
        attempts INTEGER DEFAULT 0
    )
    ''')

    # Create consent table for WhatsApp opt-in tracking
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS user_consent (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_uuid TEXT NOT NULL,
        phone_number TEXT NOT NULL,
        whatsapp_number TEXT NOT NULL,
        consent_given BOOLEAN NOT NULL DEFAULT 1,
        privacy_policy_accepted BOOLEAN NOT NULL DEFAULT 1,
        terms_conditions_accepted BOOLEAN NOT NULL DEFAULT 1,
        whatsapp_optin_accepted BOOLEAN NOT NULL DEFAULT 1,
        consent_timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        ip_address TEXT,
        user_agent TEXT,
        form_version TEXT DEFAULT 'survey_v1'
    )
    ''')

    # Create survey_data table for storing JSON payload data
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS survey_data (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_uuid TEXT NOT NULL UNIQUE,
        json_data TEXT NOT NULL,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    ''')

    # Create indexes for performance
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_token ON confirmation_tokens(token)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_user_uuid ON confirmation_tokens(user_uuid)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_status ON confirmation_tokens(status)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_consent_uuid ON user_consent(user_uuid)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_consent_phone ON user_consent(whatsapp_number)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_survey_uuid ON survey_data(user_uuid)')

    conn.commit()
    conn.close()
    logger.info("Database initialized successfully")

def create_confirmation_token(user_uuid, token, otp_code=None, ttl_minutes=5):
    """Create a new confirmation token with TTL and optional OTP code"""
    conn = get_db_connection()
    cursor = conn.cursor()

    expires_at = datetime.now(MEXICO_TZ) + timedelta(minutes=ttl_minutes)

    try:
        cursor.execute('''
        INSERT INTO confirmation_tokens
        (user_uuid, token, otp_code, expires_at)
        VALUES (?, ?, ?, ?)
        ''', (user_uuid, token, otp_code, expires_at.isoformat()))

        conn.commit()
        logger.info(f"Token created for user {user_uuid}, expires at {expires_at}")
        return True

    except sqlite3.IntegrityError as e:
        logger.error(f"Error creating token (duplicate?): {str(e)}")
        return False
    except Exception as e:
        logger.error(f"Unexpected error creating token: {str(e)}")
        return False
    finally:
        conn.close()

def get_token_info(token):
    """Get token information"""
    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute('''
    SELECT * FROM confirmation_tokens
    WHERE token = ?
    ''', (token,))

    result = cursor.fetchone()
    conn.close()

    if result:
        return dict(result)
    return None

def confirm_token(token, ip_address=None, user_agent=None):
    """Mark token as confirmed"""
    conn = get_db_connection()
    cursor = conn.cursor()

    confirmed_at = get_mexico_timestamp()

    cursor.execute('''
    UPDATE confirmation_tokens
    SET status = 'CONFIRMED',
        confirmed_at = ?,
        ip_address = ?,
        user_agent = ?
    WHERE token = ? AND status = 'PENDING'
    ''', (confirmed_at, ip_address, user_agent, token))

    rows_affected = cursor.rowcount
    conn.commit()
    conn.close()

    if rows_affected > 0:
        logger.info(f"Token {token[:10]}... confirmed successfully")
        return True
    else:
        logger.warning(f"Token {token[:10]}... not found or already confirmed")
        return False

def is_user_confirmed(user_uuid):
    """Check if user has any confirmed token"""
    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute('''
    SELECT COUNT(*) FROM confirmation_tokens
    WHERE user_uuid = ? AND confirmed_at IS NOT NULL
    ''', (user_uuid,))

    count = cursor.fetchone()[0]
    conn.close()

    return count > 0

def expire_old_tokens():
    """Mark expired tokens as EXPIRED"""
    conn = get_db_connection()
    cursor = conn.cursor()

    current_time = get_mexico_timestamp()

    cursor.execute('''
    UPDATE confirmation_tokens
    SET status = 'EXPIRED'
    WHERE expires_at < ? AND status = 'PENDING'
    ''', (current_time,))

    expired_count = cursor.rowcount
    conn.commit()
    conn.close()

    if expired_count > 0:
        logger.info(f"Marked {expired_count} tokens as expired")

    return expired_count

def increment_token_attempts(token):
    """Increment attempt count for a token"""
    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute('''
    UPDATE confirmation_tokens
    SET attempts = attempts + 1
    WHERE token = ?
    ''', (token,))

    conn.commit()
    conn.close()

def get_user_tokens(user_uuid, status=None):
    """Get all tokens for a user, optionally filtered by status"""
    conn = get_db_connection()
    cursor = conn.cursor()

    if status:
        cursor.execute('''
        SELECT * FROM confirmation_tokens
        WHERE user_uuid = ? AND status = ?
        ORDER BY created_at DESC
        ''', (user_uuid, status))
    else:
        cursor.execute('''
        SELECT * FROM confirmation_tokens
        WHERE user_uuid = ?
        ORDER BY created_at DESC
        ''', (user_uuid,))

    results = cursor.fetchall()
    conn.close()

    return [dict(row) for row in results]

def cleanup_old_tokens(days_old=7):
    """Remove old tokens older than specified days"""
    conn = get_db_connection()
    cursor = conn.cursor()

    cutoff_date = datetime.now(MEXICO_TZ) - timedelta(days=days_old)

    cursor.execute('''
    DELETE FROM confirmation_tokens
    WHERE created_at < ?
    ''', (cutoff_date.isoformat(),))

    deleted_count = cursor.rowcount
    conn.commit()
    conn.close()

    logger.info(f"Cleaned up {deleted_count} old tokens")
    return deleted_count

def get_token_stats():
    """Get token statistics for analytics"""
    conn = get_db_connection()
    cursor = conn.cursor()

    try:
        # Total tokens
        cursor.execute('SELECT COUNT(*) as total FROM confirmation_tokens')
        total = cursor.fetchone()['total']

        # Confirmed tokens
        cursor.execute('SELECT COUNT(*) as confirmed FROM confirmation_tokens WHERE status = ?', ('CONFIRMED',))
        confirmed = cursor.fetchone()['confirmed']

        # Expired tokens
        cursor.execute('SELECT COUNT(*) as expired FROM confirmation_tokens WHERE status = ?', ('EXPIRED',))
        expired = cursor.fetchone()['expired']

        # Pending tokens
        cursor.execute('SELECT COUNT(*) as pending FROM confirmation_tokens WHERE status = ?', ('PENDING',))
        pending = cursor.fetchone()['pending']

        confirmation_rate = (confirmed / total * 100) if total > 0 else 0

        return {
            'total_tokens': total,
            'confirmed_tokens': confirmed,
            'expired_tokens': expired,
            'pending_tokens': pending,
            'confirmation_rate': round(confirmation_rate, 2)
        }
    finally:
        conn.close()

def store_user_consent(user_uuid, phone_number, whatsapp_number, ip_address=None, user_agent=None):
    """Store user consent for WhatsApp messaging and legal terms"""
    conn = get_db_connection()
    cursor = conn.cursor()

    try:
        cursor.execute('''
        INSERT INTO user_consent
        (user_uuid, phone_number, whatsapp_number, ip_address, user_agent)
        VALUES (?, ?, ?, ?, ?)
        ''', (user_uuid, phone_number, whatsapp_number, ip_address, user_agent))

        conn.commit()
        logger.info(f"Consent stored for user {user_uuid} - WhatsApp: {whatsapp_number}")
        return True

    except Exception as e:
        logger.error(f"Error storing consent: {str(e)}")
        return False
    finally:
        conn.close()

def has_user_consent(user_uuid):
    """Check if user has given consent for WhatsApp messaging"""
    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute('''
    SELECT COUNT(*) FROM user_consent
    WHERE user_uuid = ? AND consent_given = 1
    ''', (user_uuid,))

    count = cursor.fetchone()[0]
    conn.close()

    return count > 0

def get_user_consent_info(user_uuid):
    """Get latest consent information for a user"""
    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute('''
    SELECT * FROM user_consent
    WHERE user_uuid = ?
    ORDER BY consent_timestamp DESC
    LIMIT 1
    ''', (user_uuid,))

    result = cursor.fetchone()
    conn.close()

    if result:
        return dict(result)
    return None

def get_consent_stats():
    """Get consent statistics for compliance reporting"""
    conn = get_db_connection()
    cursor = conn.cursor()

    try:
        # Total consents
        cursor.execute('SELECT COUNT(*) as total FROM user_consent')
        total = cursor.fetchone()['total']

        # Consents by date (last 30 days)
        cursor.execute('''
        SELECT DATE(consent_timestamp) as date, COUNT(*) as count
        FROM user_consent
        WHERE consent_timestamp >= datetime('now', '-30 days')
        GROUP BY DATE(consent_timestamp)
        ORDER BY date DESC
        ''')
        daily_consents = [dict(row) for row in cursor.fetchall()]

        return {
            'total_consents': total,
            'daily_consents_last_30_days': daily_consents
        }
    finally:
        conn.close()

def store_survey_data(user_uuid, json_data):
    """Store or update survey JSON data for a user"""
    conn = get_db_connection()
    cursor = conn.cursor()

    try:
        json_str = json.dumps(json_data) if isinstance(json_data, dict) else json_data
        current_time = get_mexico_timestamp()

        cursor.execute('''
        INSERT OR REPLACE INTO survey_data
        (user_uuid, json_data, updated_at)
        VALUES (?, ?, ?)
        ''', (user_uuid, json_str, current_time))

        conn.commit()
        logger.info(f"Survey data stored for user {user_uuid}")
        return True

    except Exception as e:
        logger.error(f"Error storing survey data: {str(e)}")
        return False
    finally:
        conn.close()

def get_survey_data(user_uuid):
    """Get stored survey JSON data for a user"""
    conn = get_db_connection()
    cursor = conn.cursor()

    try:
        cursor.execute('''
        SELECT json_data FROM survey_data
        WHERE user_uuid = ?
        ''', (user_uuid,))

        result = cursor.fetchone()
        if result:
            return json.loads(result['json_data'])
        return None

    except Exception as e:
        logger.error(f"Error retrieving survey data: {str(e)}")
        return None
    finally:
        conn.close()

def delete_survey_data(user_uuid):
    """Delete survey data for a user (cleanup after completion)"""
    conn = get_db_connection()
    cursor = conn.cursor()

    try:
        cursor.execute('''
        DELETE FROM survey_data
        WHERE user_uuid = ?
        ''', (user_uuid,))

        rows_affected = cursor.rowcount
        conn.commit()

        if rows_affected > 0:
            logger.info(f"Survey data deleted for user {user_uuid}")
            return True
        return False

    except Exception as e:
        logger.error(f"Error deleting survey data: {str(e)}")
        return False
    finally:
        conn.close()

def check_duplicate_phone(phone_number):
    """Check if phone number already exists in consent or survey data and return user info"""
    conn = get_db_connection()
    cursor = conn.cursor()

    try:
        # First check in user_consent table for the most recent entry
        cursor.execute('''
        SELECT user_uuid, consent_timestamp
        FROM user_consent
        WHERE whatsapp_number = ? OR phone_number = ?
        ORDER BY consent_timestamp DESC
        LIMIT 1
        ''', (phone_number, phone_number))

        consent_result = cursor.fetchone()

        if consent_result:
            user_uuid = consent_result['user_uuid']
            last_submission = consent_result['consent_timestamp']

            # Try to get the user's name from survey_data
            cursor.execute('''
            SELECT json_data FROM survey_data
            WHERE user_uuid = ?
            ''', (user_uuid,))

            survey_result = cursor.fetchone()
            user_name = None

            if survey_result:
                try:
                    survey_data = json.loads(survey_result['json_data'])
                    user_name = survey_data.get('nombre', 'Usuario')
                except:
                    user_name = 'Usuario'

            return {
                'is_duplicate': True,
                'user_uuid': user_uuid,
                'user_name': user_name or 'Usuario',
                'last_submission': last_submission
            }

        return {'is_duplicate': False}

    except Exception as e:
        logger.error(f"Error checking duplicate phone: {str(e)}")
        return {'is_duplicate': False}
    finally:
        conn.close()

if __name__ == '__main__':
    # Initialize database when run directly
    init_database()
    print("Database initialized successfully!")

    # Show stats
    stats = get_token_stats()
    print(f"Token stats: {stats}")
