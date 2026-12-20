import asyncio
import json
import os
import re
import ssl
import unicodedata
from pathlib import Path
from typing import Any, Dict, List, Optional
from urllib.parse import quote

import httpx
import pymupdf
from dotenv import load_dotenv

try:
    import truststore
    truststore.inject_into_ssl()
except Exception:
    truststore = None
from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from google import genai
from google.genai import types
from pydantic import BaseModel, Field

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")

PDFS_DIR = Path(os.getenv("PDFS_DIR", str(BASE_DIR / "pdfs")))
PDFS_DIR.mkdir(parents=True, exist_ok=True)
INDEX_PATH = BASE_DIR / "pdfs_index.json"
HTML_PATH = BASE_DIR / "panel_estudio_unap_1mes.html"

UNAP_TOPICS = [
    {
        "id": 1,
        "title": "Objeto de estudio y Bioquímica",
        "keywords": [
            "bioelementos", "biomoleculas", "glucidos", "carbohidratos", "monosacarido",
            "disacarido", "polisacarido", "sacarosa", "celulosa", "glucogeno", "almidon",
            "lipidos", "acidos grasos", "colesterol", "esteroides", "proteinas", "aminoacidos",
            "peptidico", "enzimas", "biocatalizador", "vitaminas", "acidos nucleicos",
            "nucleotidos", "adn", "arn", "chargaff", "purina", "pirimidina", "agua",
            "puente de hidrogeno", "desnaturalizacion", "citocromos", "queratina"
        ],
    },
    {
        "id": 2,
        "title": "Método científico",
        "keywords": [
            "metodo cientifico", "hipotesis", "observacion", "experimentacion",
            "variable independiente", "variable dependiente", "proyecto de investigacion",
            "investigacion y desarrollo", "marco teorico", "metodologia cientifica"
        ],
    },
    {
        "id": 3,
        "title": "Célula procariota, virus y eucariota",
        "keywords": [
            "procariota", "bacteria", "bacterias", "peptidoglucano", "mureina", "gram",
            "nucleoide", "mesosoma", "flagelo", "virus", "capside", "capsomero", "priones",
            "viroides", "bacteriofago", "ciclo litico", "lisogenico", "eucariota",
            "organelas", "ribosoma", "mitocondria", "cloroplasto", "lisosoma", "peroxisoma",
            "glioxisoma", "codigo genetico", "traduccion", "transcripcion", "biorremediacion"
        ],
    },
    {
        "id": 4,
        "title": "Fisiología celular",
        "keywords": [
            "transporte de membrana", "difusion", "osmosis", "bomba sodio potasio",
            "transporte activo", "endocitosis", "exocitosis", "metabolismo", "glucolisis",
            "ciclo de krebs", "fosforilacion oxidativa", "respiracion celular", "fermentacion",
            "atp", "anabolismo", "catabolismo"
        ],
    },
    {
        "id": 5,
        "title": "Tejidos (animales y vegetales)",
        "keywords": [
            "histologia", "tejido epitelial", "tejido conectivo", "tejido muscular",
            "tejido nervioso", "meristemo", "parenquima", "colenquima", "esclerenquima",
            "xilema", "floema", "savia bruta", "savia elaborada", "cartilago", "oseo"
        ],
    },
    {
        "id": 6,
        "title": "Nutrición y sistema respiratorio",
        "keywords": [
            "fotosintesis", "fase luminica", "ciclo de calvin", "rubisco", "tilacoide",
            "sistema respiratorio", "pulmones", "alveolo", "neumocito", "surfactante",
            "traquea", "bronquios", "hematosis", "diafragma", "pleura", "laringe"
        ],
    },
    {
        "id": 7,
        "title": "Sistema digestivo",
        "keywords": [
            "digestivo", "estomago", "celulas parietales", "pepsinogeno", "hcl",
            "factor intrinseco", "duodeno", "yeyuno", "ileon", "higado", "bilis",
            "pancreas", "amilasa", "lipasa", "tripsina", "vellosidades", "esofago"
        ],
    },
    {
        "id": 8,
        "title": "Sistema cardiovascular y circulatorio",
        "keywords": [
            "cardiovascular", "corazon", "nodulo sinusal", "haz de his", "purkinje",
            "valvula mitral", "tricuspide", "aorta", "arteria pulmonar", "venas pulmonares",
            "sistole", "diastole", "ruido cardiaco", "hematologia", "eritrocito", "plaquetas"
        ],
    },
    {
        "id": 9,
        "title": "Sistema urinario / excretor",
        "keywords": [
            "urinario", "excretor", "rinon", "nefron", "nefrona", "glomerulo",
            "tubulo contorneado proximal", "asa de henle", "filtracion glomerular",
            "reabsorcion", "orina", "ureter", "vejiga", "uretra", "capsula de bowman"
        ],
    },
    {
        "id": 10,
        "title": "Sistema endocrino e inmune",
        "keywords": [
            "endocrino", "hormona", "hipotalamo", "hipofisis", "neurohipofisis",
            "adenohipofisis", "adh", "vasopresina", "oxitocina", "insulina", "glucagon",
            "tiroides", "suprarrenal", "cortisol", "aldosterona", "inmune", "anticuerpo",
            "linfocito", "inmunoglobulina", "celula plasmatica", "macrofago"
        ],
    },
    {
        "id": 11,
        "title": "Sistema nervioso y sentidos",
        "keywords": [
            "sistema nervioso", "neurona", "sinapsis", "mielina", "nodulos de ranvier",
            "meninges", "duramadre", "aracnoides", "piamadre", "pares craneales",
            "cerebelo", "medula espinal", "simpatico", "parasimpatico", "retina",
            "conos y bastones", "oido", "olfato", "gusto", "neurotransmisor"
        ],
    },
    {
        "id": 12,
        "title": "Reproducción y ciclo celular",
        "keywords": [
            "mitosis", "meiosis", "profase", "paquiteno", "crossing over", "metafase",
            "anafase", "telofase", "ciclo celular", "ovogenesis", "espermatogenesis",
            "fecundacion", "embriologia", "reproductor", "placenta", "gameto"
        ],
    },
    {
        "id": 13,
        "title": "Genética humana y mendeliana",
        "keywords": [
            "genetica", "mendel", "alelo", "fenotipo", "genotipo", "heterocigoto",
            "homocigoto", "citogenetica", "cariotipo", "aneuploidia", "trisomia",
            "monosomia", "sindrome de down", "turner", "klinefelter", "edwards",
            "patau", "lejeune", "deleccion", "mutacion", "herencia ligada al sexo"
        ],
    },
    {
        "id": 14,
        "title": "Evolución y taxonomía",
        "keywords": [
            "evolucion", "darwin", "lamarck", "seleccion natural", "organos homologos",
            "organos analogos", "especiacion", "taxonomia", "nomenclatura binomial",
            "linneo", "filogenia", "reinos", "dominios", "woese", "whittaker"
        ],
    },
    {
        "id": 15,
        "title": "Reino Animalia y locomoción",
        "keywords": [
            "animalia", "invertebrados", "vertebrados", "artropodos", "poriferos",
            "cnidarios", "platelmintos", "nematodos", "moluscos", "anelidos",
            "equinodermos", "cordados", "esqueleto", "huesos", "axial", "apendicular"
        ],
    },
    {
        "id": 16,
        "title": "Reino Plantae",
        "keywords": [
            "plantae", "briofitas", "pteridofitas", "gimnospermas", "angiospermas",
            "fanerogamas", "espermatofitas", "semilla", "flor", "fruto", "germinacion",
            "cotiledon", "radicula", "plumula", "polinizacion"
        ],
    },
    {
        "id": 17,
        "title": "Salud y enfermedad",
        "keywords": [
            "salud", "enfermedad", "patogenicidad", "virulencia", "profilaxis",
            "tuberculosis", "colera", "tetanos", "sifilis", "gonorrea", "carrion",
            "bartonella", "chancro", "tifoidea", "lepra", "vih", "dengue", "malaria",
            "aedes", "anopheles", "lutzomyia", "micosis", "parasito", "epidemia"
        ],
    },
    {
        "id": 18,
        "title": "Ecología y relaciones bióticas",
        "keywords": [
            "ecologia", "ecosistema", "cadena trofica", "diezmo ecologico", "bioma",
            "mutualismo", "comensalismo", "amensalismo", "parasitismo", "competencia",
            "sucesion ecologica", "liquenes", "micorrizas", "nicho ecologico", "habitat"
        ],
    },
    {
        "id": 19,
        "title": "Conservación y ANP del Perú",
        "keywords": [
            "conservacion", "area natural protegida", "anp", "sinanpe", "reserva nacional",
            "parque nacional", "santuario nacional", "santuario historico", "titicaca",
            "biodiversidad", "uso directo", "uso indirecto", "manu", "huascaran"
        ],
    },
    {
        "id": 20,
        "title": "Contaminación ambiental y cambio climático",
        "keywords": [
            "contaminacion", "eutrofizacion", "efecto invernadero", "calentamiento global",
            "capa de ozono", "lluvia acida", "cambio climatico", "nitratos", "fosfatos",
            "residuos", "deforestacion"
        ],
    },
]

