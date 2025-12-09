#!/usr/bin/env python
import requests
from requests.packages.urllib3.exceptions import InsecureRequestWarning
requests.packages.urllib3.disable_warnings(InsecureRequestWarning)
from bs4 import BeautifulSoup
import json
from datetime import datetime
import os
from dotenv import load_dotenv
import psycopg2
from psycopg2.extras import RealDictCursor
import re

def log(mensaje):
    """
    Imprime mensaje con fecha y hora al inicio
    """
    timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    print(f"{timestamp} - {mensaje}")

# Cargar variables de entorno
load_dotenv()

# URL base
base_url = "https://www.bcv.org.ve/estadisticas/tipo-cambio-de-referencia-smc"

# Headers para la solicitud
headers = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/42.0.2311.135 Safari/537.36 Edge/12.246",
    "Accept": "*/*",
    "Connection": "keep-alive"
}

def conectar_bd():
    """
    Conecta a la base de datos PostgreSQL usando variables de entorno
    """
    try:
        conn = psycopg2.connect(
            host=os.getenv('DB_HOST', 'localhost'),
            database=os.getenv('DB_NAME', 'cambiostrade'),
            user=os.getenv('DB_USER'),
            password=os.getenv('DB_PASSWORD'),
            port=os.getenv('DB_PORT', '5432')
        )
        return conn
    except Exception as e:
        print(f"Error al conectar a la base de datos: {e}")
        return None

def parsear_fecha(fecha_texto):
    """
    Convierte la fecha del formato 'Viernes, 14 Noviembre 2025' a 'YYYY-MM-DD'
    """
    try:
        # Diccionario de meses en espanol
        meses = {
            'enero': '01', 'febrero': '02', 'marzo': '03', 'abril': '04',
            'mayo': '05', 'junio': '06', 'julio': '07', 'agosto': '08',
            'septiembre': '09', 'octubre': '10', 'noviembre': '11', 'diciembre': '12'
        }
        
        # Extraer dia, mes y ano usando regex
        # Formato: "Viernes, 14 Noviembre 2025"
        patron = r'\w+,\s+(\d+)\s+(\w+)\s+(\d{4})'
        match = re.search(patron, fecha_texto.lower())
        
        if match:
            dia = match.group(1).zfill(2)  # Rellenar con cero si es necesario
            mes_texto = match.group(2)
            ano = match.group(3)
            
            mes = meses.get(mes_texto, '01')
            
            return f"{ano}-{mes}-{dia}"
        else:
            # Si no se puede parsear, usar fecha actual
            return datetime.now().strftime('%Y-%m-%d')
            
    except Exception as e:
        print(f"Error al parsear fecha: {e}")
        return datetime.now().strftime('%Y-%m-%d')

def convertir_tasa(tasa_texto):
    """
    Convierte la tasa del formato '234,87150000' a float
    """
    try:
        # Remover espacios y convertir coma a punto
        tasa_limpia = tasa_texto.strip().replace(',', '.')
        return float(tasa_limpia)
    except Exception as e:
        print(f"Error al convertir tasa: {e}")
        return None

def obtener_tasa_dolar():
    """
    Obtiene la tasa de cambio USD del BCV
    """
    try:
        response = requests.get(base_url, headers=headers, verify=False)
        soup = BeautifulSoup(response.text, 'html.parser')
        
        # Buscar el div con id="dolar"
        dolar_div = soup.find('div', id='dolar')
        
        if dolar_div:
            # Extraer el valor del dolar
            valor_strong = dolar_div.find('strong')
            valor_dolar = valor_strong.text.strip() if valor_strong else None
            
            # Extraer la fecha
            fecha_span = soup.find('span', class_='date-display-single')
            fecha_texto = fecha_span.text.strip() if fecha_span else None
            
            if valor_dolar and fecha_texto:
                fecha_formateada = parsear_fecha(fecha_texto)
                tasa_numerica = convertir_tasa(valor_dolar)
                
                return {
                    'fecha_original': fecha_texto,
                    'date': fecha_formateada,
                    'rate': tasa_numerica,
                    'fecha_consulta': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                }
            else:
                print("No se pudo extraer la fecha o el valor")
                return None
        else:
            print("No se encontro el div con id='dolar'")
            return None
            
    except Exception as e:
        print(f"Error al obtener datos: {e}")
        return None

def insertar_en_bd(datos):
    """
    Inserta los datos en PostgreSQL
    Evita duplicados verificando si ya existe la fecha
    """
    conn = conectar_bd()
    if not conn:
        return False
    
    try:
        cursor = conn.cursor()
        
        # Verificar si ya existe un registro para esa fecha
        cursor.execute(
            "SELECT COUNT(*) FROM bcv.bcv_rate WHERE date = %s",
            (datos['date'],)
        )
        
        existe = cursor.fetchone()[0] > 0
        
        if existe:
            # Si ya existe, no hacer nada
            print(f"Registro ya existe para la fecha: {datos['date']} - No se realizo ninguna accion")
        else:
            # Insertar nuevo registro
            cursor.execute(
                """
                INSERT INTO bcv.bcv_rate (date, rate) 
                VALUES (%s, %s)
                """,
                (datos['date'], datos['rate'])
            )
            print(f"✓ Registro insertado: {datos['date']} - {datos['rate']}")
        
        conn.commit()
        cursor.close()
        conn.close()
        return True
        
    except Exception as e:
        print(f"Error al insertar en BD: {e}")
        if conn:
            conn.rollback()
            conn.close()
        return False

def guardar_backup_json(datos, archivo='tasa_bcv_backup.json'):
    """
    Guarda un backup en JSON por seguridad
    """
    historial = []
    
    if os.path.exists(archivo):
        try:
            with open(archivo, 'r', encoding='utf-8') as f:
                historial = json.load(f)
        except:
            historial = []
    
    historial.append(datos)
    
    with open(archivo, 'w', encoding='utf-8') as f:
        json.dump(historial, f, ensure_ascii=False, indent=2)

def main():
    print("=" * 50)
    print("Consultando tasa de cambio BCV...")
    print("=" * 50)
    
    datos = obtener_tasa_dolar()
    
    if datos:
        print(f"\nTasa obtenida:")
        print(f"  Fecha BCV: {datos['fecha_original']}")
        print(f"  Fecha formateada: {datos['date']}")
        print(f"  Tasa USD: {datos['rate']}")
        print(f"  Consultado: {datos['fecha_consulta']}")
        print()
        
        # Insertar en la base de datos
        if insertar_en_bd(datos):
            print("\nDatos guardados en PostgreSQL exitosamente")
        else:
            print("\nError al guardar en PostgreSQL")
        
        # Guardar backup en JSON
        guardar_backup_json(datos)
        print("Backup JSON creado")
        
    else:
        print("\nNo se pudo obtener la tasa de cambio")
    
    print("=" * 50)

if __name__ == "__main__":
    main()