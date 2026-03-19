#!/usr/bin/env python3
"""
Multi-step Survey Flask Application
Pagina principal con redireccion separada para tracking analytics
"""
from flask import Flask, render_template, request, jsonify, redirect, url_for, session
from flask_wtf.csrf import CSRFProtect
import requests
import uuid
import logging
import os
import random
import json
from datetime import datetime
from dotenv import load_dotenv
import secrets
import time
from datetime import datetime, timedelta
import pytz
import qrcode
import io
import base64
try:
    from database import (
        init_database, create_confirmation_token, get_token_info,
        confirm_token, expire_old_tokens, is_user_confirmed,
        store_user_consent, has_user_consent, get_user_consent_info, get_db_connection,
        store_survey_data, get_survey_data, check_duplicate_phone
    )
except ImportError:
    import sys
    import os
    sys.path.append(os.path.dirname(__file__))
    from database import (
        init_database, create_confirmation_token, get_token_info,
        confirm_token, expire_old_tokens, is_user_confirmed,
        store_user_consent, has_user_consent, get_user_consent_info, get_db_connection,
        store_survey_data, get_survey_data, check_duplicate_phone
    )

load_dotenv()

MEXICO_TZ = pytz.timezone('America/Mexico_City')


def get_mexico_timestamp():
    """Obtiene timestamp actual en zona horaria de Mexico"""
    return datetime.now(MEXICO_TZ).isoformat()


logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = Flask(__name__)
app.secret_key = os.getenv('SECRET_KEY', 'fallback-secret-key')

csrf = CSRFProtect(app)


@app.template_filter('first_name')
def first_name_filter(full_name):
    if not full_name:
        return ''
    return str(full_name).strip().split(' ')[0]


class ReverseProxied(object):
    def __init__(self, app):
        self.app = app

    def __call__(self, environ, start_response):
        script_name = environ.get("HTTP_X_SCRIPT_NAME", "")
        if script_name:
            environ["SCRIPT_NAME"] = script_name
            path_info = environ["PATH_INFO"]
            if path_info.startswith(script_name):
                environ["PATH_INFO"] = path_info[len(script_name):]
        return self.app(environ, start_response)


if os.getenv('FLASK_ENV') == 'production' or os.environ.get('PRODUCTION_MODE'):
    app.wsgi_app = ReverseProxied(app.wsgi_app)

WEBHOOK_URL = os.getenv('WEBHOOK_URL')
WEBHOOK_URL_CONFIRMATION = os.getenv('WEBHOOK_URL_CONFIRMATION')

CONFIRMATION_TOKEN_TTL = int(os.getenv('CONFIRMATION_TOKEN_TTL', 300))
MAX_CONFIRMATION_ATTEMPTS = int(os.getenv('MAX_CONFIRMATION_ATTEMPTS', 3))
RESEND_COOLDOWN = int(os.getenv('RESEND_COOLDOWN', 60))

EXP_ALLOWED = os.getenv('EXP', 'false').lower() == 'true'

init_database()


