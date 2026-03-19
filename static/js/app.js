// Utility Functions
/**
 * Extrae el primer nombre de un nombre completo
 * @param {string} fullName - Nombre completo (ej: "Juan Perez", "Juan Perez Meza")
 * @returns {string} - Solo el primer nombre (ej: "Juan")
 */
function getFirstName(fullName) {
    if (!fullName || typeof fullName !== 'string') return '';
    return fullName.trim().split(' ')[0];
}

// Multi-step form JavaScript
document.addEventListener('DOMContentLoaded', function() {
    // Elementos del DOM
    const fraccionamientoSelect = document.getElementById('fraccionamiento');
    const otherFraccionamiento = document.getElementById('otherFraccionamiento');
    const otroError = document.getElementById('otroError');
    const surveyForm = document.getElementById('surveyForm');
    const loadingMessage = document.getElementById('loadingMessage');
    const errorMessage = document.getElementById('errorMessage');
    const retryButton = document.getElementById('retryButton');
    const themeToggle = document.getElementById('themeToggle');

    // Multi-step form elements
    const stepIndicator = document.getElementById('stepIndicator');
    const progressText = document.getElementById('progressText');
    const progressFill = document.getElementById('progressFill');
    const steps = {
        1: { element: document.getElementById('step1'), title: 'Informacion basica' },
        2: { element: document.getElementById('step2'), title: 'Tipo de conexion' },
        3: { element: document.getElementById('step3'), title: 'Problemas actuales' },
        4: { element: document.getElementById('step4'), title: 'Prioridades' },
        5: { element: document.getElementById('step5'), title: 'Velocidad necesaria' },
        6: { element: document.getElementById('step6'), title: 'Comentarios' }
    };
    let currentStep = 1;
    const totalSteps = 6;

    // Inicializar tema desde localStorage o usar preferencia del sistema
    const initializeTheme = () => {
        const savedTheme = localStorage.getItem('theme');
        const prefersDark = window.matchMedia('(prefers-color-scheme: dark)').matches;

        if (savedTheme === 'dark' || (!savedTheme && prefersDark)) {
            document.documentElement.classList.add('dark');
            if (themeToggle) themeToggle.setAttribute('aria-checked', 'true');
        } else {
            document.documentElement.classList.remove('dark');
            if (themeToggle) themeToggle.setAttribute('aria-checked', 'false');
        }
    };

    // Funcion para cambiar tema
    const toggleTheme = () => {
        const isDark = document.documentElement.classList.contains('dark');

        if (isDark) {
            document.documentElement.classList.remove('dark');
            localStorage.setItem('theme', 'light');
            themeToggle.setAttribute('aria-checked', 'false');
        } else {
            document.documentElement.classList.add('dark');
            localStorage.setItem('theme', 'dark');
            themeToggle.setAttribute('aria-checked', 'true');
        }
    };

    // Event listener para el toggle de tema
    if (themeToggle) {
        themeToggle.addEventListener('click', toggleTheme);
    }

    // Inicializar tema al cargar la pagina
    initializeTheme();

    // Funcion para actualizar la barra de progreso
    const updateProgress = () => {
        const progressPercentage = (currentStep / totalSteps) * 100;
        if (progressFill) {
            progressFill.style.width = `${progressPercentage}%`;
        }
        if (stepIndicator) {
            stepIndicator.textContent = `${currentStep} de ${totalSteps}`;
        }
        if (progressText && steps[currentStep]) {
            progressText.textContent = steps[currentStep].title;
        }
    };

    // Funcion para mostrar el paso actual
    const showStep = (stepNumber) => {
        // Ocultar todos los pasos
        Object.keys(steps).forEach(key => {
            if (steps[key].element) {
                steps[key].element.classList.add('hidden');
            }
        });

        // Mostrar el paso actual
        if (steps[stepNumber] && steps[stepNumber].element) {
            steps[stepNumber].element.classList.remove('hidden');
            steps[stepNumber].element.classList.add('fade-in');
        }

        currentStep = stepNumber;
        updateProgress();
    };

    // Funcion para validar el paso actual
    const validateCurrentStep = () => {
        switch(currentStep) {
            case 1:
                const name = document.getElementById('name');
                const phone = document.getElementById('phone');
                const fraccionamiento = document.getElementById('fraccionamiento');

                // Validar nombre completo (minimo 2 palabras)
                if (!name.value.trim()) {
                    name.focus();
                    utils.showNotification('Por favor ingresa tu nombre completo', 'error');
                    return false;
                }
                const nameWords = name.value.trim().split(/\s+/).filter(word => word.length > 0);
                if (nameWords.length < 2) {
                    name.focus();
                    utils.showNotification('Por favor ingresa tu nombre completo (nombre y apellido)', 'error');
                    return false;
                }

                // Validar telefono (exactamente 10 digitos)
                const phoneNumbers = phone.value.replace(/\D/g, '');
                if (phoneNumbers.length !== 10) {
                    phone.focus();
                    utils.showNotification('El numero de telefono debe tener exactamente 10 digitos', 'error');
                    return false;
                }

                // Validar fraccionamiento
                if (!fraccionamiento.value) {
                    fraccionamiento.focus();
                    utils.showNotification('Por favor selecciona tu fraccionamiento', 'error');
                    return false;
                }
                if (fraccionamiento.value === 'otro') {
                    const otroInput = document.getElementById('otroFraccionamientoInput');
                    if (!otroInput.value.trim()) {
                        otroInput.focus();
                        utils.showNotification('Por favor especifica el nombre del fraccionamiento', 'error');
                        return false;
                    }
                }

                // Validar direccion
                const street = document.getElementById('street');
                const houseNumber = document.getElementById('houseNumber');

                if (!street.value.trim()) {
                    street.focus();
                    utils.showNotification('Por favor ingresa la calle', 'error');
                    return false;
                }
                if (!houseNumber.value.trim()) {
                    houseNumber.focus();
                    utils.showNotification('Por favor ingresa el numero de casa', 'error');
                    return false;
                }

                // Formatear numero de casa con ceros si es necesario
                if (houseNumber.value.length < 3) {
                    houseNumber.value = houseNumber.value.padStart(3, '0');
                }

                // Sincronizar campos de direccion
                const hiddenAddress = document.getElementById('hiddenAddress');
                if (hiddenAddress) {
                    hiddenAddress.value = `${street.value} #${houseNumber.value}`;
                }
                return true;

            case 2:
                const conexionActual = document.querySelector('input[name="conexion_actual"]:checked');
                if (!conexionActual) {
                    utils.showNotification('Por favor selecciona tu tipo de conexion actual', 'error');
                    return false;
                }
                return true;

            case 3:
                // Paso 3 es opcional (checkboxes), siempre valido
                return true;

            case 4:
                const masImportante = document.querySelector('input[name="mas_importante"]:checked');
                if (!masImportante) {
                    utils.showNotification('Por favor selecciona que es lo mas importante para ti', 'error');
                    return false;
                }
                return true;

            case 5:
                const velocidadNecesaria = document.querySelector('input[name="velocidad_necesaria"]:checked');
                if (!velocidadNecesaria) {
                    utils.showNotification('Por favor selecciona la velocidad de internet que necesitas', 'error');
                    return false;
                }
                return true;

            case 6:
                // Comentarios es opcional, siempre valido
                return true;

            default:
                return true;
        }
    };

    // Navegacion entre pasos
    const nextStep = () => {
        if (validateCurrentStep() && currentStep < totalSteps) {
            showStep(currentStep + 1);
        }
    };

    const prevStep = () => {
        if (currentStep > 1) {
            showStep(currentStep - 1);
        }
    };

    // Event listeners para navegacion
    document.getElementById('nextStep1')?.addEventListener('click', nextStep);
    document.getElementById('nextStep2')?.addEventListener('click', nextStep);
    document.getElementById('nextStep3')?.addEventListener('click', nextStep);
    document.getElementById('nextStep4')?.addEventListener('click', nextStep);
    document.getElementById('nextStep5')?.addEventListener('click', nextStep);

    document.getElementById('prevStep2')?.addEventListener('click', prevStep);
    document.getElementById('prevStep3')?.addEventListener('click', prevStep);
    document.getElementById('prevStep4')?.addEventListener('click', prevStep);
    document.getElementById('prevStep5')?.addEventListener('click', prevStep);
    document.getElementById('prevStep6')?.addEventListener('click', prevStep);

    // Campo numero de casa - solo numeros, maximo 3 digitos
    const houseNumberInput = document.getElementById('houseNumber');
    if (houseNumberInput) {
        houseNumberInput.addEventListener('input', function(e) {
            // Solo permitir numeros
            e.target.value = e.target.value.replace(/\D/g, '');
        });

        houseNumberInput.addEventListener('keypress', function(e) {
            // Solo permitir numeros y teclas de control
            if (!/\d/.test(e.key) && !['Backspace', 'Delete', 'ArrowLeft', 'ArrowRight', 'Tab'].includes(e.key)) {
                e.preventDefault();
            }
        });

        // Formatear con ceros al perder el foco
        houseNumberInput.addEventListener('blur', function(e) {
            if (e.target.value.length > 0 && e.target.value.length < 3) {
                // Rellenar con ceros a la izquierda
                e.target.value = e.target.value.padStart(3, '0');
            }
        });
    }

    // Sistema de rotacion de ventajas competitivas
    const competitiveAdvantages = [
        "We deploy aerial and underground fiber optic networks for the benefit of our customers.",
        "We create high-capacity wireless links that are stable and interference-free in areas where fiber optic cannot be deployed.",
        "Immediate customer service via live chat, WhatsApp, and our customer portal."
    ];

    let currentAdvantageIndex = 0;
    let advantageInterval;
    let isHovering = false;

    const competitiveAdvantagesElement = document.getElementById('competitiveAdvantages');

    if (competitiveAdvantagesElement) {
        const slideSegments = document.querySelectorAll('[data-slide]');
        const progressSegments = document.querySelectorAll('.progress-segment');
        const totalDuration = 4000; // 4 seconds per slide
        const updateInterval = 50; // Update every 50ms for smoothness
        let progressInterval;
        let segmentStartTime = 0;

        // Funcion para resetear todas las barras de progreso
        const resetProgressBar = () => {
            progressSegments.forEach(segment => {
                segment.style.width = '0%';
            });
        };

        // Funcion para actualizar indicadores basado en el slide actual
        const updateIndicators = () => {
            progressSegments.forEach((segment, index) => {
                if (index < currentAdvantageIndex) {
                    // Segmentos anteriores: completamente llenos
                    segment.style.width = '100%';
                } else if (index > currentAdvantageIndex) {
                    // Segmentos posteriores: vacios
                    segment.style.width = '0%';
                }
                // El segmento actual se actualiza en startProgress()
            });
        };

        // Funcion para iniciar progreso del segmento actual
        const startProgress = () => {
            if (progressInterval) clearInterval(progressInterval);

            segmentStartTime = Date.now();
            const currentSegment = progressSegments[currentAdvantageIndex];

            if (!currentSegment) return;

            // Actualizar indicadores de segmentos anteriores y posteriores
            updateIndicators();

            progressInterval = setInterval(() => {
                if (!isHovering) {
                    const elapsed = Date.now() - segmentStartTime;
                    const progressPercent = Math.min((elapsed / totalDuration) * 100, 100);

                    currentSegment.style.width = `${progressPercent}%`;

                    // Cuando el segmento se completa (4 segundos), cambiar al siguiente slide
                    if (elapsed >= totalDuration) {
                        clearInterval(progressInterval);
                        nextAdvantage();
                    }
                }
            }, updateInterval);
        };

        // Funcion para mostrar ventaja actual
        const showAdvantage = (index) => {
            competitiveAdvantagesElement.style.opacity = '0';

            setTimeout(() => {
                competitiveAdvantagesElement.textContent = competitiveAdvantages[index];
                competitiveAdvantagesElement.style.opacity = '1';
            }, 250);
        };

        // Funcion para avanzar a la siguiente ventaja
        const nextAdvantage = () => {
            currentAdvantageIndex = (currentAdvantageIndex + 1) % competitiveAdvantages.length;
            showAdvantage(currentAdvantageIndex);

            // Si volvemos al slide 0, resetear completamente
            if (currentAdvantageIndex === 0) {
                resetProgressBar();
            }

            // Iniciar progreso para el nuevo slide
            startProgress();
        };

        // Event listeners para clicks en los segmentos
        slideSegments.forEach((segment, index) => {
            segment.addEventListener('click', () => {
                // Limpiar cualquier intervalo existente
                if (progressInterval) clearInterval(progressInterval);

                currentAdvantageIndex = index;
                showAdvantage(currentAdvantageIndex);

                // Resetear TODOS los segmentos primero
                progressSegments.forEach((progressSegment, segmentIndex) => {
                    if (segmentIndex < currentAdvantageIndex) {
                        // Segmentos anteriores: completamente llenos
                        progressSegment.style.width = '100%';
                    } else if (segmentIndex === currentAdvantageIndex) {
                        // Segmento actual: reiniciar a 0% para que se anime desde el principio
                        progressSegment.style.width = '0%';
                    } else {
                        // Segmentos posteriores: vacios
                        progressSegment.style.width = '0%';
                    }
                });

                // Iniciar la animacion del segmento actual
                startProgress();
            });
        });

        // Inicializar primera ventaja
        showAdvantage(0);
        startProgress();

        // Pausar/reanudar progreso cuando el mouse entra/sale
        const advantageContainer = competitiveAdvantagesElement.parentElement;

        advantageContainer.addEventListener('mouseenter', () => {
            isHovering = true;
        });

        advantageContainer.addEventListener('mouseleave', () => {
            isHovering = false;
        });

        // Limpiar intervals al salir de la pagina
        window.addEventListener('beforeunload', () => {
            if (advantageInterval) clearInterval(advantageInterval);
            if (progressInterval) clearInterval(progressInterval);
        });
    }

    // Inicializar formulario en paso 1
    showStep(1);

    // Mapeo de fraccionamientos con sus calles correspondientes
    const fraccionamientoCalles = {
        'Colinas del Sol': 'Calle Principal',
        'Valle Verde': 'Avenida Central',
        'Residencial Los Pinos': 'Boulevard Norte',
        'Jardines del Bosque': 'Calle del Parque',
        'Praderas del Norte II': 'Circuito de las Flores',
        'Lomas de la Sierra': 'Circuito de las Flores',
        'Puerto Sereno': 'Calle del Puerto',
        'otro': ''
    };

    // Manejar seleccion de fraccionamiento
    if (fraccionamientoSelect) {
        fraccionamientoSelect.addEventListener('change', function() {
            const otroInput = document.getElementById('otroFraccionamientoInput');
            const streetInput = document.getElementById('street');

            if (this.value === 'otro') {
                // Mostrar campo "Otro fraccionamiento"
                otherFraccionamiento.classList.remove('hidden');
                otroInput.setAttribute('required', 'required');
                otroInput.focus();

                // Limpiar campo calle
                if (streetInput) {
                    streetInput.value = '';
                    streetInput.placeholder = 'Nombre de la calle';
                }
            } else {
                // Ocultar campo "Otro fraccionamiento"
                otherFraccionamiento.classList.add('hidden');
                otroInput.removeAttribute('required');
                otroInput.value = '';
                if (otroError) otroError.classList.add('hidden');

                // Prellenar calle segun fraccionamiento
                if (streetInput && fraccionamientoCalles[this.value]) {
                    streetInput.value = fraccionamientoCalles[this.value];
                    streetInput.placeholder = fraccionamientoCalles[this.value];
                }
            }
        });
    }

    // Custom radio button styling
    const radioButtons = document.querySelectorAll('input[type="radio"]');
    radioButtons.forEach(radio => {
        radio.addEventListener('change', function() {
            // Remove checked state from all radios in the same group
            const groupName = this.name;
            const groupRadios = document.querySelectorAll(`input[name="${groupName}"]`);
            groupRadios.forEach(groupRadio => {
                const container = groupRadio.closest('label');
                const indicator = container.querySelector('.radio-custom');
                if (indicator) {
                    const dot = indicator.querySelector('div');
                    if (groupRadio.checked) {
                        indicator.classList.add('border-secondary', 'bg-secondary');
                        indicator.classList.remove('border-gray-300');
                        if (dot) dot.classList.remove('opacity-0');
                    } else {
                        indicator.classList.remove('border-secondary', 'bg-secondary');
                        indicator.classList.add('border-gray-300');
                        if (dot) dot.classList.add('opacity-0');
                    }
                }
            });
        });
    });

    // Custom checkbox styling (solo para checkboxes con clase .checkbox-custom)
    const checkboxButtons = document.querySelectorAll('input[type="checkbox"]');
    checkboxButtons.forEach(checkbox => {
        // Skip el checkbox de consentimiento que tiene diferente estructura
        if (checkbox.id === 'consent') return;

        checkbox.addEventListener('change', function() {
            const container = this.closest('label');
            if (container) {
                const indicator = container.querySelector('.checkbox-custom');
                if (indicator) {
                    const checkmark = indicator.querySelector('div');
                    if (this.checked) {
                        indicator.classList.add('border-secondary', 'bg-secondary');
                        indicator.classList.remove('border-gray-300');
                        if (checkmark) checkmark.classList.remove('opacity-0');
                    } else {
                        indicator.classList.remove('border-secondary', 'bg-secondary');
                        indicator.classList.add('border-gray-300');
                        if (checkmark) checkmark.classList.add('opacity-0');
                    }
                }
            }
        });
    });

    // Generar UUID unico
    function generateUUID() {
        return 'uuid-' + Math.random().toString(36).substr(2, 9) + '-' +
               Math.random().toString(36).substr(2, 9) + '-' +
               Date.now().toString(36);
    }

    // Generar codigo de referencia unico
    function generateReferralCode() {
        const chars = 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789';
        let code = '';
        for (let i = 0; i < 20; i++) {
            code += chars.charAt(Math.floor(Math.random() * chars.length));
        }
        return code;
    }

    // Validacion del formulario y envio AJAX
    if (surveyForm) {
        surveyForm.addEventListener('submit', async function(e) {
            e.preventDefault();

            // Validar todos los pasos antes del envio final
            if (!validateCurrentStep()) {
                return;
            }

            // Validaciones adicionales finales
            const conexionActual = document.querySelector('input[name="conexion_actual"]:checked');
            const masImportante = document.querySelector('input[name="mas_importante"]:checked');
            const velocidadNecesaria = document.querySelector('input[name="velocidad_necesaria"]:checked');

            if (!conexionActual || !masImportante || !velocidadNecesaria) {
                utils.showNotification('Por favor completa todos los pasos requeridos', 'error');
                // Volver al primer paso incompleto
                if (!conexionActual) showStep(2);
                else if (!masImportante) showStep(4);
                else if (!velocidadNecesaria) showStep(5);
                return;
            }

            // Recopilar datos del formulario
            const formData = new FormData(surveyForm);

            // Obtener checkboxes seleccionados de problemas actuales
            const problemasActuales = [];
            document.querySelectorAll('input[name="problemas_actuales"]:checked').forEach(checkbox => {
                problemasActuales.push(checkbox.value);
            });

            // Generar UUID y timestamp si no existen
            const userUUID = formData.get('user_uuid') || generateUUID();
            const timestamp = new Date().toISOString();

            // Validar consentimiento obligatorio
            const consentCheckbox = document.getElementById('consent');
            console.log('Consent checkbox found:', !!consentCheckbox);
            console.log('Consent checkbox checked:', consentCheckbox ? consentCheckbox.checked : 'N/A');

            if (!consentCheckbox || !consentCheckbox.checked) {
                utils.showNotification('Debes aceptar los terminos y condiciones para continuar', 'error');
                return;
            }

            const surveyData = {
                user_uuid: userUUID,
                timestamp: timestamp,
                name: formData.get('name'),
                phone: utils.getCleanPhone(formData.get('phone')) || '',
                fraccionamiento: formData.get('fraccionamiento'),
                otro_fraccionamiento: formData.get('otro_fraccionamiento') || '',
                street: formData.get('street') || document.getElementById('street')?.value || '',
                house_number: utils.formatHouseNumber(formData.get('house_number') || document.getElementById('houseNumber')?.value || ''),
                address: `${document.getElementById('street')?.value || ''} #${utils.formatHouseNumber(document.getElementById('houseNumber')?.value || '')}`,
                conexion_actual: conexionActual.value,
                problemas_actuales: problemasActuales,
                mas_importante: masImportante.value,
                velocidad_necesaria: velocidadNecesaria.value,
                comentarios: formData.get('comentarios') || '',
                referral_from: formData.get('referral_from') || '',
                referral_code: generateReferralCode(),
                consent: consentCheckbox.checked
            };

            // Mostrar loading state
            surveyForm.style.display = 'none';
            if (loadingMessage) {
                loadingMessage.classList.remove('hidden');
                loadingMessage.classList.add('fade-in');
            }

            try {
                // Debug: ver que se esta enviando
                console.log('Survey data being sent:', surveyData);
                console.log('Consent value:', surveyData.consent);

                // Get CSRF token
                const csrfToken = document.querySelector('meta[name=csrf-token]').getAttribute('content');

                // Enviar datos via AJAX
                const response = await fetch(window.SUBMIT_URL, {
                    method: 'POST',
                    headers: {
                        'Content-Type': 'application/json',
                        'X-CSRFToken': csrfToken
                    },
                    body: JSON.stringify(surveyData)
                });

                const result = await response.json();

                if (result.success) {
                    // Redirigir a pagina de gracias con UUID
                    window.location.href = result.redirect_url || `/gracias?uuid=${userUUID}`;
                } else {
                    throw new Error(result.error || 'Error desconocido');
                }

            } catch (error) {
                console.error('Error enviando formulario:', error);

                // Mostrar mensaje de error
                if (loadingMessage) loadingMessage.classList.add('hidden');
                if (errorMessage) {
                    errorMessage.classList.remove('hidden');
                    errorMessage.classList.add('fade-in');
                }

                // Event listener para reintentar
                if (retryButton) {
                    retryButton.addEventListener('click', function() {
                        errorMessage.classList.add('hidden');
                        surveyForm.style.display = 'block';
                    });
                }
            }
        });
    }

    // Scroll suave al hacer clic en el CTA inicial
    const startSurveyButton = document.getElementById('startSurvey');
    if (startSurveyButton) {
        startSurveyButton.addEventListener('click', function() {
            const surveySection = document.querySelector('.survey');
            if (surveySection) {
                surveySection.scrollIntoView({
                    behavior: 'smooth',
                    block: 'start'
                });
            }
        });
    }

    // Detectar parametro de referido en URL
    const urlParams = new URLSearchParams(window.location.search);
    const referralParam = urlParams.get('ref') || urlParams.get('r');
    if (referralParam) {
        const referralInput = document.querySelector('input[name="referral_from"]');
        if (referralInput) {
            referralInput.value = referralParam;
        }
    }

    // Funciones utilitarias
    const utils = {
        // Mostrar notificacion temporal
        showNotification: function(message, type = 'info', duration = 3000) {
            const notification = document.createElement('div');
            notification.className = `fixed top-4 right-4 z-50 p-4 rounded-lg shadow-lg text-white transition-all duration-300 ${
                type === 'success' ? 'bg-green-500' :
                type === 'error' ? 'bg-red-500' :
                type === 'warning' ? 'bg-yellow-500' :
                'bg-blue-500'
            }`;
            notification.textContent = message;

            document.body.appendChild(notification);

            // Animar entrada
            setTimeout(() => notification.classList.add('translate-x-0'), 10);

            // Remover despues del tiempo especificado
            setTimeout(() => {
                notification.classList.add('translate-x-full', 'opacity-0');
                setTimeout(() => document.body.removeChild(notification), 300);
            }, duration);
        },

        // Validar numero de telefono mexicano
        validateMexicanPhone: function(phone) {
            const cleanPhone = phone.replace(/\D/g, '');
            return cleanPhone.length === 10;
        },

        // Validar nombre completo (minimo 2 palabras)
        validateFullName: function(name) {
            const words = name.trim().split(/\s+/).filter(word => word.length > 0);
            return words.length >= 2;
        },

        // Formatear numero de casa con ceros
        formatHouseNumber: function(number) {
            const cleanNumber = number.replace(/\D/g, '');
            return cleanNumber.length > 0 ? cleanNumber.padStart(3, '0') : '';
        },

        // Obtener numeros limpios del telefono
        getCleanPhone: function(phone) {
            return phone.replace(/\D/g, '');
        }
    };

    // Mascara de telefono mexicano
    const phoneInput = document.getElementById('phone');
    if (phoneInput) {
        // Funcion para aplicar mascara de telefono
        const applyPhoneMask = (value) => {
            // Solo numeros, maximo 10 digitos
            const numbers = value.replace(/\D/g, '').slice(0, 10);

            if (numbers.length === 0) return '';

            // Reglas de formato
            if (numbers.startsWith('55') || numbers.startsWith('56') ||
                numbers.startsWith('33') || numbers.startsWith('81')) {
                // Formato: 55-1234-5678
                if (numbers.length <= 2) return numbers;
                if (numbers.length <= 6) return `${numbers.slice(0, 2)}-${numbers.slice(2)}`;
                return `${numbers.slice(0, 2)}-${numbers.slice(2, 6)}-${numbers.slice(6)}`;
            } else {
                // Formato: 444-123-4567
                if (numbers.length <= 3) return numbers;
                if (numbers.length <= 6) return `${numbers.slice(0, 3)}-${numbers.slice(3)}`;
                return `${numbers.slice(0, 3)}-${numbers.slice(3, 6)}-${numbers.slice(6)}`;
            }
        };

        phoneInput.addEventListener('input', function(e) {
            const cursorPosition = e.target.selectionStart;
            const prevLength = e.target.value.length;

            // Aplicar mascara
            e.target.value = applyPhoneMask(e.target.value);

            // Ajustar posicion del cursor
            const newLength = e.target.value.length;
            const lengthDiff = newLength - prevLength;
            const newCursorPosition = cursorPosition + lengthDiff;

            // Restaurar posicion del cursor si es necesario
            setTimeout(() => {
                e.target.setSelectionRange(newCursorPosition, newCursorPosition);
            }, 0);
        });

        phoneInput.addEventListener('keypress', function(e) {
            // Solo permitir numeros
            if (!/\d/.test(e.key) && !['Backspace', 'Delete', 'ArrowLeft', 'ArrowRight', 'Tab'].includes(e.key)) {
                e.preventDefault();
            }
        });

        phoneInput.addEventListener('blur', function() {
            const numbers = this.value.replace(/\D/g, '');
            if (numbers.length > 0 && numbers.length < 10) {
                this.parentElement.classList.add('border-red-500');
                utils.showNotification('El numero debe tener 10 digitos', 'error');
            } else {
                this.parentElement.classList.remove('border-red-500');
            }
        });
    }

    // Mejorar accesibilidad con navegacion por teclado
    document.addEventListener('keydown', function(e) {
        // Enviar formulario con Ctrl+Enter
        if (e.ctrlKey && e.key === 'Enter' && surveyForm) {
            surveyForm.dispatchEvent(new Event('submit'));
        }

        // Escape para cerrar modales o errores
        if (e.key === 'Escape') {
            if (errorMessage && !errorMessage.classList.contains('hidden')) {
                errorMessage.classList.add('hidden');
                surveyForm.style.display = 'block';
            }
        }
    });

    // Consentimiento - Validacion del checkbox para habilitar el boton de envio
    const consentCheckbox = document.getElementById('consent');
    const submitBtn = document.getElementById('submitBtn');

    if (consentCheckbox && submitBtn) {
        function toggleSubmitButton() {
            const isChecked = consentCheckbox.checked;
            if (isChecked) {
                submitBtn.disabled = false;
                submitBtn.classList.remove('bg-gray-400', 'opacity-50', 'cursor-not-allowed');
                submitBtn.classList.add('bg-secondary', 'hover:bg-green-600', 'shadow-lg', 'hover:shadow-xl');
                submitBtn.textContent = 'Enviar';
            } else {
                submitBtn.disabled = true;
                submitBtn.classList.add('bg-gray-400', 'opacity-50', 'cursor-not-allowed');
                submitBtn.classList.remove('bg-secondary', 'hover:bg-green-600', 'shadow-lg', 'hover:shadow-xl');
                submitBtn.textContent = 'Debes aceptar los terminos';
            }
        }

        // Listener para cambios en el checkbox
        consentCheckbox.addEventListener('change', toggleSubmitButton);

        // Verificar estado inicial
        toggleSubmitButton();
    }

    // ========== EXPERIMENTAL MODE - AUTO-FILL ==========
    const initExperimentalMode = () => {
        const testDataTextarea = document.getElementById('testDataJson');
        const quickFillBtn = document.getElementById('quickFillBtn');

        if (!testDataTextarea || !quickFillBtn) return;

        // Datos de prueba ficticios
        const testData = {
            user_uuid: "test-" + Math.random().toString(36).substr(2, 9),
            timestamp: new Date().toISOString(),
            name: "Test Usuario",
            phone: "5551234567",
            fraccionamiento: "Colinas del Sol",
            otro_fraccionamiento: "",
            street: "Calle Principal",
            house_number: "123",
            conexion_actual: "cable_fibra_optica",
            problemas_actuales: ["costo_alto", "velocidad_lenta"],
            mas_importante: "precio",
            velocidad_necesaria: "50_mbps",
            comentarios: "Datos de prueba para testing",
            consent: true
        };

        // Prellenar el textarea con los datos de prueba
        testDataTextarea.value = JSON.stringify(testData, null, 2);

        // Funcion para envio directo del JSON (sin formulario)
        const autoFillForm = () => {
            try {
                const data = JSON.parse(testDataTextarea.value);

                // Preparar el JSON completo igual que el formulario real
                const submitData = {
                    user_uuid: data.user_uuid || "test-" + Math.random().toString(36).substr(2, 9),
                    timestamp: new Date().toISOString(),
                    name: data.name || "Test Usuario",
                    phone: data.phone || "5551234567",
                    fraccionamiento: data.fraccionamiento || "Colinas del Sol",
                    otro_fraccionamiento: data.otro_fraccionamiento || "",
                    street: data.street || "Calle Principal",
                    house_number: data.house_number || "123",
                    conexion_actual: data.conexion_actual || "cable_fibra_optica",
                    problemas_actuales: data.problemas_actuales || ["costo_alto", "velocidad_lenta"],
                    mas_importante: data.mas_importante || "precio",
                    velocidad_necesaria: data.velocidad_necesaria || "50_mbps",
                    comentarios: data.comentarios || "Datos de prueba para testing",
                    consent: true, // Siempre true para testing
                    referral_from: ""
                };

                console.log('Enviando JSON directo:', submitData);

                // Envio directo al endpoint sin formulario
                submitDirectly(submitData);

            } catch (error) {
                console.error('Error en auto-fill:', error);
                alert('Error en los datos JSON: ' + error.message);
            }
        };

        // Funcion para envio directo al servidor (sin formulario)
        const submitDirectly = async (data) => {
            try {
                // Get CSRF token
                const csrfToken = document.querySelector('meta[name=csrf-token]').getAttribute('content');

                // Always use relative path
                const submitUrl = '/submit-survey';

                console.log('Submit URL:', submitUrl);
                console.log('Data being sent:', data);

                const response = await fetch(submitUrl, {
                    method: 'POST',
                    headers: {
                        'Content-Type': 'application/json',
                        'X-CSRFToken': csrfToken
                    },
                    body: JSON.stringify(data)
                });

                console.log('Response status:', response.status);

                if (!response.ok) {
                    throw new Error(`HTTP error! status: ${response.status}`);
                }

                const result = await response.json();
                console.log('Response result:', result);

                if (result.success) {
                    console.log('TESTING: Encuesta enviada exitosamente');
                    alert('Encuesta enviada exitosamente! Redirigiendo a verificacion OTP...');

                    // Redirigir a verify-otp
                    window.location.href = '/verify-otp';
                } else {
                    throw new Error(result.error || 'Error desconocido');
                }

            } catch (error) {
                console.error('Error enviando encuesta:', error);
                alert('Error enviando encuesta: ' + error.message);
            }
        };

        // Event listener para el boton de auto-fill
        quickFillBtn.addEventListener('click', autoFillForm);
    };

    // Inicializar modo experimental si esta disponible
    initExperimentalMode();

    // Exponer utilities globalmente para uso en templates
    window.SurveyUtils = utils;
});
