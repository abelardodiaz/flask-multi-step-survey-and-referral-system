# JSON Schema para Webhook - Ejemplo Completo

## JSON enviado desde Survey JavaScript al Flask `/submit-survey`

### Ejemplo Completo (Todos los campos):
```json
{
  "user_uuid": "uuid-a1b2c3d4e-f5g6h7i8j-1k2l3m4n5o",
  "timestamp": "2025-09-11T20:45:30.123Z",
  "name": "Maria Gonzalez Rodriguez",
  "phone": "5551234567",
  "fraccionamiento": "Residencial Los Pinos",
  "otro_fraccionamiento": "",
  "street": "Boulevard Norte",
  "house_number": "025",
  "address": "Boulevard Norte #025",
  "conexion_actual": "sin_internet",
  "problemas_actuales": [
    "velocidad_lenta",
    "conexion_inestable",
    "cobertura_deficiente"
  ],
  "mas_importante": "velocidad",
  "velocidad_necesaria": "50_mbps",
  "comentarios": "Trabajo desde casa y necesito conexion estable para videoconferencias",
  "referral_from": "mK9pL2qR8sT5uV3wX7yZ",
  "referral_code": "nQ6rS4tU9vW2xY5zA8bC"
}
```

### Ejemplo con "Otro fraccionamiento":
```json
{
  "user_uuid": "uuid-x9y8z7w6v-u5t4s3r2q-p1o0n9m8l7",
  "timestamp": "2025-09-11T20:47:15.456Z",
  "name": "Juan Carlos Perez Lopez",
  "phone": "5512345678",
  "fraccionamiento": "otro",
  "otro_fraccionamiento": "Las Palmas Residencial",
  "street": "Calle de los Rosales",
  "house_number": "142",
  "address": "Calle de los Rosales #142",
  "conexion_actual": "satelital",
  "problemas_actuales": [
    "soporte_lento",
    "sobrecarga_dispositivos"
  ],
  "mas_importante": "confiabilidad",
  "velocidad_necesaria": "100_mbps",
  "comentarios": "",
  "referral_from": "",
  "referral_code": "dE7fG1hI4jK6lM9nO2pQ"
}
```

### Ejemplo Minimo (Solo campos requeridos):
```json
{
  "user_uuid": "uuid-f4g5h6i7j-k8l9m0n1o-p2q3r4s5t6",
  "timestamp": "2025-09-11T20:48:45.789Z",
  "name": "Ana Patricia Morales",
  "phone": "3312987654",
  "fraccionamiento": "Lomas de la Sierra",
  "otro_fraccionamiento": "",
  "street": "Calle del Puerto",
  "house_number": "003",
  "address": "Calle del Puerto #003",
  "conexion_actual": "fibra_optica",
  "problemas_actuales": [],
  "mas_importante": "precio",
  "velocidad_necesaria": "20_mbps",
  "comentarios": "",
  "referral_from": "",
  "referral_code": "u7v8w9x0y1z2a3b4c5d6"
}
```

## Validaciones Aplicadas

### Client-side (JavaScript):
- `name`: Minimo 2 palabras separadas por espacio
- `phone`: Exactamente 10 digitos numericos con mascara automatica
- `fraccionamiento`: Seleccion requerida
- `street` + `house_number`: Requeridos, numero formateado a 3 digitos
- `conexion_actual`: Seleccion requerida
- `mas_importante`: Seleccion requerida
- `velocidad_necesaria`: Seleccion requerida
- `user_uuid`: Generado automaticamente si no existe
- `timestamp`: ISO string generado automaticamente
- `referral_code`: 20 caracteres alfanumericos unicos

### Campos Opcionales:
- `otro_fraccionamiento`: Solo requerido si fraccionamiento = "otro"
- `problemas_actuales`: Array vacio si no se selecciona nada
- `comentarios`: String vacio si no se completa
- `referral_from`: Obtenido de URL parameter ?r=xxx

## Valores Esperados por Campo

### fraccionamiento:
- `"Residencial Los Pinos"`, `"Lomas de la Sierra"`, `"Praderas del Norte I"`, `"Praderas del Norte II"`, `"Colinas del Sol"`, `"otro"`

### conexion_actual:
- `"sin_internet"`, `"fibra_optica"`, `"satelital"`, `"datos_moviles"`

### problemas_actuales (array):
- `"velocidad_lenta"`, `"conexion_inestable"`, `"sobrecarga_dispositivos"`
- `"cobertura_deficiente"`, `"soporte_lento"`, `"atencion_deficiente"`, `"sin_internet"`

### mas_importante:
- `"velocidad"`, `"confiabilidad"`, `"precio"`, `"soporte"`

### velocidad_necesaria:
- `"20_mbps"`, `"50_mbps"`, `"100_mbps"`, `"200_plus_mbps"`

## Flujo Completo

1. **Usuario completa formulario** -> JavaScript valida datos
2. **JavaScript genera JSON** -> Envia POST a `/submit-survey`
3. **Flask valida JSON** -> Envia a webhook n8n
4. **n8n procesa datos** -> Inserta en Google Sheets + Telegram + WhatsApp
5. **Flask responde** -> `{"success": true, "redirect_url": "/gracias?uuid=xxx"}`
6. **JavaScript redirige** -> Pagina de gracias con sistema referidos

## JSON Schema Validado

Este JSON incluye todos los campos necesarios para:
- Insercion en Google Sheets (25 columnas)
- Personalizacion de mensajes WhatsApp
- Segmentacion por fraccionamiento + velocidad + prioridad
- Tracking de referidos y conversion
- Notificaciones Telegram con datos completos
