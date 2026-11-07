"""Adaptador para recopilar y normalizar prestadores y atractivos turísticos desde SERNATUR.

Conecta con el Registro Nacional de Prestadores y Servicios Turísticos oficial de SERNATUR
(serviciosturisticos.sernatur.cl), extrae los prestadores y atractivos de Valdivia,
y los normaliza hacia el modelo de ServicioTuristico de FiveQuestions.
"""

from __future__ import annotations

import logging
import re
import ssl
import unicodedata
import urllib.parse
import urllib.request
from collections.abc import Mapping
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass
from typing import Any

from fivequestions.catalogo.dominio.servicio import ServicioTuristico
from fivequestions.catalogo.dominio.validacion import validar_registro
from fivequestions.vocabulario import Alergeno, Categoria, Intensidad, Motivo, TipoServicio

logger = logging.getLogger(__name__)

URL_BASE_SERNATUR = "https://serviciosturisticos.sernatur.cl"

ZONAS_VALDIVIA = [
    ("Niebla", ["niebla", "castillo de niebla", "cancahual", "los molinos", "playa grande"]),
    ("Isla Teja", ["teja", "los ciruelos", "los laureles", "jardin botanico", "uach", "museo historico"]),
    ("Costanera", ["costanera", "arturo prat", "mercado fluvial", "feria fluvial", "muelle"]),
    ("Torobayo", ["torobayo", "kunstmann"]),
    ("Punucapa", ["punucapa"]),
    ("Costa y Bosque", ["oncol", "curinanco", "curiñanco", "pilolcura", "selva valdiviana"]),
    (
        "Centro",
        [
            "centro",
            "perez rosales",
            "caupolican",
            "picarte",
            "carampangue",
            "general lagos",
            "camacho",
            "arauco",
            "independencia",
            "anwandter",
        ],
    ),
]

COORDENADAS_ZONA = {
    "Centro": (-39.8142, -73.2458),
    "Isla Teja": (-39.8085, -73.2530),
    "Costanera": (-39.8130, -73.2480),
    "Niebla": (-39.8660, -73.3960),
    "Torobayo": (-39.8310, -73.2840),
    "Punucapa": (-39.7350, -73.3150),
    "Costa y Bosque": (-39.7000, -73.3260),
}


# Chile continental, Rapa Nui y Juan Fernández, con margen. La Antártica queda fuera: ahí la latitud supera a la
# longitud en valor absoluto y la regla de abajo no sirve.
_LATITUD_CHILE = (-56.5, -17.0)
_LONGITUD_CHILE = (-110.0, -66.0)


def normalizar_coordenadas(lat: float, lng: float) -> tuple[float, float] | None:
    """Corrige los errores frecuentes del registro de SERNATUR (#85): signos perdidos y latitud y longitud invertidas.

    Chile está al sur y al oeste, así que ambas coordenadas son negativas; y en Chile continental, Rapa Nui y Juan
    Fernández la longitud es mayor que la latitud en valor absoluto. Si aun así quedan fuera de ese rango, devuelve
    None: no se adivina.
    """
    latitud, longitud = -abs(lat), -abs(lng)
    if abs(latitud) > abs(longitud):
        latitud, longitud = longitud, latitud
    dentro = _LATITUD_CHILE[0] <= latitud <= _LATITUD_CHILE[1] and _LONGITUD_CHILE[0] <= longitud <= _LONGITUD_CHILE[1]
    return (latitud, longitud) if dentro else None


def _normalizar_slug(texto: str) -> str:
    s = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode("ascii").lower()
    s = re.sub(r"[^a-z0-9]+", "-", s).strip("-")
    return s


@dataclass(frozen=True, slots=True)
class TarjetaSernatur:
    href: str
    nombre: str
    clase: str
    foto_url: str = ""