def generate_confirmation_token(user_uuid, otp_code=None):
    timestamp = int(time.time())
    random_part = secrets.token_urlsafe(8)
    token = f"{user_uuid}.{timestamp}.{random_part}"
    create_confirmation_token(user_uuid, token, otp_code, CONFIRMATION_TOKEN_TTL // 60)
    return token


def generate_qr_code(text, size=10):
    try:
        qr = qrcode.QRCode(
            version=1,
            error_correction=qrcode.constants.ERROR_CORRECT_L,
            box_size=size,
            border=4
        )
        qr.add_data(text)
        qr.make(fit=True)
        img = qr.make_image(fill_color="black", back_color="white")
        buffer = io.BytesIO()
        img.save(buffer, format='PNG')
        buffer.seek(0)
        img_base64 = base64.b64encode(buffer.getvalue()).decode()
        return f"data:image/png;base64,{img_base64}"
    except Exception as e:
        logger.error(f"Error generating QR code: {str(e)}")
        return None


def generate_unified_json(etapa, form_data=None, session=None, request=None,
                          otp_code=None, generation_attempts=None, input_attempts=None):
    """
    Genera el JSON unificado para todas las etapas del survey.
    Etapas validas: '1submit' y '2otp'.
    """

    if etapa == "1submit":
        if not session:
            raise ValueError("session es requerido para etapa 1submit")
        if not form_data:
            user_uuid = session.get('user_uuid')
            if not user_uuid:
                raise ValueError("No se encontro user_uuid en la sesion")
            stored_data = get_survey_data(user_uuid)
            if not stored_data:
                raise ValueError(
                    "No se encontraron datos almacenados y no se proporciono form_data"
                )
            json_data = stored_data.copy()
            json_data["etapa"] = "1submit"
            json_data["timestamp"] = get_mexico_timestamp()
            json_data["submitted_at"] = get_mexico_timestamp()
            if generation_attempts is not None:
                json_data["generaciones_otp_restantes"] = max(0, 2 - generation_attempts)
                json_data["generation_attempts_total"] = generation_attempts
            if input_attempts is not None:
                json_data["input_attempts_current_otp"] = input_attempts
                json_data["input_attempts_restantes"] = max(0, 2 - input_attempts)
            return json_data

        if not request:
            raise ValueError("request es requerido para submit inicial con form_data")

        clean_phone = ''.join(filter(str.isdigit, form_data.get('phone', '')))
        whatsapp_number = f"52{clean_phone}" if len(clean_phone) == 10 else ""

        velocity_descriptions = {
            "20_mbps": "uso basico (1-3 dispositivos)",
            "50_mbps": "familia promedio (3-6 dispositivos)",
            "100_mbps": "familia numerosa (10+ dispositivos)",
            "200_plus_mbps": "uso intensivo (trabajo remoto/streaming 4K)"
        }
        conexion_mapping = {
            "sin_internet": "Sin internet",
            "fibra_optica": "Fibra optica",
            "satelital": "Satelital/Microondas",
            "datos_moviles": "Datos moviles/SIM"
        }
        prioridad_mapping = {
            "velocidad": "Velocidad",
            "confiabilidad": "Confiabilidad",
            "precio": "Precio",
            "soporte": "Soporte tecnico"
        }

        json_data = {
            "etapa": "1submit",
            "user_uuid": session.get('user_uuid', str(uuid.uuid4())),
            "timestamp": form_data.get('timestamp', get_mexico_timestamp()),
            "name": form_data.get('name', ''),
            "phone": form_data.get('phone', ''),
            "fraccionamiento": form_data.get('fraccionamiento', ''),
            "otro_fraccionamiento": form_data.get('otro_fraccionamiento', ''),
            "street": form_data.get('street', ''),
            "house_number": form_data.get('house_number', ''),
            "address": form_data.get('address', ''),
            "conexion_actual": form_data.get('conexion_actual', ''),
            "problemas_actuales": form_data.get('problemas_actuales', []),
            "mas_importante": form_data.get('mas_importante', ''),
            "velocidad_necesaria": form_data.get('velocidad_necesaria', ''),
            "comentarios": form_data.get('comentarios', ''),
            "referral_from": session.get('referral_from', ''),
            "referral_code": form_data.get('referral_code', ''),
            "whatsapp_number": whatsapp_number,
            "velocity_description": velocity_descriptions.get(
                form_data.get('velocidad_necesaria', ''), "uso general"
            ),
            "conexion_actual_legible": conexion_mapping.get(
                form_data.get('conexion_actual', ''),
                form_data.get('conexion_actual', '')
            ),
            "prioridad_legible": prioridad_mapping.get(
                form_data.get('mas_importante', ''),
                form_data.get('mas_importante', '')
            ),
            "problemas_str": ", ".join(form_data.get('problemas_actuales', [])),
            "status_verificacion": False,
            "status_comercial": "PENDIENTE",
            "fecha_recepcion": get_mexico_timestamp(),
            "generaciones_otp_restantes": max(0, 2 - (generation_attempts or 0)),
            "generation_attempts_total": generation_attempts or 0,
            "input_attempts_current_otp": input_attempts or 0,
            "input_attempts_restantes": max(0, 2 - (input_attempts or 0)),
            "exp": session.get('experimental_mode', False),
            "submitted_at": get_mexico_timestamp(),
            "form_version": "survey_v1",
            "user_agent": request.headers.get('User-Agent', ''),
            "ip_address": request.remote_addr,
            "privacy_policy_accepted": True,
            "terms_conditions_accepted": True,
            "whatsapp_optin_accepted": True
        }

    elif etapa == "2otp":
        if not session:
            raise ValueError("session es requerido para etapa 2otp")
        user_uuid = session.get('user_uuid')
        if not user_uuid:
            raise ValueError("No se encontro user_uuid en la sesion")
        stored_data = get_survey_data(user_uuid)
        if not stored_data:
            raise ValueError("No se encontraron datos almacenados del primer submit")
        json_data = stored_data.copy()
        json_data["etapa"] = "2otp"
        json_data["status_verificacion"] = True
        if generation_attempts is not None:
            json_data["generaciones_otp_restantes"] = max(0, 2 - generation_attempts)
            json_data["generation_attempts_total"] = generation_attempts
        if input_attempts is not None:
            json_data["input_attempts_current_otp"] = input_attempts
            json_data["input_attempts_restantes"] = max(0, 2 - input_attempts)
        if otp_code:
            json_data["otp_code"] = otp_code
        json_data["verification_timestamp"] = get_mexico_timestamp()
        json_data["code_expiration_minutes"] = CONFIRMATION_TOKEN_TTL // 60
    else:
        raise ValueError(f"Etapa invalida: {etapa}. Debe ser '1submit' o '2otp'")

    return json_data


# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------

@app.route('/')
def inicio():
    """Pagina principal del survey."""
    user_uuid = str(uuid.uuid4())
    session['user_uuid'] = user_uuid
    session['experimental_mode'] = False

    # Check for referral parameter
    ref = request.args.get('ref', '')
    frac = request.args.get('frac', '')
    exp = request.args.get('exp', '')

    if ref:
        session['referral_from'] = ref
        logger.info(f"[REFERRAL] Visita con referral: {ref}")

    if exp and EXP_ALLOWED:
        session['experimental_mode'] = True
        logger.info("[EXP] Modo experimental activado")

    fraccionamiento_preselect = frac if frac else ''

    logger.info(f"[VISIT] Nueva visita - UUID: {user_uuid}")

    return render_template(
        'inicio.html',
        user_uuid=user_uuid,
        fraccionamiento_preselect=fraccionamiento_preselect,
        experimental_mode=session.get('experimental_mode', False)
    )


@app.route('/submit-survey', methods=['POST'])
def submit_survey():
    """Procesa el envio del formulario del survey."""
    try:
        user_uuid = session.get('user_uuid')
        if not user_uuid:
            logger.warning("[WARNING] Submit sin user_uuid en sesion")
            return jsonify({"error": "Sesion invalida. Por favor recarga la pagina."}), 400

        # Extract form data
        form_data = {
            'name': request.form.get('name', '').strip(),
            'phone': request.form.get('phone', '').strip(),
            'fraccionamiento': request.form.get('fraccionamiento', ''),
            'otro_fraccionamiento': request.form.get('otro_fraccionamiento', '').strip(),
            'street': request.form.get('street', ''),
            'house_number': request.form.get('house_number', '').strip(),
            'conexion_actual': request.form.get('conexion_actual', ''),
            'problemas_actuales': request.form.getlist('problemas_actuales'),
            'mas_importante': request.form.get('mas_importante', ''),
            'velocidad_necesaria': request.form.get('velocidad_necesaria', ''),
            'comentarios': request.form.get('comentarios', '').strip(),
            'referral_code': request.form.get('referral_code', '').strip(),
            'timestamp': get_mexico_timestamp()
        }

        # Build address from components
        frac_display = form_data['fraccionamiento']
        if frac_display == 'otro' and form_data['otro_fraccionamiento']:
            frac_display = form_data['otro_fraccionamiento']
        street_display = form_data['street'].replace('_', ' ').title() if form_data['street'] else ''
        form_data['address'] = f"{street_display} #{form_data['house_number']}, {frac_display}"

        # Validate required fields
        if not form_data['name'] or not form_data['phone']:
            return jsonify({"error": "Nombre y telefono son obligatorios."}), 400

        clean_phone = ''.join(filter(str.isdigit, form_data['phone']))
        if len(clean_phone) != 10:
            return jsonify({"error": "El telefono debe tener 10 digitos."}), 400

        # Check for duplicate phone
        is_duplicate, existing_data = check_duplicate_phone(clean_phone)
        if is_duplicate:
            logger.info(f"[DUPLICATE] Telefono duplicado detectado: {clean_phone[-4:]}")
            return jsonify({
                "error": "Este numero de telefono ya fue registrado previamente.",
                "duplicate": True,
                "existing_name": existing_data.get('name', '') if existing_data else ''
            }), 409

        # Generate OTP
        otp_code = str(random.randint(100000, 999999))
        session['otp_code'] = otp_code
        session['otp_generated_at'] = int(time.time())
        session['generation_attempts'] = session.get('generation_attempts', 0) + 1
        session['input_attempts'] = 0

        generation_attempts = session['generation_attempts']
        input_attempts = session['input_attempts']

        # Generate unified JSON
        json_data = generate_unified_json(
            etapa="1submit",
            form_data=form_data,
            session=session,
            request=request,
            otp_code=otp_code,
            generation_attempts=generation_attempts,
            input_attempts=input_attempts
        )

        # Store survey data
        store_survey_data(user_uuid, json_data)

        # Generate confirmation token
        token = generate_confirmation_token(user_uuid, otp_code)
        session['confirmation_token'] = token

        logger.info(
            f"[SUBMIT] Survey recibido - UUID: {user_uuid}, "
            f"Frac: {form_data['fraccionamiento']}"
        )

        # Send to webhook
        webhook_sent = False
        if WEBHOOK_URL:
            try:
                webhook_response = requests.post(
                    WEBHOOK_URL,
                    json=json_data,
                    timeout=10,
                    headers={'Content-Type': 'application/json'}
                )
                if webhook_response.status_code in [200, 201, 204]:
                    webhook_sent = True
                    logger.info(f"[WEBHOOK] Enviado exitosamente - UUID: {user_uuid}")
                else:
                    logger.warning(
                        f"[WEBHOOK] Respuesta no exitosa: {webhook_response.status_code}"
                    )
            except requests.exceptions.RequestException as e:
                logger.error(f"[WEBHOOK] Error al enviar: {str(e)}")
        else:
            logger.warning("[WEBHOOK] WEBHOOK_URL no configurado")

        return jsonify({
            "success": True,
            "message": "Survey enviado correctamente",
            "redirect": url_for('verify_otp'),
            "webhook_sent": webhook_sent
        })

    except Exception as e:
        logger.error(f"[ERROR] Error en submit_survey: {str(e)}")
        return jsonify({"error": "Error interno del servidor."}), 500


@app.route('/verify-otp')
def verify_otp():
    """Pagina de verificacion OTP."""
    user_uuid = session.get('user_uuid')
    if not user_uuid:
        return redirect(url_for('inicio'))

    stored_data = get_survey_data(user_uuid)
    if not stored_data:
        return redirect(url_for('inicio'))

    user_name = stored_data.get('name', '')
    phone = stored_data.get('phone', '')
    # Mask phone for display: show last 4 digits
    masked_phone = f"****{phone[-4:]}" if len(phone) >= 4 else phone

    otp_generated_at = session.get('otp_generated_at', int(time.time()))
    time_remaining = max(0, CONFIRMATION_TOKEN_TTL - (int(time.time()) - otp_generated_at))

    return render_template(
        'verify_otp.html',
        user_name=user_name,
        masked_phone=masked_phone,
        time_remaining=time_remaining,
        max_attempts=MAX_CONFIRMATION_ATTEMPTS,
        user_uuid=user_uuid
    )


@app.route('/gracias')
def gracias():
    """Pagina de agradecimiento post-verificacion."""
    user_uuid = session.get('user_uuid')
    if not user_uuid:
        return redirect(url_for('inicio'))

    stored_data = get_survey_data(user_uuid)
    if not stored_data:
        return redirect(url_for('inicio'))

    user_name = stored_data.get('name', '')
    fraccionamiento = stored_data.get('fraccionamiento', '')
    referral_code = stored_data.get('referral_code', '')

    # Generate a referral link for this user
    referral_link = url_for('inicio', ref=user_uuid, _external=True)

    return render_template(
        'gracias.html',
        user_name=user_name,
        fraccionamiento=fraccionamiento,
        referral_code=referral_code,
        referral_link=referral_link,
        user_uuid=user_uuid
    )


@app.route('/favicon.ico')
def favicon():
    """Serve favicon."""
    return app.send_static_file('favicon.ico')


@app.route('/api/retry-webhook', methods=['POST'])
@csrf.exempt
def api_retry_webhook():
    """Reintenta el envio del webhook para un usuario."""
    try:
        data = request.get_json()
        if not data:
            return jsonify({"error": "No se recibieron datos"}), 400

        user_uuid = data.get('user_uuid') or session.get('user_uuid')
        if not user_uuid:
            return jsonify({"error": "user_uuid no proporcionado"}), 400

        stored_data = get_survey_data(user_uuid)
        if not stored_data:
            return jsonify({"error": "No se encontraron datos para este usuario"}), 404

        if not WEBHOOK_URL:
            return jsonify({"error": "WEBHOOK_URL no configurado"}), 500

        webhook_response = requests.post(
            WEBHOOK_URL,
            json=stored_data,
            timeout=10,
            headers={'Content-Type': 'application/json'}
        )

        if webhook_response.status_code in [200, 201, 204]:
            logger.info(f"[WEBHOOK-RETRY] Reenvio exitoso - UUID: {user_uuid}")
            return jsonify({"success": True, "message": "Webhook reenviado exitosamente"})
        else:
            logger.warning(
                f"[WEBHOOK-RETRY] Fallo reenvio: {webhook_response.status_code}"
            )
            return jsonify({
                "error": f"Webhook respondio con status {webhook_response.status_code}"
            }), 502

    except requests.exceptions.RequestException as e:
        logger.error(f"[WEBHOOK-RETRY] Error de conexion: {str(e)}")
        return jsonify({"error": f"Error de conexion: {str(e)}"}), 502
    except Exception as e:
        logger.error(f"[WEBHOOK-RETRY] Error inesperado: {str(e)}")
        return jsonify({"error": "Error interno del servidor"}), 500


@app.route('/health')
def health_check():
    """Health check endpoint."""
    return jsonify({
        "status": "healthy",
        "service": "survey_app",
        "version": "1.0.0",
        "timestamp": get_mexico_timestamp()
    })


@app.route('/api/generate-test-json')
def generate_test_json():
    """Genera un JSON de prueba con datos ficticios para testing."""
    test_data = {
        "etapa": "1submit",
        "user_uuid": str(uuid.uuid4()),
        "timestamp": get_mexico_timestamp(),
        "name": "Maria Garcia Lopez",
        "phone": "5559876543",
        "fraccionamiento": "Residencial Los Pinos",
        "otro_fraccionamiento": "",
        "street": "calle_ejemplo",
        "house_number": "42",
        "address": "Calle Ejemplo #42, Residencial Los Pinos",
        "conexion_actual": "fibra_optica",
        "problemas_actuales": ["lentitud", "cortes_frecuentes"],
        "mas_importante": "confiabilidad",
        "velocidad_necesaria": "100_mbps",
        "comentarios": "Necesitamos mejor servicio para trabajo remoto",
        "referral_from": "",
        "referral_code": "",
        "whatsapp_number": "525559876543",
        "velocity_description": "familia numerosa (10+ dispositivos)",
        "conexion_actual_legible": "Fibra optica",
        "prioridad_legible": "Confiabilidad",
        "problemas_str": "lentitud, cortes_frecuentes",
        "status_verificacion": False,
        "status_comercial": "PENDIENTE",
        "fecha_recepcion": get_mexico_timestamp(),
        "generaciones_otp_restantes": 2,
        "generation_attempts_total": 0,
        "input_attempts_current_otp": 0,
        "input_attempts_restantes": 2,
        "exp": False,
        "submitted_at": get_mexico_timestamp(),
        "form_version": "survey_v1",
        "user_agent": "TestAgent/1.0",
        "ip_address": "192.0.2.1",
        "privacy_policy_accepted": True,
        "terms_conditions_accepted": True,
        "whatsapp_optin_accepted": True
    }

    return jsonify({
        "test_data": test_data,
        "description": "[TEST] JSON de prueba generado para validacion de estructura",
        "note": "Este JSON contiene datos ficticios, no se envia al webhook"
    })


@app.route('/api/check-duplicate-phone', methods=['POST'])
@csrf.exempt
def api_check_duplicate_phone():
    """Verifica si un numero de telefono ya esta registrado."""
    try:
        data = request.get_json()
        if not data or 'phone' not in data:
            return jsonify({"error": "Telefono no proporcionado"}), 400

        phone = ''.join(filter(str.isdigit, data['phone']))
        if len(phone) != 10:
            return jsonify({"error": "Telefono invalido"}), 400

        is_duplicate, existing_data = check_duplicate_phone(phone)

        return jsonify({
            "duplicate": is_duplicate,
            "existing_name": existing_data.get('name', '') if existing_data else ''
        })

    except Exception as e:
        logger.error(f"[ERROR] Error verificando telefono duplicado: {str(e)}")
        return jsonify({"error": "Error interno"}), 500


@app.route('/test-webhook')
def test_webhook():
    """Envia un payload de prueba al webhook configurado."""
    if not WEBHOOK_URL:
        return jsonify({"error": "WEBHOOK_URL no configurado"}), 500

    test_payload = {
        "etapa": "test",
        "user_uuid": "test-" + str(uuid.uuid4()),
        "timestamp": get_mexico_timestamp(),
        "name": "Test User",
        "phone": "5550000000",
        "form_version": "survey_v1",
        "test": True
    }

    try:
        response = requests.post(
            WEBHOOK_URL,
            json=test_payload,
            timeout=10,
            headers={'Content-Type': 'application/json'}
        )
        logger.info(
            f"[TEST-WEBHOOK] Enviado - Status: {response.status_code}"
        )
        return jsonify({
            "success": response.status_code in [200, 201, 204],
            "status_code": response.status_code,
            "response_text": response.text[:500]
        })
    except requests.exceptions.RequestException as e:
        logger.error(f"[TEST-WEBHOOK] Error: {str(e)}")
        return jsonify({"error": str(e)}), 502


@app.route('/api/resend-otp', methods=['POST'])
@csrf.exempt
def api_resend_otp():
    """Reenvia un nuevo codigo OTP al usuario."""
    try:
        user_uuid = session.get('user_uuid')
        if not user_uuid:
            return jsonify({"error": "Sesion invalida"}), 400

        stored_data = get_survey_data(user_uuid)
        if not stored_data:
            return jsonify({"error": "No se encontraron datos de survey"}), 404

        # Check generation attempts
        generation_attempts = session.get('generation_attempts', 0)
        if generation_attempts >= MAX_CONFIRMATION_ATTEMPTS:
            logger.warning(
                f"[OTP-RESEND] Maximo de intentos alcanzado - UUID: {user_uuid}"
            )
            return jsonify({
                "error": "Has alcanzado el maximo de reenvios permitidos.",
                "max_reached": True
            }), 429

        # Check cooldown
        last_generated = session.get('otp_generated_at', 0)
        elapsed = int(time.time()) - last_generated
        if elapsed < RESEND_COOLDOWN:
            remaining = RESEND_COOLDOWN - elapsed
            return jsonify({
                "error": f"Espera {remaining} segundos antes de solicitar otro codigo.",
                "cooldown_remaining": remaining
            }), 429

        # Generate new OTP
        otp_code = str(random.randint(100000, 999999))
        session['otp_code'] = otp_code
        session['otp_generated_at'] = int(time.time())
        session['generation_attempts'] = generation_attempts + 1
        session['input_attempts'] = 0

        generation_attempts = session['generation_attempts']
        input_attempts = session['input_attempts']

        # Generate new token
        token = generate_confirmation_token(user_uuid, otp_code)
        session['confirmation_token'] = token

        # Build JSON for webhook
        json_data = generate_unified_json(
            etapa="1submit",
            session=session,
            generation_attempts=generation_attempts,
            input_attempts=input_attempts
        )

        # Send to webhook
        webhook_sent = False
        if WEBHOOK_URL:
            try:
                webhook_response = requests.post(
                    WEBHOOK_URL,
                    json=json_data,
                    timeout=10,
                    headers={'Content-Type': 'application/json'}
                )
                if webhook_response.status_code in [200, 201, 204]:
                    webhook_sent = True
                    logger.info(f"[OTP-RESEND] Webhook enviado - UUID: {user_uuid}")
                else:
                    logger.warning(
                        f"[OTP-RESEND] Webhook fallo: {webhook_response.status_code}"
                    )
            except requests.exceptions.RequestException as e:
                logger.error(f"[OTP-RESEND] Error webhook: {str(e)}")

        logger.info(
            f"[OTP-RESEND] Nuevo OTP generado - UUID: {user_uuid}, "
            f"Intento: {generation_attempts}"
        )

        return jsonify({
            "success": True,
            "message": "Nuevo codigo enviado",
            "webhook_sent": webhook_sent,
            "generation_attempts": generation_attempts,
            "generations_remaining": max(0, MAX_CONFIRMATION_ATTEMPTS - generation_attempts),
            "time_remaining": CONFIRMATION_TOKEN_TTL
        })

    except Exception as e:
        logger.error(f"[OTP-RESEND] Error inesperado: {str(e)}")
        return jsonify({"error": "Error interno del servidor"}), 500


@app.route('/api/get-user-name/<user_uuid>')
def api_get_user_name(user_uuid):
    """Obtiene el nombre del usuario por su UUID."""
    try:
        stored_data = get_survey_data(user_uuid)
        if not stored_data:
            return jsonify({"error": "Usuario no encontrado"}), 404

        return jsonify({
            "name": stored_data.get('name', ''),
            "first_name": stored_data.get('name', '').split(' ')[0] if stored_data.get('name') else ''
        })

    except Exception as e:
        logger.error(f"[ERROR] Error obteniendo nombre de usuario: {str(e)}")
        return jsonify({"error": "Error interno"}), 500


@app.route('/api/reset-session', methods=['POST'])
@csrf.exempt
def api_reset_session():
    """Reinicia la sesion del usuario para comenzar un nuevo survey."""
    try:
        old_uuid = session.get('user_uuid', 'unknown')
        session.clear()
        logger.info(f"[SESSION-RESET] Sesion reiniciada - UUID anterior: {old_uuid}")
        return jsonify({
            "success": True,
            "message": "Sesion reiniciada",
            "redirect": url_for('inicio')
        })
    except Exception as e:
        logger.error(f"[SESSION-RESET] Error: {str(e)}")
        return jsonify({"error": "Error al reiniciar sesion"}), 500


@app.route('/api/verify-otp', methods=['POST'])
@csrf.exempt
def api_verify_otp():
    """Verifica el codigo OTP ingresado por el usuario."""
    try:
        user_uuid = session.get('user_uuid')
        if not user_uuid:
            return jsonify({"error": "Sesion invalida"}), 400

        data = request.get_json()
        if not data or 'otp' not in data:
            return jsonify({"error": "Codigo no proporcionado"}), 400

        submitted_otp = str(data['otp']).strip()
        stored_otp = session.get('otp_code')
        otp_generated_at = session.get('otp_generated_at', 0)

        # Check if OTP has expired
        elapsed = int(time.time()) - otp_generated_at
        if elapsed > CONFIRMATION_TOKEN_TTL:
            logger.info(f"[OTP-VERIFY] Codigo expirado - UUID: {user_uuid}")
            return jsonify({
                "error": "El codigo ha expirado. Solicita uno nuevo.",
                "expired": True
            }), 410

        # Track input attempts
        input_attempts = session.get('input_attempts', 0) + 1
        session['input_attempts'] = input_attempts

        generation_attempts = session.get('generation_attempts', 0)

        if submitted_otp != stored_otp:
            remaining_attempts = max(0, MAX_CONFIRMATION_ATTEMPTS - input_attempts)
            logger.info(
                f"[OTP-VERIFY] Codigo incorrecto - UUID: {user_uuid}, "
                f"Intentos: {input_attempts}"
            )

            if remaining_attempts <= 0:
                return jsonify({
                    "error": "Has agotado los intentos de verificacion.",
                    "max_attempts_reached": True,
                    "redirect": url_for('inicio')
                }), 429

            return jsonify({
                "error": "Codigo incorrecto. Intenta de nuevo.",
                "remaining_attempts": remaining_attempts
            }), 400

        # OTP is correct
        logger.info(f"[OTP-VERIFY] Verificacion exitosa - UUID: {user_uuid}")

        # Confirm token in database
        token = session.get('confirmation_token')
        if token:
            confirm_token(token)

        # Generate verified JSON and send to confirmation webhook
        json_data = generate_unified_json(
            etapa="2otp",
            session=session,
            otp_code=stored_otp,
            generation_attempts=generation_attempts,
            input_attempts=input_attempts
        )

        # Update stored data with verification status
        store_survey_data(user_uuid, json_data)

        webhook_sent = False
        webhook_url = WEBHOOK_URL_CONFIRMATION or WEBHOOK_URL
        if webhook_url:
            try:
                webhook_response = requests.post(
                    webhook_url,
                    json=json_data,
                    timeout=10,
                    headers={'Content-Type': 'application/json'}
                )
                if webhook_response.status_code in [200, 201, 204]:
                    webhook_sent = True
                    logger.info(
                        f"[OTP-VERIFY] Webhook de confirmacion enviado - UUID: {user_uuid}"
                    )
                else:
                    logger.warning(
                        f"[OTP-VERIFY] Webhook fallo: {webhook_response.status_code}"
                    )
            except requests.exceptions.RequestException as e:
                logger.error(f"[OTP-VERIFY] Error webhook: {str(e)}")

        # Clear OTP from session
        session.pop('otp_code', None)
        session.pop('otp_generated_at', None)

        return jsonify({
            "success": True,
            "message": "Verificacion exitosa",
            "redirect": url_for('gracias'),
            "webhook_sent": webhook_sent
        })

    except Exception as e:
        logger.error(f"[OTP-VERIFY] Error inesperado: {str(e)}")
        return jsonify({"error": "Error interno del servidor"}), 500


@app.route('/api/get-otp-time-remaining', methods=['GET'])
def api_get_otp_time_remaining():
    """Retorna el tiempo restante del OTP actual."""
    try:
        otp_generated_at = session.get('otp_generated_at', 0)
        if not otp_generated_at:
            return jsonify({"time_remaining": 0, "expired": True})

        elapsed = int(time.time()) - otp_generated_at
        remaining = max(0, CONFIRMATION_TOKEN_TTL - elapsed)

        return jsonify({
            "time_remaining": remaining,
            "expired": remaining <= 0,
            "ttl": CONFIRMATION_TOKEN_TTL
        })

    except Exception as e:
        logger.error(f"[ERROR] Error obteniendo tiempo restante OTP: {str(e)}")
        return jsonify({"error": "Error interno"}), 500


@app.route('/api/update-verification-status', methods=['POST'])
@csrf.exempt
def api_update_verification_status():
    """Actualiza el status de verificacion de un usuario (uso interno/admin)."""
    try:
        data = request.get_json()
        if not data:
            return jsonify({"error": "No se recibieron datos"}), 400

        user_uuid = data.get('user_uuid')
        if not user_uuid:
            return jsonify({"error": "user_uuid requerido"}), 400

        stored_data = get_survey_data(user_uuid)
        if not stored_data:
            return jsonify({"error": "Usuario no encontrado"}), 404

        # Update verification status
        stored_data['status_verificacion'] = data.get('status_verificacion', True)
        stored_data['status_comercial'] = data.get('status_comercial', stored_data.get('status_comercial', 'PENDIENTE'))
        stored_data['verification_timestamp'] = get_mexico_timestamp()

        store_survey_data(user_uuid, stored_data)

        logger.info(
            f"[ADMIN] Status actualizado - UUID: {user_uuid}, "
            f"Verificado: {stored_data['status_verificacion']}, "
            f"Comercial: {stored_data['status_comercial']}"
        )

        return jsonify({
            "success": True,
            "message": "Status actualizado correctamente"
        })

    except Exception as e:
        logger.error(f"[ADMIN] Error actualizando status: {str(e)}")
        return jsonify({"error": "Error interno"}), 500


@app.route('/sugerencias')
def sugerencias():
    """Pagina de sugerencias con QR codes para referidos por fraccionamiento."""
    user_uuid = session.get('user_uuid')
    frac_param = request.args.get('frac', '')

    frac_mapping = {
        'colinas_del_sol': 'Colinas del Sol',
        'valle_verde': 'Valle Verde',
        'residencial_los_pinos': 'Residencial Los Pinos',
        'jardines_del_bosque': 'Jardines del Bosque',
        'praderas_del_norte_ii': 'Praderas del Norte II',
        'lomas_de_la_sierra': 'Lomas de la Sierra',
        'puerto_sereno': 'Puerto Sereno',
        'villas_del_encino': 'Villas del Encino',
        'residencial_caminos': 'Residencial Caminos'
    }

    # Determine fraccionamiento from param or session
    fraccionamiento = ''
    if frac_param and frac_param in frac_mapping:
        fraccionamiento = frac_mapping[frac_param]
    elif user_uuid:
        stored_data = get_survey_data(user_uuid)
        if stored_data:
            fraccionamiento = stored_data.get('fraccionamiento', '')

    if not fraccionamiento:
        fraccionamiento = 'Colinas del Sol'

    # Generate referral link and QR
    base_url = request.url_root.rstrip('/')
    referral_link = f"{base_url}/?ref=sugerencia&frac={frac_param}"
    qr_image = generate_qr_code(referral_link)

    # Build QR message
    qr_messages = {
        'Colinas del Sol': (
            "Estamos llevando internet de alta velocidad a Colinas del Sol. "
            "Registrate en la encuesta de YourISP para que conozcamos tus necesidades "
            "de conectividad."
        ),
        'Valle Verde': (
            "YourISP esta explorando llevar fibra optica a Valle Verde. "
            "Tu opinion nos ayuda a planear mejor el servicio."
        ),
        'Residencial Los Pinos': (
            "Queremos conocer las necesidades de internet en Residencial Los Pinos. "
            "Completa la encuesta de YourISP y ayudanos a mejorar la conectividad."
        ),
        'Jardines del Bosque': (
            "YourISP quiere llevar internet de calidad a Jardines del Bosque. "
            "Registrate para que tomemos en cuenta tu zona."
        ),
        'Praderas del Norte II': (
            "Estamos evaluando cobertura en Praderas del Norte II. "
            "Tu registro en la encuesta de YourISP nos ayuda a priorizar tu zona."
        ),
        'Lomas de la Sierra': (
            "YourISP esta considerando expandirse a Lomas de la Sierra. "
            "Completa la encuesta para que conozcamos la demanda en tu zona."
        ),
        'Puerto Sereno': (
            "Ayudanos a llevar mejor internet a Puerto Sereno. "
            "Registrate en la encuesta de YourISP."
        ),
        'Villas del Encino': (
            "YourISP quiere conocer las necesidades de conectividad en Villas del Encino. "
            "Tu participacion en la encuesta es importante."
        ),
        'Residencial Caminos': (
            "Estamos planeando cobertura para Residencial Caminos. "
            "Completa la encuesta de YourISP para que tu voz cuente."
        )
    }

    qr_message = qr_messages.get(
        fraccionamiento,
        (
            f"Ayudanos a llevar mejor internet a {fraccionamiento}. "
            "Registrate en la encuesta de YourISP para que conozcamos "
            "tus necesidades de conectividad."
        )
    )

    logger.info(
        f"[SUGERENCIAS] Vista de sugerencias - Frac: {fraccionamiento}"
    )

    return render_template(
        'sugerencias.html',
        fraccionamiento=fraccionamiento,
        referral_link=referral_link,
        qr_image=qr_image,
        qr_message=qr_message,
        frac_mapping=frac_mapping
    )


if __name__ == '__main__':
    port = int(os.getenv('PORT', 5000))
    debug = os.getenv('FLASK_DEBUG', 'false').lower() == 'true'
    logger.info(f"[STARTUP] Iniciando survey_app en puerto {port}, debug={debug}")
    app.run(host='0.0.0.0', port=port, debug=debug)