STOPWORDS = {
    "de", "la", "el", "los", "las", "un", "una", "unos", "unas", "en", "y", "o", "a",
    "que", "es", "son", "por", "para", "con", "sin", "del", "al", "se", "su", "sus",
    "como", "mas", "pero", "si", "no", "lo", "le", "les", "me", "mi", "mis", "tu",
    "tus", "sobre", "entre", "esta", "este", "estos", "estas", "ser", "tiene", "tienen",
    "cual", "cuales", "donde", "cuando", "porque", "explica", "explicame", "segun",
    "usa", "usan", "utiliza", "utilizan", "dime", "ayudame", "tema", "pdf", "pdfs",
    "nivel", "profesor", "feynman"
}


def normalize_text(text: str) -> str:
    nfkd = unicodedata.normalize("NFKD", text.lower())
    return "".join(ch for ch in nfkd if not unicodedata.combining(ch))


def tokenize(text: str) -> List[str]:
    norm = normalize_text(text)
    tokens = re.findall(r"[a-z0-9]{3,}", norm)
    return [t for t in tokens if t not in STOPWORDS]


def classify_text_to_topics(text: str, filename: str = "") -> List[Dict[str, Any]]:
    norm_text = normalize_text(text + " " + filename)
    scored = []
    for topic in UNAP_TOPICS:
        score = 0
        matched_kw = []
        for kw in topic["keywords"]:
            count = norm_text.count(kw)
            if count > 0:
                score += min(count, 8) * (2 if " " in kw else 1)
                matched_kw.append(kw)
        if score > 0:
            scored.append({
                "id": topic["id"],
                "title": topic["title"],
                "score": score,
                "keywords": matched_kw[:6],
            })
    scored.sort(key=lambda x: x["score"], reverse=True)
    return scored[:4]