class ClienteSernatur:
    """Cliente HTTP para interactuar con la plataforma pública de SERNATUR."""

    def __init__(self, timeout: float = 6.0) -> None:
        self.timeout = timeout
        self.ctx = ssl.create_default_context()
        self.ctx.check_hostname = False
        self.ctx.verify_mode = ssl.CERT_NONE

    def _get(self, url: str) -> str:
        if not url.startswith(("http://", "https://")):
            raise ValueError(f"Esquema no permitido: {url}")
        headers = {
            "User-Agent": (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
            ),
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "es-CL,es;q=0.9,en;q=0.8",
        }
        req = urllib.request.Request(url, headers=headers)  # noqa: S310
        with urllib.request.urlopen(req, context=self.ctx, timeout=self.timeout) as resp:  # noqa: S310
            return str(resp.read().decode("utf-8", errors="ignore"))

    def buscar_servicios(
        self, comuna: str = "Valdivia", tipo_servicio: int = 0, pagina: int = 1
    ) -> tuple[list[TarjetaSernatur], int]:
        """Consulta el buscador de SERNATUR y extrae las tarjetas de prestadores de la página."""
        params = urllib.parse.urlencode(
            {
                "page": pagina,
                "nombre": "",
                "tipo_servicio": tipo_servicio,
                "comuna_nombre": comuna,
            }
        )
        url = f"{URL_BASE_SERNATUR}/resultado.php?{params}"
        html = self._get(url)

        card_pattern = re.compile(
            r'<a style="text-decoration: none; width: 100%;" href="([^"]+)">([\s\S]*?)</a>',
            re.MULTILINE,
        )

        tarjetas: list[TarjetaSernatur] = []
        for match in card_pattern.finditer(html):
            href = match.group(1).strip()
            block = match.group(2)

            clase_m = re.search(r'<span class="clase-b">([\s\S]*?)</span>', block)
            nombre_m = re.search(r'<h3 class="nombre"[^>]*>([\s\S]*?)</h3>', block)
            if not clase_m or not nombre_m:
                continue

            clase = re.sub(r"\s+", " ", clase_m.group(1)).strip()
            nombre = re.sub(r"\s+", " ", nombre_m.group(1)).strip()

            foto_m = re.search(r'<img[^>]+src="([^"]+)"', block)
            foto = foto_m.group(1).strip() if foto_m else ""

            tarjetas.append(TarjetaSernatur(href=href, nombre=nombre, clase=clase, foto_url=foto))

        paginas_encontradas = [int(p) for p in re.findall(r'href="[^"]*page=(\d+)[^"]*"', html)]
        max_pag = max(paginas_encontradas) if paginas_encontradas else pagina
        return tarjetas, max_pag

    def obtener_detalle(self, href: str) -> dict[str, Any]:
        """Obtiene y analiza los detalles de un prestador específico desde su página."""
        url = f"{URL_BASE_SERNATUR}{href}" if href.startswith("/") else f"{URL_BASE_SERNATUR}/{href}"
        try:
            html = self._get(url)
        except Exception as e:
            logger.warning("No se pudo obtener detalle de %s: %s", url, e)
            return {}

        detalles: dict[str, Any] = {}

        # Coordenadas desde el iframe de Google Maps
        coords_match = re.search(r"maps/embed/v1/place\?[^\"\']*q=(-?\d+\.\d+),(-?\d+\.\d+)", html)
        if coords_match:
            try:
                detalles["lat"] = float(coords_match.group(1))
                detalles["lng"] = float(coords_match.group(2))
            except ValueError:
                pass

        # Dirección
        dir_match = re.search(r"Direcci[oó]n:\s*<b>(.*?)</b>", html, re.IGNORECASE)
        if dir_match:
            detalles["direccion"] = re.sub(r"\s+", " ", dir_match.group(1)).strip()

        # Localidad
        loc_match = re.search(r"Localidad:\s*<b>(.*?)</b>", html, re.IGNORECASE)
        if loc_match:
            detalles["localidad"] = re.sub(r"\s+", " ", loc_match.group(1)).strip()

        # Email
        email_match = re.search(r"Email:\s*<b[^>]*>(.*?)</b>", html, re.IGNORECASE)
        if email_match:
            detalles["email"] = email_match.group(1).strip()

        # Sitio web
        web_match = re.search(r'<a class="btn-web[^"]*"[^>]*href="([^"]+)"', html, re.IGNORECASE)
        if web_match:
            detalles["web"] = web_match.group(1).strip()

        # Teléfono
        tel_match = re.search(r"Tel[eé]fono:\s*<b>(.*?)</b>", html, re.IGNORECASE)
        if tel_match:
            detalles["telefono"] = tel_match.group(1).strip()

        return detalles


