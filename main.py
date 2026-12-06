
import os
import base64
from io import BytesIO

import httpx
from fastapi import FastAPI, HTTPException, UploadFile, File, Form
from fastapi.responses import HTMLResponse
from pydantic import BaseModel

app = FastAPI(title="MaksAI 2.0")

API_KEY = os.getenv("AI_API_KEY", "")
API_URL = os.getenv(
    "AI_API_URL",
    "https://api.groq.com/openai/v1/chat/completions"
)
AI_MODEL = os.getenv("AI_MODEL", "openai/gpt-oss-20b")
AI_VISION_MODEL = os.getenv("AI_VISION_MODEL", "qwen/qwen3.8-27b")

MAX_FILE_SIZE = 10 * 1024 * 1024
MAX_FILES = 5
MAX_DOCUMENT_TEXT = 60000


PAGE = """

class ChatRequest(BaseModel):
    message: str


def extract_document(filename, content):
    name = filename.lower()

    if name.endswith(".txt"):
        return content.decode("utf-8", errors="replace")

    if name.endswith(".pdf"):
        from pypdf import PdfReader
        reader = PdfReader(BytesIO(content))
        return "\n".join(
            page.extract_text() or ""
            for page in reader.pages[:50]
        )

    if name.endswith(".docx"):
        from docx import Document
        doc = Document(BytesIO(content))
        return "\n".join(p.text for p in doc.paragraphs)

    if name.endswith(".xlsx"):
        from openpyxl import load_workbook
        wb = load_workbook(BytesIO(content), read_only=True, data_only=True)
        result = []
        for sheet in wb.worksheets:
            result.append("Лист: " + sheet.title)
            for row in sheet.iter_rows(values_only=True):
                result.append(" | ".join(
                    str(v) if v is not None else "" for v in row
                ))
        return "\n".join(result)

    if name.endswith(".pptx"):
        from pptx import Presentation
        prs = Presentation(BytesIO(content))
        result = []
        for slide in prs.slides:
            for shape in slide.shapes:
                if hasattr(shape, "text") and shape.text:
                    result.append(shape.text)
        return "\n".join(result)

    raise HTTPException(400, detail="Неподдерживаемый формат файла")


async def ask_ai(message, images=None, documents=None):
    if not API_KEY:
        raise HTTPException(503, detail="Не задан AI_API_KEY в Render")

    images = images or []
    documents = documents or []

    full_text = message

    for filename, content in documents:
        full_text += f"\n\nФайл {filename}:\n{content[:MAX_DOCUMENT_TEXT]}"

    if images:
        user_content = [{
            "type": "text",
            "text": full_text or "Опиши изображения."
        }]

        for image_data, mime_type in images:
            encoded = base64.b64encode(image_data).decode("utf-8")
            user_content.append({
                "type": "image_url",
                "image_url": {
                    "url": f"data:{mime_type};base64,{encoded}"
                }
            })

        model = AI_VISION_MODEL
    else:
        user_content = full_text
        model = AI_MODEL

    payload = {
        "model": model,
        "messages": [
            {
                "role": "system",
                "content": (
                    "Ты MaksAI — профессиональный и дружелюбный "
                    "ИИ-помощник. Отвечай на русском языке."
                )
            },
            {"role": "user", "content": user_content}
        ]
    }

    try:
        async with httpx.AsyncClient(timeout=120) as client:
            response = await client.post(
                API_URL,
                json=payload,
                headers={"Authorization": f"Bearer {API_KEY}"}
            )
            response.raise_for_status()
            result = response.json()

        return result["choices"][0]["message"]["content"]

    except httpx.HTTPStatusError as error:
        raise HTTPException(
            502,
            detail=f"Ошибка AI-провайдера: HTTP {error.response.status_code}"
        )
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(502, detail="Ошибка подключения к AI")


@app.get("/", response_class=HTMLResponse)
async def home():
    return PAGE


@app.get("/health")
async def health():
    return {"status": "ok", "app": "MaksAI 2.0"}


@app.post("/api/chat")
async def chat(data: ChatRequest):
    return {"reply": await ask_ai(data.message)}


@app.post("/api/chat/upload")
async def chat_upload(
    message: str = Form(""),
    files: list[UploadFile] = File(default=[])
):
    if len(files) > MAX_FILES:
        raise HTTPException(400, detail="Максимум 5 файлов")

    images = []
    documents = []

    for file in files:
        filename = file.filename or "file"
        name = filename.lower()
        content = await file.read(MAX_FILE_SIZE + 1)

        if len(content) > MAX_FILE_SIZE:
            raise HTTPException(413, detail=f"Файл {filename} слишком большой")

        if name.endswith((".jpg", ".jpeg", ".png", ".webp")):
            if len(images) >= 3:
                raise HTTPException(400, detail="Максимум 3 изображения")

            extension = name.rsplit(".", 1)[-1]
            mime = {
                "jpg": "image/jpeg",
                "jpeg": "image/jpeg",
                "png": "image/png",
                "webp": "image/webp"
            }
            images.append((content, mime[extension]))

        elif name.endswith((".pdf", ".docx", ".txt", ".xlsx", ".pptx")):
            documents.append((
                filename,
                extract_document(filename, content)
            ))

        else:
            raise HTTPException(
                400,
                detail=f"Формат {filename} пока не поддерживается"
            )

    if not message.strip() and not images and not documents:
        raise HTTPException(400, detail="Напиши сообщение или прикрепи файл")

    reply = await ask_ai(message, images, documents)
    return {"reply": reply}