def extract_pdf_entry(pdf_path: Path) -> Dict[str, Any]:
    pages_data = []
    total_chars = 0
    num_pages = 0
    try:
        doc = pymupdf.open(str(pdf_path))
        num_pages = len(doc)
        for i in range(num_pages):
            txt = doc[i].get_text("text") or ""
            cleaned = re.sub(r"\s+", " ", txt).strip()
            total_chars += len(cleaned)
            if cleaned:
                pages_data.append({"page": i + 1, "text": cleaned})
        doc.close()
    except Exception as exc:
        print(f"[WARN] PyMuPDF error on {pdf_path.name}: {exc}")
        try:
            from pypdf import PdfReader
            reader = PdfReader(str(pdf_path))
            num_pages = len(reader.pages)
            for i, p in enumerate(reader.pages):
                txt = p.extract_text() or ""
                cleaned = re.sub(r"\s+", " ", txt).strip()
                total_chars += len(cleaned)
                if cleaned:
                    pages_data.append({"page": i + 1, "text": cleaned})
        except Exception as exc2:
            print(f"[ERROR] pypdf fallback failed on {pdf_path.name}: {exc2}")

    full_sample = " ".join(p["text"] for p in pages_data[:40])
    topics = classify_text_to_topics(full_sample, pdf_path.name)
    preview = pages_data[0]["text"][:260] if pages_data else "PDF basado en imágenes/láminas (sin capa de texto extraíble)."

    return {
        "name": pdf_path.name,
        "size_bytes": pdf_path.stat().st_size,
        "mtime": pdf_path.stat().st_mtime,
        "pages_total": num_pages,
        "pages_with_text": len(pages_data),
        "total_chars": total_chars,
        "is_scanned": total_chars < 80,
        "topics": topics,
        "preview": preview,
        "pages": pages_data,
    }