def normalizar_servicio_sernatur(
    tarjeta: TarjetaSernatur,
    detalles: Mapping[str, Any] | None = None,
    destino_id: str = "valdivia",
    nombre_destino: str = "Valdivia",
) -> dict[str, Any]:
    """Mapea una tarjeta de SERNATUR y sus detalles al esquema de ServicioTuristico."""
    detalles = detalles or {}
    nombre = tarjeta.nombre.strip()
    clase = tarjeta.clase.strip().lower()

    partes_href = tarjeta.href.strip("/").split("-")
    id_num = partes_href[0] if partes_href else "0"
    slug_base = "-".join(partes_href[1:]) if len(partes_href) > 1 else nombre
    slug = _normalizar_slug(slug_base)
    id_servicio = f"vdv-sernatur-{id_num}-{slug}"[:50].rstrip("-")
    if not re.match(r"^[a-z0-9]+(?:-[a-z0-9]+)*$", id_servicio):
        id_servicio = f"vdv-sernatur-{id_num}"

    direccion = str(detalles.get("direccion", "")).strip()
    localidad = str(detalles.get("localidad", "")).strip()
    web = str(detalles.get("web", "")).strip()

    # Clasificación por TipoServicio
    if any(
        k in clase
        for k in [
            "hotel",
            "hostal",
            "apart",
            "cabaña",
            "cabana",
            "camping",
            "alojamiento",
            "hospedaje",
            "departamento",
            "lodge",
            "reserva",
        ]
    ):
        tipo = TipoServicio.ALOJAMIENTO
        categorias = (
            [Categoria.NATURALEZA] if any(k in clase for k in ["camping", "lodge"]) else [Categoria.HISTORIA_Y_CULTURA]
        )
        motivos = [Motivo.DESCANSAR, Motivo.FAMILIA_CON_NINOS, Motivo.ESCAPADA_EN_PAREJA]
        precio = 35000 if "hotel" in clase else 25000
        cap_min, cap_max = 1, 6
        intensidad = Intensidad.BAJA
        alergenos: list[Alergeno] = []
        opciones_sin: list[Alergeno] = []
        accesible = True
    elif any(k in clase for k in ["restaurante", "comida", "bar", "growler", "cafe", "cerveza"]):
        tipo = TipoServicio.GASTRONOMIA
        categorias = [Categoria.COMIDA_Y_CERVEZA]
        motivos = [Motivo.DESCANSAR, Motivo.ESCAPADA_EN_PAREJA, Motivo.TRABAJO_Y_TIEMPO_LIBRE]
        precio = 15000
        cap_min, cap_max = 1, 40
        intensidad = Intensidad.BAJA
        alergenos = [Alergeno.GLUTEN, Alergeno.LECHE]
        opciones_sin = [Alergeno.GLUTEN]
        accesible = True
    elif any(
        k in clase
        for k in [
            "museo",
            "monumento",
            "patrimonio",
            "histórico",
            "historico",
            "santuario",
            "cultural",
            "artesan",
        ]
    ):
        tipo = TipoServicio.ATRACTIVO
        categorias = [Categoria.HISTORIA_Y_CULTURA]
        motivos = [Motivo.DESCANSAR, Motivo.FAMILIA_CON_NINOS, Motivo.TRABAJO_Y_TIEMPO_LIBRE]
        precio = 2500
        cap_min, cap_max = 1, 80
        intensidad = Intensidad.BAJA
        alergenos = []
        opciones_sin = []
        accesible = True
    else:  # Actividades, turismo aventura, navegación fluvial, etc.
        tipo = TipoServicio.ACTIVIDAD
        nombre_lower = nombre.lower()
        if any(k in nombre_lower or k in clase for k in ["rio", "río", "naveg", "fluvial", "kayak", "bote", "barco"]):
            categorias = [Categoria.RIO_Y_NAVEGACION]
        elif any(k in nombre_lower or k in clase for k in ["montaña", "trekking", "bosque", "parque", "selva"]):
            categorias = [Categoria.NATURALEZA]
        else:
            categorias = [Categoria.NATURALEZA, Categoria.HISTORIA_Y_CULTURA]
        motivos = [Motivo.AVENTURA, Motivo.FAMILIA_CON_NINOS, Motivo.ESCAPADA_EN_PAREJA]
        precio = 18000
        cap_min, cap_max = 1, 15
        intensidad = (
            Intensidad.MEDIA
            if "aventura" in clase or "kayak" in nombre_lower or "montaña" in clase
            else Intensidad.BAJA
        )
        alergenos = []
        opciones_sin = []
        accesible = intensidad is Intensidad.BAJA

    # Inferencia de Zona
    texto_zona = f"{nombre} {direccion} {localidad} {clase}".lower()
    lat = detalles.get("lat")
    lng = detalles.get("lng")

    zona = "Centro"
    for zname, palabras in ZONAS_VALDIVIA:
        if any(p in texto_zona for p in palabras):
            zona = zname
            break

    coordenadas = normalizar_coordenadas(float(lat), float(lng)) if lat is not None and lng is not None else None
    if coordenadas is None:
        # Sin coordenadas utilizables, el centro de su zona: es una ubicación aproximada y queda avisado.
        logger.warning("%s sin coordenadas utilizables en SERNATUR: se usa el centro de %s", id_servicio, zona)
    lat_f, lng_f = coordenadas or COORDENADAS_ZONA[zona]

    # Construcción de descripción informativa
    desc_partes = [f"Servicio oficial registrado en SERNATUR ({tarjeta.clase})."]
    if direccion:
        desc_partes.append(f"Dirección: {direccion}.")
    if web:
        desc_partes.append(f"Web: {web}")
    descripcion = " ".join(desc_partes)

    return {
        "id": id_servicio,
        "destino": destino_id,
        "tipo": tipo.value,
        "nombre": nombre,
        "descripcion": descripcion,
        "zona": zona,
        "latitud": round(lat_f, 5),
        "longitud": round(lng_f, 5),
        "precio_por_persona": precio,
        "capacidad_min": cap_min,
        "capacidad_max": cap_max,
        "intensidad": intensidad.value,
        "accesible": accesible,
        "alergenos": [a.value for a in alergenos],
        "opciones_sin": [a.value for a in opciones_sin],
        "categorias": [c.value for c in categorias],
        "motivos": [m.value for m in motivos],
        "es_ejemplo": False,
        "fuente": f"SERNATUR - Registro Nacional de Prestadores de Servicios Turísticos ({nombre_destino})",
    }


