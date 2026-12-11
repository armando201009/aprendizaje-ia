import json
import math
import os
import urllib.parse
import urllib.request
from datetime import date

from google import genai
from google.genai import types

MODELO = "gemini-3.5-flash-lite"
MODELO_EMBEDDINGS = "gemini-embedding-001"
MEMORIA_PATH = "memoria_agente.json"
INDICE = []  # lista de {"producto": dict, "texto": str, "vector": list[float]}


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


def similitud_coseno(a, b):
    numerador = sum(x * y for x, y in zip(a, b))
    norma_a = math.sqrt(sum(x * x for x in a))
    norma_b = math.sqrt(sum(y * y for y in b))
    if norma_a == 0 or norma_b == 0:
        return 0.0
    return numerador / (norma_a * norma_b)


def texto_producto(p):
    partes = [str(p.get("nombre", ""))]
    if p.get("descripcion"):
        partes.append(str(p.get("descripcion")))
    partes.append(f"Precio: {p.get('precio', '')}.")
    partes.append(f"Existencia: {p.get('existencia', '')}.")
    if p.get("sucursal"):
        partes.append(f"Sucursal: {p.get('sucursal')}.")
    return " ".join(partes)


def construir_indice(client):
    global INDICE
    try:
        productos = leer_json("http://127.0.0.1:8000/productos")
    except Exception as e:
        print(f"No se pudo cargar el catálogo para el índice RAG: {e}")
        INDICE = []
        return
    textos = [texto_producto(p) for p in productos]
    if not textos:
        INDICE = []
        return
    resp = client.models.embed_content(model=MODELO_EMBEDDINGS, contents=textos)
    INDICE = [
        {"producto": p, "texto": t, "vector": list(e.values)}
        for p, t, e in zip(productos, textos, resp.embeddings)
    ]
    print(f"Índice RAG listo: {len(INDICE)} productos.")


def buscar_semantico(client, consulta):
    if not INDICE:
        return {"error": "El índice RAG está vacío. Verifica que la API responda en /productos."}
    resp = client.models.embed_content(model=MODELO_EMBEDDINGS, contents=[consulta])
    vector = list(resp.embeddings[0].values)
    puntuados = [
        (similitud_coseno(vector, item["vector"]), item["producto"])
        for item in INDICE
    ]
    puntuados.sort(key=lambda par: par[0], reverse=True)
    top = []
    for sim, producto in puntuados[:3]:
        item = dict(producto)
        item["similitud"] = round(sim, 3)
        top.append(item)
    return top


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
            name="buscar_semantico",
            description="Busca productos por significado en el catálogo del ERP. Úsala cuando la pregunta describe un uso o necesidad sin nombrar un producto exacto, por ejemplo 'busco algo para colar una losa'. Devuelve los 3 productos más parecidos por significado, con su precio y existencia reales y un puntaje de similitud.",
            parameters=types.Schema(
                type=types.Type.OBJECT,
                properties={
                    "consulta": types.Schema(
                        type=types.Type.STRING,
                        description="La necesidad del usuario en lenguaje natural, por ejemplo 'algo para colar una losa'.",
                    ),
                },
                required=["consulta"],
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


def ejecutar_llamada(llamada, client):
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
    if nombre == "buscar_semantico":
        return buscar_semantico(client, args.get("consulta", ""))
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
    construir_indice(client)
    notas = cargar_notas()
    instruccion = (
        "Responde solo con los datos que te devuelven las funciones, sin inventar cifras. "
        "Si la pregunta nombra un producto exacto, usa buscar_producto. "
        "Si describe una necesidad o un uso sin nombrar el producto, usa buscar_semantico. "
        "Si los productos que devuelve buscar_semantico no tienen que ver con la pregunta, dilo y no inventes un producto."
    )
    if notas:
        lista = "\n".join(f"- {n.get('fecha', '')}: {n.get('texto', '')}" for n in notas)
        instruccion += "\nNotas que el usuario te pidió recordar:\n" + lista
    config = types.GenerateContentConfig(
        temperature=0,
        tools=[HERRAMIENTAS],
        system_instruction=instruccion,
    )
    contenidos = []
    print("Agente RAG listo. Escribe tu pregunta (Enter vacío para salir).")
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
                resultado = ejecutar_llamada(llamada, client)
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
