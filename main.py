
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
<!DOCTYPE html>
<html lang="ru">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>MaksAI 2.0</title>
<style>
*{box-sizing:border-box}
body{margin:0;background:#0b0b12;color:#f5f5fa;font-family:Arial,sans-serif}
.app{max-width:950px;margin:auto;padding:25px}
header{display:flex;align-items:center;gap:12px;border-bottom:1px solid #292938;padding-bottom:18px}
.logo{background:linear-gradient(135deg,#8157ff,#3820a8);padding:12px 16px;border-radius:14px;font-weight:bold}
h1{font-size:23px;margin:0}
.sub{color:#9999ad;font-size:13px;margin-top:5px}
.chat{height:65vh;min-height:350px;overflow-y:auto;padding:20px 0}
.msg{padding:14px 17px;border-radius:15px;margin:12px 0;max-width:85%;line-height:1.5;white-space:pre-wrap;overflow-wrap:anywhere}
.user{background:#33236b;margin-left:auto}
.bot{background:#191925;border:1px solid #292938}
.bottom{display:flex;gap:10px;position:sticky;bottom:0;background:#0b0b12;padding:12px 0}
textarea{flex:1;resize:none;min-height:55px;max-height:140px;background:#171722;color:white;border:1px solid #343448;border-radius:13px;padding:16px;font-size:15px;outline:none}
button,.attach{background:#7954f6;color:white;border:0;border-radius:13px;padding:0 20px;font-size:15px;cursor:pointer;display:flex;align-items:center;justify-content:center}
button:disabled{opacity:.5;cursor:default}
.attach{background:#252538;padding:0 16px;font-size:22px}
.file-list{color:#aaaabe;font-size:12px;min-height:18px;overflow-wrap:anywhere}
.status{color:#88889c;font-size:12px;margin-top:12px}
@media(max-width:600px){.app{padding:15px}.msg{max-width:95%}button{padding:0 12px}.attach{padding:0 12px}}
</style>
</head>
<body>
<div class="app">
<header>
<div class="logo">MA</div>
<div>
<h1>MaksAI 2.0</h1>
<div class="sub">Твой персональный искусственный интеллект</div>
</div>
</header>

<div id="chat" class="chat">
<div class="msg bot">Привет! Я MaksAI. Теперь ты можешь отправлять мне изображения и документы. Напиши сообщение или прикрепи файл!</div>
</div>

<div class="file-list" id="fileList"></div>

<div class="bottom">
<input id="fileInput" type="file" multiple hidden
accept=".jpg,.jpeg,.png,.webp,.pdf,.docx,.txt,.xlsx,.pptx">
<button class="attach" type="button" onclick="document.getElementById('fileInput').click()" title="Прикрепить файл">＋</button>
<textarea id="message" placeholder="Напиши сообщение MaksAI..." rows="1"></textarea>
<button id="send" onclick="sendMessage()">Отправить</button>
</div>

<div class="status" id="status">MaksAI 2.0 · Онлайн</div>
</div>

<script>
const chat = document.getElementById('chat');
const input = document.getElementById('message');
const send = document.getElementById('send');
const statusText = document.getElementById('status');
const fileInput = document.getElementById('fileInput');
const fileList = document.getElementById('fileList');

function addMessage(text, role) {
    const el = document.createElement('div');
    el.className = 'msg ' + role;
    el.textContent = text;
    chat.appendChild(el);
    chat.scrollTop = chat.scrollHeight;
}

fileInput.addEventListener('change', () => {
    const files = Array.from(fileInput.files);
    fileList.textContent = files.length
        ? 'Прикреплено: ' + files.map(f => f.name).join(', ')
        : '';
});

async function sendMessage() {
    const message = input.value.trim();
    const files = Array.from(fileInput.files);

    if (!message && files.length === 0) return;

    if (files.length > 5) {
        addMessage('Можно прикрепить не более 5 файлов за раз.', 'bot');
        return;
    }

    addMessage(
        (message || 'Проанализируй прикреплённые файлы.') +
        (files.length ? '\\nФайлы: ' + files.map(f => f.name).join(', ') : ''),
        'user'
    );

    input.value = '';
    fileInput.value = '';
    fileList.textContent = '';

    send.disabled = true;
    statusText.textContent = 'MaksAI анализирует сообщение и файлы...';

    try {
        const form = new FormData();
        form.append('message', message || 'Проанализируй прикреплённые файлы.');

        for (const file of files) {
            form.append('files', file);
        }

        const response = await fetch('/api/chat/upload', {
            method: 'POST',
            body: form
        });

        const data = await response.json();

        if (!response.ok) {
            throw new Error(data.detail || 'Ошибка сервера');
        }

        addMessage(data.reply, 'bot');

    } catch (error) {
        addMessage('Не удалось получить ответ: ' + error.message, 'bot');
    } finally {
        send.disabled = false;
        statusText.textContent = 'MaksAI 2.0 · Онлайн';
        input.focus();
    }
}

input.addEventListener('keydown', e => {
    if (e.key === 'Enter' && !e.shiftKey) {
        e.preventDefault();
        sendMessage();
    }
});
</script>
</body>
</html>
"""


class ChatRequest(BaseModel):
    message: str


def extract_document(filename, content):
    name = filename.lower()

    if name.endswith(".txt"):
        return content.decode("utf-8", errors="replace")

    if name.endswith(".pdf"):
        from pypdf import PdfReader
        reader = PdfReader(BytesIO(content))
        pages = reader.pages[:50]
        return "\n".join(
            page.extract_text() or "" for page in pages
        )

    if name.endswith(".docx"):
        from docx import Document
        doc = Document(BytesIO(content))
        parts = [p.text for p in doc.paragraphs]
        for table in doc.tables:
            for row in table.rows:
                parts.append(" | ".join(cell.text for cell in row.cells))
        return "\n".join(parts)

    if name.endswith(".xlsx"):
        from openpyxl import load_workbook
        workbook = load_workbook(
            BytesIO(content),
            read_only=True,
            data_only=True
        )
        parts = []
        for sheet in workbook.worksheets:
            parts.append("Лист: " + sheet.title)
            for row in sheet.iter_rows(values_only=True):
                values = [str(v) if v is not None else "" for v in row]
                parts.append(" | ".join(values))
        return "\n".join(parts)

    if name.endswith(".pptx"):
        from pptx import Presentation
        presentation = Presentation(BytesIO(content))
        parts = []
        for number, slide in enumerate(presentation.slides, start=1):
            parts.append(f"Слайд {number}:")
            for shape in slide.shapes:
                if hasattr(shape, "text") and shape.text:
                    parts.append(shape.text)
        return "\n".join(parts)

    raise HTTPException(
        status_code=400,
        detail=f"Формат файла не поддерживается: {filename}"
    )


async def ask_ai(message, images=None, documents=None):
    if not API_KEY:
        raise HTTPException(
            status_code=503,
            detail="Не задан AI_API_KEY в настройках Render."
        )

    documents = documents or []
    images = images or []

    full_text = message

    for filename, text in documents:
        full_text += (
            f"\n\nСодержимое файла {filename}:\n"
            f"{text[:MAX_DOCUMENT_TEXT]}"
        )

    if images:
        content = [
            {
                "type": "text",
                "text": full_text or "Опиши прикреплённые изображения."
            }
        ]

        for image_data, mime_type in images:
            encoded = base64.b64encode(image_data).decode("utf-8")
            content.append({
                "type": "image_url",
                "image_url": {
                    "url": f"data:{mime_type};base64,{encoded}"
                }
            })

        user_content = content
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
                    "Ты MaksAI — профессиональный, полезный и дружелюбный "
                    "ИИ-помощник. Отвечай на русском языке, если пользователь "
                    "не попросил другой язык. Внимательно анализируй "
                    "прикреплённые изображения и содержимое документов."
                )
            },
            {
                "role": "user",
                "content": user_content
            }
        ]
    }

    headers = {"Authorization": f"Bearer {API_KEY}"}

    try:
        async with httpx.AsyncClient(timeout=120) as client:
            response = await client.post(
                API_URL,
                json=payload,
                headers=headers
            )
            response.raise_for_status()
            result = response.json()

        return result["choices"][0]["message"]["content"]

    except httpx.HTTPStatusError as error:
        raise HTTPException(
            status_code=502,
            detail=f"Ошибка AI-провайдера: HTTP {error.response.status_code}"
        )
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(
            status_code=502,
            detail="Не удалось получить ответ от AI-провайдера."
        )


@app.get("/", response_class=HTMLResponse)
async def home():
    return PAGE


@app.get("/health")
async def health():
    return {"status": "ok", "app": "MaksAI 2.0"}


@app.post("/api/chat")
async def chat(data: ChatRequest):
    reply = await ask_ai(data.message)
    return {"reply": reply}


@app.post("/api/chat/upload")
async def chat_upload(
    message: str = Form(""),
    files: list[UploadFile] = File(default=[])
):
    if len(files) > MAX_FILES:
        raise HTTPException(
            status_code=400,
            detail="Можно отправить не более 5 файлов за раз."
        )

    images = []
    documents = []

    for file in files:
        filename = file.filename or "file"
        name = filename.lower()

        content = await file.read(MAX_FILE_SIZE + 1)

        if len(content) > MAX_FILE_SIZE:
            raise HTTPException(
                status_code=413,
                detail=f"Файл {filename} превышает лимит 10 МБ."
            )

        if name.endswith((".jpg", ".jpeg", ".png", ".webp")):
            if len(images) >= 3:
                raise HTTPException(
                    status_code=400,
                    detail="За один запрос можно отправить максимум 3 изображения."
                )

            mime_type = {
                ".jpg": "image/jpeg",
                ".jpeg": "image/jpeg",
                ".png": "image/png",
                ".webp": "image/webp"
            }

            extension = "." + name.rsplit(".", 1)[-1]
            images.append((content, mime_type[extension]))

        elif name.endswith((".pdf", ".docx", ".txt", ".xlsx", ".pptx")):
            extracted = extract_document(filename, content)
            documents.append((filename, extracted))

        else:
            raise HTTPException(
                status_code=400,
                detail=(
                    f"Формат {filename} пока не поддерживается. "
                    "Попробуй JPG, PNG, WEBP, PDF, DOCX, TXT, XLSX или PPTX."
                )
            )

    if not message.strip() and not images and not documents:
        raise HTTPException(
            status_code=400,
            detail="Напиши сообщение или прикрепи файл."
        )

    reply = await ask_ai(message, images, documents)
    return {"reply": reply}
