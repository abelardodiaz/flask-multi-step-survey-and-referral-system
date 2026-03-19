# Technical Flow: Flask + n8n + Google Sheets

# DETAILED TECHNICAL IMPLEMENTATION

**Architecture:** Flask Survey App -> n8n Workflows -> Google Sheets + WhatsApp API + Telegram Bot

---

## Flujo Tecnico End-to-End

### 1. Usuario Completa Encuesta (Flask Survey)

#### Datos Capturados:
```python
survey_data = {
    "user_uuid": "abc123-def456-ghi789",
    "timestamp": "2025-09-11T15:30:45Z",
    "name": "Maria Gonzalez Rodriguez",
    "phone": "5551234567",
    "fraccionamiento": "Residencial Los Pinos",
    "otro_fraccionamiento": "",
    "street": "Boulevard Norte",
    "house_number": "025",
    "address": "Boulevard Norte #025",
    "conexion_actual": "Sin internet",
    "problemas_actuales": ["velocidad_lenta", "cobertura_deficiente"],
    "mas_importante": "velocidad",
    "velocidad_necesaria": "50_mbps",
    "comentarios": "Trabajo desde casa y necesito conexion estable",
    "referral_from": "",
    "referral_code": "mGz9kPq2xY8nV3sL4bR7"
}
```

#### Flask Endpoint `/submit-survey`:
```python
@app.route('/submit-survey', methods=['POST'])
def submit_survey():
    try:
        data = request.get_json()

        # Validacion server-side
        if not validate_survey_data(data):
            return jsonify({"success": False, "error": "Datos invalidos"}), 400

        # Envio a n8n webhook
        n8n_response = requests.post(
            'https://your-n8n-instance.example.com/webhook/survey-receive',
            json=data,
            timeout=10
        )

        if n8n_response.status_code == 200:
            return jsonify({
                "success": True,
                "redirect_url": f"/gracias?uuid={data['user_uuid']}"
            })
        else:
            raise Exception("n8n webhook failed")

    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500
```

---

## n8n Workflow 1: Procesamiento de Encuesta

### Nodes Sequence:
```
[Webhook Trigger] -> [Data Validation] -> [Google Sheets Insert] -> [Telegram Notification] -> [Schedule WhatsApp] -> [Response]
```

### Node 1: Webhook Trigger
- **URL:** `https://your-n8n-instance.example.com/webhook/survey-receive`
- **Method:** POST
- **Authentication:** None (internal)
- **Response:** `{"status": "received", "uuid": "{{$json.user_uuid}}"}`

### Node 2: Data Validation & Enhancement
```javascript
// Validacion y formateo adicional
const data = $input.first().json;

// Formatear telefono para WhatsApp
const cleanPhone = data.phone.replace(/\D/g, '');
const whatsappNumber = `52${cleanPhone}`;

// Descripcion de velocidad
const velocityDescriptions = {
    "20_mbps": "uso basico (1-3 dispositivos)",
    "50_mbps": "familia promedio (3-6 dispositivos)",
    "100_mbps": "familia numerosa (10+ dispositivos)",
    "200_plus_mbps": "uso intensivo (trabajo remoto/streaming 4K)"
};

return [{
    ...data,
    whatsapp_number: whatsappNumber,
    velocity_description: velocityDescriptions[data.velocidad_necesaria],
    status_verificacion: "NUEVO",
    status_comercial: "PENDIENTE",
    fecha_recepcion: new Date().toISOString(),
    problemas_str: data.problemas_actuales.join(", ")
}];
```

### Node 3: Google Sheets Insert

**Spreadsheet:** `Survey-Prospectos-2025`
**Sheet:** `Prospectos`

**Columnas Google Sheets:**

| Col | Campo | Tipo | Descripcion |
|-----|-------|------|-------------|
| A | UUID | Text | ID unico del usuario |
| B | Timestamp | DateTime | Fecha/hora completado |
| C | Nombre | Text | Nombre completo validado |
| D | WhatsApp | Text | Formato XXX-XXX-XXXX |
| E | WhatsApp_API | Text | Formato 52XXXXXXXXXX |
| F | Fraccionamiento | Text | Residencial Los Pinos, Lomas de la Sierra, etc. |
| G | Otro_Fraccionamiento | Text | Si selecciono "Otro" |
| H | Calle | Text | Direccion autocompletada |
| I | Numero_Casa | Text | Formato 001, 025, 123 |
| J | Direccion_Completa | Text | "Calle #Numero" |
| K | Conexion_Actual | Text | Sin internet, Fibra, etc. |
| L | Problemas | Text | Lista separada por comas |
| M | Mas_Importante | Text | velocidad/precio/soporte/confiabilidad |
| N | Velocidad_Necesaria | Text | 20/50/100/200+ Mbps |
| O | Velocidad_Descripcion | Text | Descripcion de uso |
| P | Comentarios | Text | Campo libre opcional |
| Q | Status_Verificacion | Text | NUEVO/VERIFICADO/SIN_WHATSAPP |
| R | Fecha_Verificacion | DateTime | Cuando confirmo WhatsApp |
| S | Status_Comercial | Text | PENDIENTE/CONTACTADO/COTIZADO/CERRADO |
| T | Fecha_Contacto | DateTime | Primera llamada comercial |
| U | Resultado_Contacto | Text | INTERESADO/NO_RESPONDE/DESCARTADO |
| V | Notas_Comercial | Text | Observaciones equipo ventas |
| W | Referral_From | Text | Codigo de quien lo refirio |
| X | Referral_Code | Text | Su codigo unico para referir |
| Y | Fecha_Recepcion | DateTime | Timestamp n8n |

