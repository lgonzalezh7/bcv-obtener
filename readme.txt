Características:

Extrae solo lo necesario: La tasa del dólar (USD) y la fecha del BCV

Almacena datos en PostgreSQL (base de datos: cambiostrade, tabla: bcv.bcv_rate)
Genera 1 archivo JSON:

tasa_bcv_backup.json: Historial completo de todas las consultas

Información guardada:

Fecha según el BCV
Fecha y hora de la consulta
Tasa del dólar

Puede instalar las dependencias utilizando el siguiente comando:
pip install -r requirements.txt


para ejecutar
python3 obtener_bcv.py


En caso de algun problema, se puede revisar los logs
/var/log/obtener_bcv.log

Se ejecuta todos los dias a las 00:05 (hora de Colombia)



Scraper de Tasa de Cambio BCV
1. Descripción General
Este script automatiza la extracción diaria de la tasa de cambio del dólar estadounidense (USD) publicada por el Banco Central de Venezuela (BCV). 
El programa consulta la página web oficial del BCV, extrae el valor actualizado de la tasa de cambio y la fecha correspondiente, y almacena esta información 
en una base de datos PostgreSQL para su posterior análisis y consulta.
Características principales:

Extracción automática de la tasa USD desde el sitio web del BCV
Conversión automática de formatos de fecha y valores numéricos
Almacenamiento en base de datos PostgreSQL
Prevención de duplicados por fecha
Generación de backup en formato JSON
Preparado para ejecución diaria mediante tareas programadas (cron/Task Scheduler)

2. Funcionamiento Detallado
Proceso de Extracción
El script realiza una petición HTTP GET al sitio web https://www.bcv.org.ve/estadisticas/tipo-cambio-de-referencia-smc utilizando la librería requests. 
Para evitar problemas con certificados SSL, se desactivan las verificaciones de seguridad mediante el parámetro verify=False.
Una vez obtenida la respuesta HTML, se utiliza BeautifulSoup para parsear el contenido y localizar el elemento específico con id="dolar" que contiene la tasa de cambio. 
Dentro de este elemento, se extraen dos datos críticos:

El valor de la tasa (contenido en una etiqueta <strong>)
La fecha de publicación (contenida en un <span> con clase date-display-single)

Transformación de Datos
Los datos extraídos requieren transformación para su almacenamiento:

Conversión de Fecha:
La fecha viene en formato texto español como "Viernes, 14 Noviembre 2025". El script utiliza expresiones regulares para extraer día, mes y año, 
luego convierte el nombre del mes a su número correspondiente mediante un diccionario de mapeo, generando finalmente el formato estándar YYYY-MM-DD requerido por PostgreSQL.

Conversión de Tasa:
El valor numérico aparece en formato europeo con coma decimal (ej: "234,87150000"). El script reemplaza la coma por punto y convierte el string a tipo float para su correcta inserción en la base de datos.
Almacenamiento en Base de Datos
El script se conecta a PostgreSQL usando las credenciales almacenadas en un archivo .env mediante la librería python-dotenv. 
Antes de insertar, ejecuta una consulta para verificar si ya existe un registro para la fecha obtenida:

Si existe: No realiza ninguna acción, evitando duplicados y preservando datos históricos
Si no existe: Inserta un nuevo registro en la tabla bcv.bcv_rate con los valores date y rate

Sistema de Backup
Como medida de seguridad, el script genera un archivo JSON (tasa_bcv_backup.json) que mantiene un historial de todas las consultas realizadas, 
incluyendo metadatos adicionales como la fecha original en texto, la fecha de consulta y el timestamp de ejecución. 
Este backup sirve como respaldo en caso de fallos en la base de datos o para auditorías posteriores.

Manejo de Errores
El código implementa bloques try-except en todas las operaciones críticas:

Conexión a la base de datos
Peticiones HTTP al sitio web
Parseo de HTML
Conversión de tipos de datos
Operaciones de inserción SQL

En caso de error, se registra un mensaje descriptivo en la consola y se ejecuta rollback en la transacción de base de datos para mantener la integridad de los datos.