class PDFIndex:
    def __init__(self) -> None:
        self.docs: Dict[str, Dict[str, Any]] = {}
        self.load_or_build()

    def load_or_build(self) -> None:
        cached: Dict[str, Dict[str, Any]] = {}
        if INDEX_PATH.exists():
            try:
                cached = json.loads(INDEX_PATH.read_text(encoding="utf-8"))
            except Exception:
                cached = {}

        updated = False
        current_files = {}
        for p in sorted(PDFS_DIR.glob("*.pdf")):
            st = p.stat()
            current_files[p.name] = p
            prev = cached.get(p.name)
            if prev and prev.get("mtime") == st.st_mtime and prev.get("size_bytes") == st.st_size:
                self.docs[p.name] = prev
            else:
                self.docs[p.name] = extract_pdf_entry(p)
                updated = True

        # Remove deleted files
        for name in list(cached.keys()):
            if name not in current_files:
                updated = True

        if updated or not INDEX_PATH.exists():
            self.save()

    def add_or_update(self, pdf_path: Path) -> Dict[str, Any]:
        entry = extract_pdf_entry(pdf_path)
        self.docs[pdf_path.name] = entry
        self.save()
        return entry

    def save(self) -> None:
        try:
            INDEX_PATH.write_text(json.dumps(self.docs, ensure_ascii=False), encoding="utf-8")
        except Exception as exc:
            print(f"[WARN] Could not save index cache: {exc}")

    def list_summary(self) -> List[Dict[str, Any]]:
        out = []
        for name in sorted(self.docs.keys(), key=lambda s: s.lower()):
            d = self.docs[name]
            out.append({
                "name": d["name"],
                "size_bytes": d["size_bytes"],
                "pages_total": d["pages_total"],
                "pages_with_text": d["pages_with_text"],
                "total_chars": d["total_chars"],
                "is_scanned": d["is_scanned"],
                "topics": d["topics"],
                "preview": d["preview"],
            })
        return out

    def search_excerpts(self, query: str, topic_id: Optional[int] = None, limit: int = 6) -> List[Dict[str, Any]]:
        q_tokens = tokenize(query)
        topic_keywords: List[str] = []
        if topic_id:
            for t in UNAP_TOPICS:
                if t["id"] == topic_id:
                    topic_keywords = t["keywords"]
                    break

        scored: List[tuple] = []
        for d in self.docs.values():
            if not d.get("pages"):
                continue
            doc_topic_ids = {t["id"] for t in d.get("topics", [])}
            topic_boost = 2.0 if (topic_id and topic_id in doc_topic_ids) else 0.0

            for page_obj in d["pages"]:
                ptxt = page_obj["text"]
                pnorm = normalize_text(ptxt)
                score = topic_boost
                matched = 0
                for tok in q_tokens:
                    cnt = pnorm.count(tok)
                    if cnt > 0:
                        matched += 1
                        score += min(cnt, 4) * 3.0
                if matched > 1:
                    score += matched * 5.0
                if topic_keywords and matched == 0:
                    for kw in topic_keywords[:10]:
                        if kw in pnorm:
                            score += 1.5
                if score > topic_boost or (topic_id and score >= 3.0):
                    scored.append((score, d["name"], page_obj["page"], ptxt))

        scored.sort(key=lambda x: x[0], reverse=True)
        results = []
        seen_per_doc: Dict[str, int] = {}
        for score, fname, pno, ptxt in scored:
            if seen_per_doc.get(fname, 0) >= 3:
                continue
            seen_per_doc[fname] = seen_per_doc.get(fname, 0) + 1
            results.append({
                "file": fname,
                "page": pno,
                "score": round(score, 1),
                "excerpt": ptxt[:1200],
            })
            if len(results) >= limit:
                break
        return results


pdf_index = PDFIndex()

app = FastAPI(title="Panel de Estudio UNAP 2026 · Tutor IA + PDFs")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class TutorMessage(BaseModel):
    role: str
    content: str


class TutorRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=4000)
    mode: str = Field(default="profesor")  # profesor | feynman | duda
    topic_id: Optional[int] = None
    use_web: bool = True
    quality: str = Field(default="profundo")  # profundo | rapido
    history: List[TutorMessage] = Field(default_factory=list)