**Google Sheets Insert Config:**
```json
{
  "range": "Prospectos!A:Y",
  "values": [
    [
      "{{$node['Data Validation'].json['user_uuid']}}",
      "{{$node['Data Validation'].json['timestamp']}}",
      "{{$node['Data Validation'].json['name']}}",
      "{{$node['Data Validation'].json['phone']}}",
      "{{$node['Data Validation'].json['whatsapp_number']}}",
      "{{$node['Data Validation'].json['fraccionamiento']}}",
      "{{$node['Data Validation'].json['otro_fraccionamiento']}}",
      "{{$node['Data Validation'].json['street']}}",
      "{{$node['Data Validation'].json['house_number']}}",
      "{{$node['Data Validation'].json['address']}}",
      "{{$node['Data Validation'].json['conexion_actual']}}",
      "{{$node['Data Validation'].json['problemas_str']}}",
      "{{$node['Data Validation'].json['mas_importante']}}",
      "{{$node['Data Validation'].json['velocidad_necesaria']}}",
      "{{$node['Data Validation'].json['velocity_description']}}",
      "{{$node['Data Validation'].json['comentarios']}}",
      "{{$node['Data Validation'].json['status_verificacion']}}",
      "",
      "{{$node['Data Validation'].json['status_comercial']}}",
      "",
      "",
      "",
      "{{$node['Data Validation'].json['referral_from']}}",
      "{{$node['Data Validation'].json['referral_code']}}",
      "{{$node['Data Validation'].json['fecha_recepcion']}}"
    ]
  ]
}
```

### Node 4: Telegram Notification (Administrador)

**Bot Token:** `[TELEGRAM_BOT_TOKEN]`
**Chat ID:** `[ADMIN_CHAT_ID]`

**Mensaje:**
```
NUEVO PROSPECTO - Survey

Nombre: {{$node['Data Validation'].json['name']}}
Telefono: {{$node['Data Validation'].json['phone']}}
Zona: {{$node['Data Validation'].json['fraccionamiento']}} - {{$node['Data Validation'].json['address']}}
Necesita: {{$node['Data Validation'].json['velocidad_necesaria']}} ({{$node['Data Validation'].json['velocity_description']}})
Conexion actual: {{$node['Data Validation'].json['conexion_actual']}}
Prioridad: {{$node['Data Validation'].json['mas_importante']}}

Problemas: {{$node['Data Validation'].json['problemas_str']}}
{{#if $node['Data Validation'].json['comentarios']}}Comentarios: {{$node['Data Validation'].json['comentarios']}}{{/if}}

Timestamp: {{$node['Data Validation'].json['timestamp']}}
UUID: {{$node['Data Validation'].json['user_uuid']}}

---
Procesando verificacion WhatsApp...
```

### Node 5: Schedule WhatsApp (Wait 3 minutes)
- **Wait:** 3 minutes
- **Next:** Trigger "WhatsApp Verification Workflow"

---

## n8n Workflow 2: Verificacion WhatsApp

### Nodes Sequence:
```
[Schedule Trigger] -> [WhatsApp Send] -> [Wait for Response] -> [Update Sheets] -> [Commercial Queue]
```

### Node 1: WhatsApp API Send

**API Endpoint:** WhatsApp Business API
**Number:** `{{whatsapp_number}}` (52XXXXXXXXXX format)

**Message Template:**
```
Hola {{name}}

Recibimos tu interes en Internet RESIDENCIAL para {{fraccionamiento}}.

Este numero WhatsApp esta correcto?
Responde "SI" para confirmar

YourISP - Internet service provider
[YOUR-TELECOM-LICENSE]
```

### Node 2: Webhook Wait for Response
- **Webhook URL:** `https://your-n8n-instance.example.com/webhook/whatsapp-response`
- **Timeout:** 24 hours
- **Expected Response:** "SI", "si"

### Node 3: Update Google Sheets (if confirmed)
```javascript
// Si respuesta = "SI"
const updateData = {
    "range": `Prospectos!Q${rowNumber}:S${rowNumber}`,
    "values": [
        [
            "VERIFICADO",
            new Date().toISOString(),
            "CONTACTADO_PENDIENTE"
        ]
    ]
};
```

### Node 4: Telegram Alert (Admin)
```
VERIFICADO: {{name}} - {{fraccionamiento}}
WhatsApp confirmado: {{phone}}
Programado para contacto comercial

Status: Listo para equipo de ventas
```

