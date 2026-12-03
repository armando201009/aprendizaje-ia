import json
import os
import urllib.parse
import urllib.request

from google import genai
from google.genai import types

MODELO = "gemini-3.5-flash-lite"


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


HERRAMIENTAS = types.Tool(
    function_declarations=[
        types.FunctionDeclaration(
            name="listar_productos",
            description="Devuelve el inventario actual del ERP: nombre, precio y existencia de cada producto.",
            parameters=types.Schema(type=types.Type.OBJECT, properties={}),
        ),
        types.FunctionDeclaration(
            name="listar_ventas",
            description="Devuelve las ventas recientes del ERP. Puede filtrar por sucursal.",
            parameters=types.Schema(
                type=types.Type.OBJECT,
                properties={
                    "sucursal": types.Schema(
                        type=types.Type.STRING,
                        description="Nombre de la sucursal, por ejemplo Matriz-Ventas. Si se omite, devuelve las ventas de todas las sucursales.",
                    ),
                },
            ),
        ),
    ]
)


def ejecutar_llamada(llamada):
    nombre = llamada.name
    args = dict(llamada.args) if llamada.args else {}
    print(f"Gemini quiere llamar a: {nombre}({args})")
    if nombre == "listar_productos":
        return leer_json("http://127.0.0.1:8000/productos")
    if nombre == "listar_ventas":
        url = "http://127.0.0.1:8000/ventas"
        if args.get("sucursal"):
            url += "?sucursal=" + urllib.parse.quote(args["sucursal"])
        return leer_json(url)
    return {"error": f"Función desconocida: {nombre}"}


def main():
    cargar_env()
    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        print("Falta GEMINI_API_KEY en el archivo .env")
        return
    client = genai.Client(api_key=api_key)
    pregunta = input("Pregunta al ERP (o Enter para la de ejemplo): ").strip()
    if not pregunta:
        pregunta = "¿Qué productos están por agotarse y cuánto se vendió en Matriz-Ventas?"
    config = types.GenerateContentConfig(
        temperature=0,
        tools=[HERRAMIENTAS],
        system_instruction="Responde solo con los datos que te devuelven las funciones, sin inventar cifras.",
    )
    contenidos = [types.Content(role="user", parts=[types.Part(text=pregunta)])]
    for _ in range(3):
        resp = client.models.generate_content(model=MODELO, contents=contenidos, config=config)
        partes = resp.candidates[0].content.parts
        llamadas = [p.function_call for p in partes if p.function_call]
        if not llamadas:
            print(resp.text)
            return
        contenidos.append(resp.candidates[0].content)
        respuestas = []
        for llamada in llamadas:
            resultado = ejecutar_llamada(llamada)
            respuestas.append(
                types.Part.from_function_response(
                    name=llamada.name, response={"resultado": resultado}
                )
            )
        contenidos.append(types.Content(role="user", parts=respuestas))
    print("Se acabaron los turnos sin respuesta final.")


if __name__ == "__main__":
    main()