async def search_wikipedia_es(query: str, limit: int = 2) -> List[Dict[str, str]]:
    """Busca artículos reales en Wikipedia en español y devuelve extractos verificados con URL."""
    words = [w for w in re.findall(r"[A-Za-zÁÉÍÓÚáéíóúÑñ0-9]+", query) if normalize_text(w) not in STOPWORDS and len(w) >= 3]
    clean_q = " ".join(words[:5]).strip() or query.strip()[:80]
    if not clean_q:
        return []

    headers = {"User-Agent": "PanelEstudioUNAP/1.0 (https://localhost; estudio-medicina)"}
    api_url = "https://es.wikipedia.org/w/api.php"
    try:
        verify_ctx = truststore.SSLContext(ssl.PROTOCOL_TLS_CLIENT) if truststore else True
        async with httpx.AsyncClient(timeout=8.0, headers=headers, verify=verify_ctx) as client:
            sr = await client.get(
                api_url,
                params={
                    "action": "query",
                    "list": "search",
                    "srsearch": clean_q,
                    "srlimit": limit,
                    "format": "json",
                    "utf8": 1,
                },
            )
            if sr.status_code != 200:
                return []
            items = sr.json().get("query", {}).get("search", [])
            if not items:
                return []
            titles = [it["title"] for it in items[:limit]]
            ex_resp = await client.get(
                api_url,
                params={
                    "action": "query",
                    "prop": "extracts",
                    "exintro": 1,
                    "explaintext": 1,
                    "exchars": 900,
                    "titles": "|".join(titles),
                    "format": "json",
                    "utf8": 1,
                },
            )
            if ex_resp.status_code != 200:
                return []
            pages = ex_resp.json().get("query", {}).get("pages", {})
            results = []
            for pdata in pages.values():
                title = pdata.get("title")
                extract = re.sub(r"\s+", " ", (pdata.get("extract") or "")).strip()
                if title and extract:
                    url = f"https://es.wikipedia.org/wiki/{quote(title.replace(' ', '_'))}"
                    results.append({
                        "title": title,
                        "url": url,
                        "excerpt": extract[:900],
                    })
            return results[:limit]
    except Exception as exc:
        print(f"[WARN] Wikipedia search error: {exc}")
        return []


def get_gemini_config() -> tuple[str, str, bool]:
    load_dotenv(BASE_DIR / ".env", override=True)
    api_key = (os.getenv("GEMINI_API_KEY") or "").strip()
    model = (os.getenv("GEMINI_MODEL") or "gemini-3.5-flash-lite").strip()
    use_vertex = (os.getenv("VERTEXAI") or "false").strip().lower() in ("1", "true", "yes")
    return api_key, model, use_vertex


@app.get("/")
async def serve_app():
    if not HTML_PATH.exists():
        raise HTTPException(status_code=404, detail="No se encontró panel_estudio_unap_1mes.html")
    return FileResponse(str(HTML_PATH), media_type="text/html; charset=utf-8")


@app.get("/api/health")
async def health():
    api_key, model, use_vertex = get_gemini_config()
    return {
        "status": "ok",
        "gemini_configured": bool(api_key),
        "vertexai_express": use_vertex,
        "model": model,
        "pdfs_count": len(pdf_index.docs),
        "pdfs_with_text": sum(1 for d in pdf_index.docs.values() if not d["is_scanned"]),
    }


@app.get("/api/pdfs")
async def list_pdfs():
    return {
        "pdfs": pdf_index.list_summary(),
        "total": len(pdf_index.docs),
    }


@app.post("/api/pdfs/upload")
async def upload_pdf(file: UploadFile = File(...)):
    if not file.filename:
        raise HTTPException(status_code=400, detail="Nombre de archivo inválido.")
    if not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Solo se permiten archivos .pdf")

    content = await file.read()
    if len(content) == 0:
        raise HTTPException(status_code=400, detail="El archivo PDF está vacío.")
    if not content.startswith(b"%PDF"):
        raise HTTPException(status_code=400, detail="El archivo no tiene una cabecera PDF válida.")

    safe_name = re.sub(r'[<>:"/\\|?*]+', "_", Path(file.filename).name).strip()
    if not safe_name.lower().endswith(".pdf"):
        safe_name += ".pdf"

    dest = PDFS_DIR / safe_name
    dest.write_bytes(content)

    entry = pdf_index.add_or_update(dest)
    return {
        "status": "ok",
        "message": f"PDF '{safe_name}' guardado, indexado y listo para el Tutor UNAP.",
        "pdf": {
            "name": entry["name"],
            "size_bytes": entry["size_bytes"],
            "pages_total": entry["pages_total"],
            "pages_with_text": entry["pages_with_text"],
            "total_chars": entry["total_chars"],
            "is_scanned": entry["is_scanned"],
            "topics": entry["topics"],
            "preview": entry["preview"],
        },
    }