### Node 5: Schedule Commercial Contact
- **Wait:** 24 hours
- **Condition:** Status = "VERIFICADO"
- **Next:** Trigger "Commercial Contact Workflow"

---

## n8n Workflow 3: Contacto Comercial

### Nodes Sequence:
```
[Schedule Trigger] -> [Get Sheet Data] -> [Personalize Message] -> [WhatsApp Commercial] -> [Update CRM]
```

### Node 1: Get Sheet Data
- **Lookup:** Find row by UUID
- **Return:** All prospect data for personalization

### Node 2: Personalize Commercial Message
```javascript
const data = $input.first().json;

const priorityMessages = {
    "velocidad": "que priorice velocidad y estabilidad de conexion",
    "precio": "con excelente relacion calidad-precio",
    "soporte": "con soporte tecnico 24/7 garantizado",
    "confiabilidad": "con garantia de uptime del 99.5%"
};

const message = `Hola ${data.name}!

Confirmamos factibilidad tecnica en ${data.fraccionamiento}.

Tenemos propuesta especifica para tu zona que incluye ${data.velocidad_necesaria} para ${data.velocity_description}.

Detectamos que tu prioridad es ${data.mas_importante}, y tenemos soluciones ideales ${priorityMessages[data.mas_importante]}.

Tienes 10 minutos para una llamada hoy o manana?

Att: YourISP Sales Team
+1 (555) 123-4567`;

return [{ ...data, commercial_message: message }];
```

### Node 3: WhatsApp Commercial Send
- **Target:** Verified WhatsApp number
- **Message:** Personalized commercial message
- **Track:** Message ID for responses

### Node 4: Update CRM Status
```json
{
    "range": "Prospectos!S:T",
    "values": [
        [
            "CONTACTADO",
            "{{new Date().toISOString()}}"
        ]
    ]
}
```

---

## Google Sheets Formulas y Analytics

### Hoja "Dashboard":

**Contadores Automaticos:**
```
=COUNTIF(Prospectos!Q:Q,"NUEVO")           // Pendientes verificacion
=COUNTIF(Prospectos!Q:Q,"VERIFICADO")      // Verificados
=COUNTIF(Prospectos!S:S,"CONTACTADO")      // Contactados
=COUNTIFS(Prospectos!F:F,"Residencial Los Pinos",Prospectos!Q:Q,"VERIFICADO")  // Por fraccionamiento
```

**Conversion Rates:**
```
=COUNTIF(Prospectos!Q:Q,"VERIFICADO")/COUNTA(Prospectos!Q:Q)*100  // % Verificacion
=COUNTIF(Prospectos!S:S,"CONTACTADO")/COUNTIF(Prospectos!Q:Q,"VERIFICADO")*100  // % Contacto
```

### Filtros Predefinidos:
- **View 1:** "Pendientes Verificacion" (Status_Verificacion = "NUEVO")
- **View 2:** "Listos para Contactar" (Status_Verificacion = "VERIFICADO" AND Status_Comercial = "CONTACTADO_PENDIENTE")
- **View 3:** "En Proceso Comercial" (Status_Comercial = "CONTACTADO")
- **View 4:** "Por Fraccionamiento" (Group by Fraccionamiento)

---

## Configuracion Tecnica

### Variables de Entorno (Flask):
```bash
N8N_WEBHOOK_SURVEY=https://your-n8n-instance.example.com/webhook/survey-receive
WHATSAPP_API_KEY=[secret_key]
TELEGRAM_BOT_TOKEN=[bot_token]
ADMIN_TELEGRAM_CHAT=[chat_id]
```

### n8n Environment Variables:
```bash
GOOGLE_SHEETS_ID=1abc123def456ghi789
WHATSAPP_API_URL=https://api.whatsapp.com/send
TELEGRAM_BOT_TOKEN=[bot_token]
ADMIN_CHAT_ID=[chat_id]
```

### Google Sheets API Permissions:
- **Scope:** `https://www.googleapis.com/auth/spreadsheets`
- **Service Account:** n8n-survey-service@project.iam.gserviceaccount.com
- **Permissions:** Editor access to spreadsheet

---

## Monitoreo y Debugging

### Webhooks de Testing:
- **`/test-webhook`** - Simula encuesta completa
- **`/test-whatsapp`** - Prueba envio WhatsApp
- **`/test-telegram`** - Prueba notificacion admin

### Logs Requeridos:
```python
logger.info(f"Survey received: {data['user_uuid']}")
logger.info(f"n8n response: {n8n_response.status_code}")
logger.error(f"Webhook failed: {str(e)}")
```

### Health Checks:
- **Flask:** `/health` endpoint
- **n8n:** Workflow execution status
- **Google Sheets:** API response times
- **WhatsApp API:** Message delivery status

---

Este flujo tecnico garantiza **procesamiento automatico end-to-end** con **monitoreo completo**, **recovery automatico** en caso de fallos, y **escalabilidad** para manejar cientos de leads diarios sin intervencion manual.
