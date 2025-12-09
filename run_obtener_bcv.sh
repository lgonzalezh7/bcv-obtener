#!/bin/bash

# Script para ejecutar el scraper de BCV con logs
# Autor: Sistema automatizado
# Fecha: 2025-11-16

# Directorio base del proyecto (ajustar segun tu ubicacion)
PROJECT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"

# Archivo de log con ruta absoluta
LOG_FILE="/var/log/obtener_bcv.log"

# Fecha actual
FECHA=$(date '+%Y-%m-%d %H:%M:%S')

# Separador visual en el log
echo "" >> "${LOG_FILE}"
echo "========================================" >> "${LOG_FILE}"
echo "${FECHA} - Iniciando scraper BCV" >> "${LOG_FILE}"
echo "========================================" >> "${LOG_FILE}"

# Cambiar al directorio del proyecto
cd "${PROJECT_DIR}"

# Activar entorno virtual si existe
if [ -d "venv" ]; then
    source venv/bin/activate
    echo "${FECHA} - Entorno virtual activado" >> "${LOG_FILE}"
fi

# Ejecutar el script de Python y redirigir salida al log
python3 obtener_bcv.py >> "${LOG_FILE}" 2>&1

# Capturar el codigo de salida
EXIT_CODE=$?

# Registrar finalizacion
FECHA_FIN=$(date '+%Y-%m-%d %H:%M:%S')
if [ ${EXIT_CODE} -eq 0 ]; then
    echo "${FECHA_FIN} - Scraper finalizado exitosamente" >> "${LOG_FILE}"
else
    echo "${FECHA_FIN} - Scraper finalizado con errores (codigo: ${EXIT_CODE})" >> "${LOG_FILE}"
fi

echo "========================================" >> "${LOG_FILE}"

# Desactivar entorno virtual si se activo
if [ -d "venv" ]; then
    deactivate 2>/dev/null
fi

exit ${EXIT_CODE}
