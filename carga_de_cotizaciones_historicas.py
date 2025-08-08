import os
import requests
from datetime import datetime, timedelta
from dotenv import load_dotenv
from supabase import create_client, Client
import urllib3

# Evita warnings por certificados SSL no verificados
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

def obtener_cotizaciones_rango(fecha_desde: datetime, fecha_hasta: datetime):
    # URL base de la API del BCRA para cotizaciones USD
    url = "https://api.bcra.gob.ar/estadisticascambiarias/v1.0/Cotizaciones/USD"
    # Parámetros con fechas formateadas
    params = {
        "fechaDesde": fecha_desde.strftime("%Y-%m-%d"),
        "fechaHasta": fecha_hasta.strftime("%Y-%m-%d")
    }
    response = requests.get(url, params=params, verify=False)
    if response.status_code != 200:
        print(f"Error al obtener datos: {response.status_code}")
        return []

    data = response.json()
    resultados = []

    # Recorre cada registro diario de cotizaciones
    for registro in data.get("results", []):
        fecha = registro.get("fecha")
        for detalle in registro.get("detalle", []):
            resultados.append({
                "fecha": fecha,
                "descripcion": detalle.get("descripcion"),
                "tipo_cotizacion": detalle.get("tipoCotizacion"),
                "fuente": "BCRA"
            })
    return resultados

def insertar_cotizaciones_supabase(supabase: Client, cotizaciones: list):
    if not cotizaciones:
        print("No hay datos para insertar.")
        return

    response = supabase.table("cotizaciones").insert(cotizaciones).execute()

    if hasattr(response, "error") and response.error:
        print("Error al insertar datos:", response.error)
    elif "error" in response and response["error"]:
        print("Error al insertar datos:", response["error"])
    else:
        print(f"Datos insertados correctamente: {len(cotizaciones)} registros.")

def main():
    load_dotenv()

    url_supabase = os.getenv("SUPABASE_URL")
    key_supabase = os.getenv("SUPABASE_KEY")

    # Valida que existan las variables necesarias para conectar con Supabase
    if not url_supabase or not key_supabase:
        print("ERROR: Variables SUPABASE_URL y SUPABASE_KEY deben estar configuradas.")
        return

    supabase = create_client(url_supabase, key_supabase)

    fecha_hasta = datetime.today()
    # Establece rango de fechas para consulta (últimas 3 semanas)
    fecha_desde = fecha_hasta - timedelta(weeks=3)

    print(f"Obteniendo datos desde {fecha_desde.strftime('%Y-%m-%d')} hasta {fecha_hasta.strftime('%Y-%m-%d')}")

    # Consulta cotizaciones en rango
    cotizaciones = obtener_cotizaciones_rango(fecha_desde, fecha_hasta)
    # Inserta datos en Supabase
    insertar_cotizaciones_supabase(supabase, cotizaciones)

if __name__ == "__main__":
    main()
