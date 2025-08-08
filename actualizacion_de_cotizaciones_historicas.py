import os
import requests
from datetime import datetime, timedelta
from dotenv import load_dotenv
from supabase import create_client, Client
import urllib3

# Evita warnings de certificado SSL no verificado
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

def obtener_fecha_ultima_cotizacion(supabase: Client) -> str | None:
    # Consulta la última fecha registrada en Supabase
    response = supabase.table("cotizaciones").select("fecha").order("fecha", desc=True).limit(1).execute()
    if response.data:
        return response.data[0]["fecha"]
    else:
        return None

def obtener_cotizaciones_rango(fecha_desde: datetime, fecha_hasta: datetime):
    # Consulta API BCRA con rango de fechas para obtener cotizaciones USD
    url = "https://api.bcra.gob.ar/estadisticascambiarias/v1.0/Cotizaciones/USD"
    params = {
        "fechaDesde": fecha_desde.strftime("%Y-%m-%d"),
        "fechaHasta": fecha_hasta.strftime("%Y-%m-%d")
    }
    # Deshabilita verificación SSL para evitar errores de certificado
    response = requests.get(url, params=params, verify=False)
    if response.status_code != 200:
        print(f"Error al obtener datos: {response.status_code}")
        return []

    data = response.json()
    resultados = []

    # Procesa cada registro diario y sus detalles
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
    # Inserta cotizaciones en Supabase, si la lista está vacía no hace nada
    if not cotizaciones:
        print("No hay datos para insertar.")
        return

    response = supabase.table("cotizaciones").insert(cotizaciones).execute()

    # Control de errores en la respuesta
    if hasattr(response, "error") and response.error:
        print("Error al insertar datos:", response.error)
    elif "error" in response and response["error"]:
        print("Error al insertar datos:", response["error"])
    else:
        print(f"Datos insertados correctamente: {len(cotizaciones)} registros.")

def main():
    # Carga variables de entorno desde .env
    load_dotenv()

    url_supabase = os.getenv("SUPABASE_URL")
    key_supabase = os.getenv("SUPABASE_KEY")

    # Verifica que estén definidas las variables necesarias
    if not url_supabase or not key_supabase:
        print("ERROR: Variables SUPABASE_URL y SUPABASE_KEY deben estar configuradas.")
        return

    # Crea cliente Supabase con URL y Key
    supabase = create_client(url_supabase, key_supabase)

    fecha_hasta = datetime.today()
    ultima_fecha_str = obtener_fecha_ultima_cotizacion(supabase)
    if ultima_fecha_str:
        # Si hay fecha previa, empieza un día después
        fecha_desde = datetime.strptime(ultima_fecha_str, "%Y-%m-%d") + timedelta(days=1)
    else:
        print("No se encontró última fecha en la base. Por favor ejecutar el script de carga inicial primero.")
        return

    print(f"Obteniendo datos desde {fecha_desde.strftime('%Y-%m-%d')} hasta {fecha_hasta.strftime('%Y-%m-%d')}")

    cotizaciones = obtener_cotizaciones_rango(fecha_desde, fecha_hasta)
    insertar_cotizaciones_supabase(supabase, cotizaciones)

if __name__ == "__main__":
    main()  
