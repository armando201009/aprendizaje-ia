import json
import os
import urllib.request

from google import genai
from google.genai import types


def cargar_env(ruta=".env"):
    if not os.path.exists(ruta):
        return
    for linea in open(ruta, encoding="utf-8"):
        linea = linea.strip()
        if not linea or linea.startswith("#") or "=" not in linea:
            continue
        clave, valor = linea.split("=", 1)
        os.environ.setdefault(clave.strip(), valor.strip())


def leer_json(url):
    with urllib.request.urlopen(url) as r:
        return json.loads(r.read().decode("utf-8"))


PROMPT = """Rol: Eres un analista de inventario y compras de una ferretería y distribuidora de materiales de construcción.

Datos: A continuación tienes el inventario actual del ERP (con nombre, precio y existencia) y las ventas recientes por sucursal: {datos_erp}

Tarea: Revisa las existencias actuales, identifica todos los productos que estén agotados o por agotarse (existencia menor a 10 unidades) y recomienda cuántos pedir o qué acción tomar con cada uno, usando únicamente los datos proporcionados sin inventar cifras.

Formato: Responde únicamente en JSON válido, sin texto adicional ni bloques de markdown, con esta estructura exacta:
{
  "por_agotarse": [
    { "nombre": "string", "existencia": 0, "accion_sugerida": "string" }
  ],
  "resumen": "string"
}"""


def main():
    cargar_env()
    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        print("Falta GEMINI_API_KEY en el archivo .env")
        return
    datos_erp = {
        "productos": leer_json("http://127.0.0.1:8000/productos"),
        "ventas_recientes": leer_json("http://127.0.0.1:8000/ventas"),
    }
    prompt = PROMPT.replace("{datos_erp}", json.dumps(datos_erp, ensure_ascii=False))
    client = genai.Client(api_key=api_key)
    resp = client.models.generate_content(
        model="gemini-3.5-flash-lite",
        contents=prompt,
        config=types.GenerateContentConfig(temperature=0, response_mime_type="application/json"),
    )
    print(resp.text)
    print(json.loads(resp.text))


if __name__ == "__main__":
    main()