@app.post("/api/tutor")
async def tutor_chat(req: TutorRequest):
    excerpts = pdf_index.search_excerpts(req.message, topic_id=req.topic_id, limit=5)
    topic_label = None
    if req.topic_id:
        for t in UNAP_TOPICS:
            if t["id"] == req.topic_id:
                topic_label = f"Tema {t['id']}: {t['title']}"
                break

    sources_out = [
        {"file": ex["file"], "page": ex["page"], "snippet": ex["excerpt"][:180] + "..."}
        for ex in excerpts
    ]

    web_results: List[Dict[str, str]] = []
    if req.use_web:
        web_query = req.message
        if topic_label and len(tokenize(req.message)) < 3:
            web_query = f"{topic_label} {req.message}"
        web_results = await search_wikipedia_es(web_query, limit=2)

    web_sources_out = [
        {"title": w["title"], "url": w["url"], "snippet": w["excerpt"][:180] + "..."}
        for w in web_results
    ]

    api_key, model, use_vertex = get_gemini_config()
    if not api_key:
        if excerpts:
            citas = "\n".join(
                f"- **{ex['file']} (p. {ex['page']})**: {ex['excerpt'][:260]}..."
                for ex in excerpts[:3]
            )
            msg = (
                "El servidor local y el buscador de tus PDFs están activos, pero falta configurar `GEMINI_API_KEY` en tu archivo `.env`.\n\n"
                "**Extractos reales encontrados en tu carpeta `pdfs/` para tu consulta:**\n"
                f"{citas}\n\n"
                "**Cómo activar el Tutor IA en vivo:** abre `.env` en la carpeta del proyecto, pega tu clave de Vertex AI Express Mode (`GEMINI_API_KEY=AQ....`) y vuelve a enviar tu pregunta (no necesitas reiniciar)."
            )
        else:
            msg = (
                "Falta configurar `GEMINI_API_KEY` en tu archivo `.env` para conectar con Vertex AI Express Mode (`google-genai`, `vertexai=True`). "
                "Pega tu clave `AQ....` en `.env` y vuelve a preguntar."
            )
        return JSONResponse({
            "reply": msg,
            "configured": False,
            "mode": req.mode,
            "sources": sources_out,
        })

    mode_instructions = {
        "profesor": (
            "MODO PROFESOR UNAP: Enseña el tema con rigor preuniversitario/médico, claridad paso a paso, "
            "mecanismo fisiológico/bioquímico, trampa típica de examen UNAP y 1 mini-pregunta de comprobación al final."
        ),
        "feynman": (
            "MODO EVALUADOR FEYNMAN: El estudiante intenta explicar un concepto con sus propias palabras. "
            "Evalúa su explicación con estructura clara: 1) Lo que explicó bien, 2) Vacíos o imprecisiones detectadas "
            "(citando tus PDFs), 3) Versión corregida nivel examen Medicina UNAP, 4) Nota del 1 al 10 y 1 pregunta de repregunta."
        ),
        "duda": (
            "MODO RESOLUCIÓN DE DUDAS CON PDFs: Responde de forma directa, precisa y verificada usando prioritariamente "
            "los extractos reales de los PDFs del estudiante y citando siempre [Archivo · p. X]."
        ),
    }

    context_block = "No se encontraron coincidencias textuales directas en los PDFs indexados para esta consulta."
    if excerpts:
        blocks = []
        for ex in excerpts:
            blocks.append(f"[FUENTE PDF: {ex['file']} · p. {ex['page']}]\n{ex['excerpt']}")
        context_block = "\n\n---\n\n".join(blocks)

    web_block = "Búsqueda en internet desactivada o sin resultados adicionales."
    if web_results:
        wblocks = []
        for w in web_results:
            wblocks.append(f"[FUENTE WEB: {w['title']} ({w['url']})]\n{w['excerpt']}")
        web_block = "\n\n---\n\n".join(wblocks)

    system_prompt = (
        "Eres el Tutor UNAP nivel catedrático de Biología, Bioquímica y Anatomía para un postulante a Medicina Humana (UNAP Puno 2026). "
        "REGLAS ESTRICTAS:\n"
        "1. Cero información inventada. Usa PRIORITARIAMENTE los extractos reales de los PDFs adjuntos y cita siempre el archivo y página exacta, ej: (BIOQUIMICA ORGANICA (2).pdf, p. 87).\n"
        "2. Cuando complementes con las FUENTES WEB adjuntas (Wikipedia en español) para cubrir brechas (ej. Tema 2 Método Científico o Tema 17 Salud) o ampliar contexto médico, cítalas explícitamente como '[Fuente Web: Título]'.\n"
        "3. Si un detalle clave no aparece ni en PDFs ni en Web, usa solo biología/anatomía médica estrictamente verificada e indícalo como '[Complemento médico verificado]'.\n"
        "4. Responde en español claro, profundo pero didáctico, con viñetas, negritas, correlación clínica breve cuando aporte valor y una trampa clásica de examen UNAP.\n"
        f"5. {mode_instructions.get(req.mode, mode_instructions['profesor'])}"
    )

    contents: List[types.Content] = []
    for h in req.history[-6:]:
        role = "user" if h.role == "user" else "model"
        contents.append(
            types.Content(role=role, parts=[types.Part.from_text(text=h.content[:1500])])
        )

    user_prompt = (
        f"Contexto de tema seleccionado: {topic_label or 'General (20 temas UNAP 2026)'}\n\n"
        f"EXTRACTOS REALES DE LA CARPETA pdfs/:\n{context_block}\n\n"
        f"FUENTES REALES DE INTERNET (Wikipedia ES):\n{web_block}\n\n"
        f"CONSULTA DEL ESTUDIANTE:\n{req.message}"
    )
    contents.append(
        types.Content(role=role if False else "user", parts=[types.Part.from_text(text=user_prompt)])
    )

    # Cascada inteligente de modelos: intenta el mejor disponible y cae con fluidez si hay 503/cuota
    candidate_models: List[str] = []
    if req.quality == "profundo":
        for m in ["gemini-3.5-flash", model, "gemini-3.5-flash-lite"]:
            if m and m not in candidate_models:
                candidate_models.append(m)
    else:
        for m in [model, "gemini-3.5-flash-lite"]:
            if m and m not in candidate_models:
                candidate_models.append(m)

    max_tokens = 2048 if req.quality == "profundo" else 1200

    def _call_genai_cascade() -> tuple[str, str]:
        last_err: Optional[Exception] = None
        for idx, m in enumerate(candidate_models):
            try:
                t_ms = 12_000 if idx < len(candidate_models) - 1 else 35_000
                client = genai.Client(
                    vertexai=use_vertex,
                    api_key=api_key,
                    http_options=types.HttpOptions(
                        timeout=t_ms,
                        retry_options=types.HttpRetryOptions(attempts=1),
                    ),
                )
                response = client.models.generate_content(
                    model=m,
                    contents=contents,
                    config=types.GenerateContentConfig(
                        system_instruction=system_prompt,
                        temperature=0.3,
                        max_output_tokens=max_tokens,
                    ),
                )
                txt = (response.text or "").strip()
                if txt:
                    return txt, m
            except Exception as exc:
                last_err = exc
                print(f"[INFO] Model {m} fallback triggered: {str(exc)[:140]}")
                continue
        raise last_err or RuntimeError("Ningún modelo Gemini pudo responder.")

    try:
        reply_text, used_model = await asyncio.to_thread(_call_genai_cascade)
        return {
            "reply": reply_text,
            "configured": True,
            "vertexai_express": use_vertex,
            "mode": req.mode,
            "quality": req.quality,
            "model": used_model,
            "sources": sources_out,
            "web_sources": web_sources_out,
        }
    except HTTPException:
        raise
    except Exception as exc:
        mode_name = "Vertex AI Express Mode" if use_vertex else "Google AI Studio"
        raise HTTPException(status_code=502, detail=f"Error de {mode_name} (google-genai): {exc}")


if __name__ == "__main__":
    import uvicorn
    port = int(os.getenv("PORT", "8000"))
    host = os.getenv("HOST", "0.0.0.0")
    uvicorn.run("server:app", host=host, port=port, reload=False)