def extraer_catalogo_sernatur(
    comuna: str = "Valdivia",
    destino_id: str = "valdivia",
    paginas: int = 2,
    max_trabajadores: int = 5,
    cliente: ClienteSernatur | None = None,
) -> tuple[list[dict[str, object]], list[dict[str, object]]]:
    """Descarga de SERNATUR, normaliza y valida los servicios de la comuna indicada.

    Devuelve una tupla (destinos, servicios) lista para guardar en JSON o cargar en la base.
    """
    cli = cliente or ClienteSernatur()
    destinos: list[dict[str, object]] = [{"id": destino_id, "nombre": comuna}]
    servicios_dict: list[dict[str, object]] = []
    vistos: set[str] = set()

    todas_tarjetas: list[TarjetaSernatur] = []
    for p in range(1, paginas + 1):
        tarjetas, _ = cli.buscar_servicios(comuna=comuna, pagina=p)
        if not tarjetas:
            break
        todas_tarjetas.extend(tarjetas)

    # Descarga concurrente de detalles
    detalles_por_href: dict[str, dict[str, Any]] = {}
    with ThreadPoolExecutor(max_workers=max_trabajadores) as pool:
        futuros = {pool.submit(cli.obtener_detalle, t.href): t.href for t in todas_tarjetas}
        for fut in as_completed(futuros):
            href = futuros[fut]
            try:
                detalles_por_href[href] = fut.result()
            except Exception as e:
                logger.warning("Fallo al descargar detalle de %s: %s", href, e)
                detalles_por_href[href] = {}

    for tarjeta in todas_tarjetas:
        det = detalles_por_href.get(tarjeta.href, {})
        reg = normalizar_servicio_sernatur(tarjeta, det, destino_id=destino_id, nombre_destino=comuna)
        sid = str(reg["id"])
        if sid in vistos:
            continue
        vistos.add(sid)

        resultado = validar_registro(reg, len(servicios_dict) + 1)
        if isinstance(resultado, ServicioTuristico):
            servicios_dict.append(reg)
        else:
            logger.warning("Servicio %s rechazado por validador: %s", sid, resultado)

    return destinos, servicios_dict
