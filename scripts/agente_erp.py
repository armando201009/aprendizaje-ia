import json
import os
import urllib.parse
import urllib.request
from datetime import date

from google import genai
from google.genai import types

MODELO = "gemini-3.5-flash-lite"
MEMORIA_PATH = "memoria_agente.json"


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


def cargar_notas():
    if not os.path.exists(MEMORIA_PATH):
        return []
    try:
        with open(MEMORIA_PATH, encoding="utf-8") as f:
            notas = json.load(f)
        return notas if isinstance(notas, list) else []
    except (json.JSONDecodeError, OSError):
        return []


def guardar_nota_en_archivo(texto):
    notas = cargar_notas()
    notas.append({"fecha": date.today().isoformat(), "texto": texto})
    with open(MEMORIA_PATH, "w", encoding="utf-8") as f:
        json.dump(notas, f, ensure_ascii=False, indent=2)
    return notas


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
        types.FunctionDeclaration(
            name="buscar_producto",
            description="Busca productos por nombre parcial en el inventario del ERP. Devuelve los productos cuyo nombre contiene el texto buscado, con precio y existencia.",
            parameters=types.Schema(
                type=types.Type.OBJECT,
                properties={
                    "nombre": types.Schema(
                        type=types.Type.STRING,
                        description="Texto parcial del nombre del producto, por ejemplo 'varilla'.",
                    ),
                },
                required=["nombre"],
            ),
        ),
        types.FunctionDeclaration(
            name="guardar_nota",
            description="Guarda una nota en la memoria persistente del agente para recordarla en sesiones futuras.",
            parameters=types.Schema(
                type=types.Type.OBJECT,
                properties={
                    "texto": types.Schema(
                        type=types.Type.STRING,
                        description="La nota a recordar, por ejemplo 'el encargado de Matriz-Ventas se llama Carlos'.",
                    ),
                },
                required=["texto"],
            ),
        ),
        types.FunctionDeclaration(
            name="leer_notas",
            description="Devuelve las notas guardadas en la memoria persistente del agente.",
            parameters=types.Schema(type=types.Type.OBJECT, properties={}),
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
    if nombre == "buscar_producto":
        productos = leer_json("http://127.0.0.1:8000/productos")
        texto = (args.get("nombre") or "").lower()
        return [p for p in productos if texto in str(p.get("nombre", "")).lower()]
    if nombre == "guardar_nota":
        guardar_nota_en_archivo(args.get("texto", ""))
        return {"ok": True, "nota_guardada": args.get("texto", "")}
    if nombre == "leer_notas":
        return cargar_notas()
    return {"error": f"Función desconocida: {nombre}"}


def main():
    cargar_env()
    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        print("Falta GEMINI_API_KEY en el archivo .env")
        return
    client = genai.Client(api_key=api_key)
    notas = cargar_notas()
    instruccion = "Responde solo con los datos que te devuelven las funciones, sin inventar cifras."
    if notas:
        lista = "\n".join(f"- {n.get('fecha', '')}: {n.get('texto', '')}" for n in notas)
        instruccion += "\nNotas que el usuario te pidió recordar:\n" + lista
    config = types.GenerateContentConfig(
        temperature=0,
        tools=[HERRAMIENTAS],
        system_instruction=instruccion,
    )
    contenidos = []
    print("Agente ERP listo. Escribe tu pregunta (Enter vacío para salir).")
    while True:
        pregunta = input("Tú: ").strip()
        if not pregunta:
            print("Hasta luego.")
            return
        contenidos.append(types.Content(role="user", parts=[types.Part(text=pregunta)]))
        respondio = False
        for _ in range(3):
            resp = client.models.generate_content(model=MODELO, contents=contenidos, config=config)
            partes = resp.candidates[0].content.parts
            contenidos.append(resp.candidates[0].content)
            llamadas = [p.function_call for p in partes if p.function_call]
            if not llamadas:
                print("Agente:", resp.text)
                respondio = True
                break
            respuestas = []
            for llamada in llamadas:
                resultado = ejecutar_llamada(llamada)
                respuestas.append(
                    types.Part.from_function_response(
                        name=llamada.name, response={"resultado": resultado}
                    )
                )
            contenidos.append(types.Content(role="user", parts=respuestas))
        if not respondio:
            print("Se acabaron los turnos sin respuesta final.")
        contenidos = contenidos[-10:]
        while contenidos and (
            contenidos[0].role != "user"
            or any(p.function_response for p in (contenidos[0].parts or []))
        ):
            contenidos.pop(0)


if __name__ == "__main__":
    main()
