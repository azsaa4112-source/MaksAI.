
import os
import base64
from io import BytesIO

import httpx
from fastapi import FastAPI, HTTPException, UploadFile, File, Form
from fastapi.responses import HTMLResponse
from pydantic import BaseModel

app = FastAPI(title="MaksAI 2.0")

# AI SETTINGS
API_KEY = os.getenv("AI_API_KEY", "")
API_URL = os.getenv(
    "AI_API_URL",
    "https://api.groq.com/openai/v1/chat/completions"
)
AI_MODEL = os.getenv("AI_MODEL", "openai/gpt-oss-20b")
AI_VISION_MODEL = os.getenv(
    "AI_VISION_MODEL",
    "qwen/qwen3.8-27b"
)

MAX_FILE_SIZE = 10 * 1024 * 1024
MAX_FILES = 5
MAX_DOCUMENT_TEXT = 60000


# WEBSITE
PAGE = r"""
<!DOCTYPE html>
<html lang="ru">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>MaksAI — Твой интеллект</title>

<style>
* {
    box-sizing: border-box;
    margin: 0;
    padding: 0;
}

:root {
    --bg: #080914;
    --panel: #101222;
    --border: rgba(255,255,255,.09);
    --purple: #9565ff;
    --blue: #477dff;
    --text: #f5f5ff;
    --muted: #9295ad;
}

body {
    min-height: 100vh;
    background:
        radial-gradient(ellipse at 15% 0%, #211344 0%, transparent 40%),
        radial-gradient(ellipse at 90% 80%, #101d45 0%, transparent 40%),
        var(--bg);
    color: var(--text);
    font-family: Inter, Arial, sans-serif;
}

.app {
    display: flex;
    min-height: 100vh;
}

.sidebar {
    width: 270px;
    background: rgba(9,11,25,.88);
    border-right: 1px solid var(--border);
    padding: 25px 18px;
    display: flex;
    flex-direction: column;
}

.logo {
    display: flex;
    align-items: center;
    gap: 12px;
    margin-bottom: 42px;
}

.logo-icon {
    width: 43px;
    height: 43px;
    border-radius: 14px;
    display: grid;
    place-items: center;
    font-size: 23px;
    font-weight: 900;
    background: linear-gradient(135deg,var(--purple),var(--blue));
    box-shadow: 0 0 25px #8055ff66;
}

.logo h2 {
    font-size: 22px;
    letter-spacing: -.7px;
}

.logo span {
    color: #a68aff;
}

.new-chat {
    border: 1px solid #9165ff66;
    background: linear-gradient(110deg,#8c50ff22,#477dff22);
    color: white;
    padding: 14px;
    border-radius: 12px;
    font-size: 14px;
    cursor: pointer;
    margin-bottom: 28px;
}

.new-chat:hover {
    background: #865cff33;
}

.side-label {
    color: var(--muted);
    font-size: 11px;
    letter-spacing: 1.5px;
    margin-bottom: 14px;
}

.side-info {
    color: #a6a8bd;
    font-size: 13px;
    line-height: 1.7;
}

.sidebar-bottom {
    margin-top: auto;
    border-top: 1px solid var(--border);
    padding-top: 18px;
    color: var(--muted);
    font-size: 12px;
}

.status {
    display: inline-block;
    width: 8px;
    height: 8px;
    background: #49e5a1;
    border-radius: 50%;
    margin-right: 7px;
    box-shadow: 0 0 10px #49e5a1;
}

.main {
    flex: 1;
    min-width: 0;
    display: flex;
    flex-direction: column;
    min-height: 100vh;
}

.topbar {
    height: 76px;
    padding: 0 35px;
    display: flex;
    align-items: center;
    justify-content: space-between;
    border-bottom: 1px solid var(--border);
    background: rgba(10,12,27,.45);
}

.topbar-title {
    font-weight: 600;
    font-size: 14px;
}

.topbar-right {
    color: var(--muted);
    font-size: 12px;
}

.content {
    width: 100%;
    max-width: 950px;
    margin: auto;
    padding: 50px 25px 25px;
    flex: 1;
    display: flex;
    flex-direction: column;
}

.hero {
    text-align: center;
    margin: 35px 0 45px;
}

.hero-badge {
    display: inline-block;
    padding: 8px 15px;
    border-radius: 30px;
    border: 1px solid #986dff55;
    background: #8251ff17;
    color: #c4aaff;
    font-size: 12px;
    margin-bottom: 24px;
}

.hero h1 {
    font-size: clamp(35px,6vw,61px);
    line-height: 1.1;
    letter-spacing: -2px;
    margin-bottom: 18px;
}

.gradient {
    background: linear-gradient(100deg,#b38aff,#6b91ff,#55d9ff);
    -webkit-background-clip: text;
    background-clip: text;
    color: transparent;
}

.hero p {
    color: var(--muted);
    font-size: 15px;
    line-height: 1.7;
}

.features {
    display: grid;
    grid-template-columns: repeat(4,1fr);
    gap: 12px;
    margin-bottom: 35px;
}

.feature {
    padding: 17px 12px;
    background: rgba(255,255,255,.035);
    border: 1px solid var(--border);
    border-radius: 14px;
    text-align: center;
}

.feature-icon {
    font-size: 22px;
    margin-bottom: 9px;
}

.feature h3 {
    font-size: 12px;
    margin-bottom: 5px;
}

.feature p {
    color: var(--muted);
    font-size: 10px;
}

.messages {
    display: flex;
    flex-direction: column;
    gap: 17px;
    margin-bottom: 25px;
}

.message {
    max-width: 85%;
    padding: 15px 18px;
    border-radius: 17px;
    font-size: 14px;
    line-height: 1.7;
    white-space: pre-wrap;
    overflow-wrap: anywhere;
}

.message.user {
    align-self: flex-end;
    background: linear-gradient(120deg,#7446dc,#4168d9);
    border-bottom-right-radius: 5px;
}

.message.ai {
    align-self: flex-start;
    background: #171a2d;
    border: 1px solid var(--border);
    border-bottom-left-radius: 5px;
}

.message.error {
    border-color: #ff656566;
    color: #ffaaaa;
}

.composer {
    margin-top: auto;
    border: 1px solid #8e69ff66;
    background: rgba(17,19,39,.94);
    border-radius: 19px;
    padding: 14px;
    box-shadow: 0 0 35px #7652ff13;
}

.composer textarea {
    width: 100%;
    min-height: 65px;
    max-height: 180px;
    resize: vertical;
    border: none;
    outline: none;
    background: transparent;
    color: white;
    font: inherit;
    font-size: 14px;
    padding: 5px;
}

.composer textarea::placeholder {
    color: #777b98;
}

.composer-bottom {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 10px;
}

.tools {
    display: flex;
    align-items: center;
    gap: 9px;
}

.attach {
    background: #252943;
    color: #c6b7ff;
    border: 1px solid var(--border);
    padding: 10px 13px;
    border-radius: 10px;
    cursor: pointer;
    font-size: 12px;
}

.send {
    background: linear-gradient(110deg,#9259ff,#4d7bff);
    color: white;
    border: none;
    border-radius: 11px;
    padding: 12px 23px;
    font-weight: 700;
    cursor: pointer;
}

.send:disabled {
    opacity: .5;
    cursor: wait;
}

.clear {
    background: transparent;
    border: 1px solid var(--border);
    color: var(--muted);
    padding: 10px 13px;
    border-radius: 10px;
    cursor: pointer;
    font-size: 12px;
}

.file-info {
    color: #bdaaff;
    font-size: 11px;
    margin: 8px 4px;
    overflow-wrap: anywhere;
}

.footer {
    text-align: center;
    padding: 18px;
    color: #777b91;
    font-size: 11px;
}

.mobile-logo {
    display: none;
}

@media(max-width:850px) {
    .sidebar {
        display: none;
    }

    .features {
        grid-template-columns: repeat(2,1fr);
    }

    .topbar {
        padding: 0 18px;
    }

    .mobile-logo {
        display: block;
        font-weight: 800;
    }

    .content {
        padding: 25px 15px;
    }

    .hero {
        margin: 35px 0;
    }
}

@media(max-width:480px) {
    .hero h1 {
        letter-spacing: -1px;
    }

    .message {
        max-width: 95%;
    }

    .clear {
        display: none;
    }

    .send {
        padding: 12px 17px;
    }
}
</style>
</head>

<body>
<div class="app">

<aside class="sidebar">
    <div class="logo">
        <div class="logo-icon">M</div>
        <h2>Maks<span>AI</span></h2>
    </div>

    <button class="new-chat" onclick="clearChat()">
        + Новый диалог
    </button>

    <div class="side-label">ВОЗМОЖНОСТИ</div>
    <div class="side-info">
        ✦ Умный AI-чат<br>
        ✦ Анализ изображений<br>
        ✦ Работа с документами<br>
        ✦ Помощь с программированием<br>
        ✦ Генерация идей и текстов
    </div>

    <div class="sidebar-bottom">
        <span class="status"></span>
        MaksAI доступен
        <br><br>
        Версия 2.0
    </div>
</aside>

<main class="main">

<header class="topbar">
    <div class="mobile-logo">✦ MaksAI</div>
    <div class="topbar-title">Умный AI-помощник</div>
    <div class="topbar-right">PREMIUM NEON</div>
</header>

<section class="content">

<div class="hero" id="hero">
    <div class="hero-badge">✦ НОВОЕ ПОКОЛЕНИЕ ИИ</div>
    <h1>Твой интеллект.<br>
        <span class="gradient">Без границ.</span>
    </h1>
    <p>
        Задавай вопросы, изучай новое, анализируй файлы
        и создавай идеи вместе с MaksAI.
    </p>
</div>

<div class="features" id="features">
    <div class="feature">
        <div class="feature-icon">🧠</div>
        <h3>Умный чат</h3>
        <p>Ответы на вопросы</p>
    </div>
    <div class="feature">
        <div class="feature-icon">📄</div>
        <h3>Документы</h3>
        <p>Анализ файлов</p>
    </div>
    <div class="feature">
        <div class="feature-icon">🖼️</div>
        <h3>Изображения</h3>
        <p>Анализ картинок</p>
    </div>
    <div class="feature">
        <div class="feature-icon">⚡</div>
        <h3>Идеи</h3>
        <p>Помощь в работе</p>
    </div>
</div>

<div class="messages" id="messages"></div>

<div class="composer">
    <textarea id="message"
        placeholder="Напиши свой вопрос MaksAI..."
        onkeydown="handleKey(event)"></textarea>

    <div class="file-info" id="fileInfo"></div>

    <div class="composer-bottom">
        <div class="tools">
            <label class="attach">
                + Файл
                <input id="files" type="file" multiple
                accept=".jpg,.jpeg,.png,.webp,.pdf,.docx,.txt,.xlsx,.pptx"
                hidden onchange="showFiles()">
            </label>
            <button class="clear" onclick="clearChat()">
                Очистить
            </button>
        </div>

        <button class="send" id="send" onclick="sendMessage()">
            Отправить ↑
        </button>
    </div>
</div>

<div class="footer">
    MaksAI 2.0 · Технологии искусственного интеллекта
</div>

</section>
</main>
</div>

<script>
const messagesBox = document.getElementById("messages");
const messageInput = document.getElementById("message");
const fileInput = document.getElementById("files");
const sendButton = document.getElementById("send");
const fileInfo = document.getElementById("fileInfo");

let history = [];

try {
    history = JSON.parse(localStorage.getItem("maksai_history") || "[]");
} catch {
    history = [];
}

function saveHistory() {
    localStorage.setItem("maksai_history", JSON.stringify(history));
}

function addMessage(role, text, save = true) {
    const item = document.createElement("div");
    item.className = "message " + role;
    item.textContent = text;
    messagesBox.appendChild(item);
    messagesBox.scrollIntoView({behavior: "smooth", block: "end"});

    if (save) {
        history.push({role, text});
        saveHistory();
    }
}

function renderHistory() {
    history.forEach(item => {
        addMessage(item.role, item.text, false);
    });
}

function clearChat() {
    history = [];
    saveHistory();
    messagesBox.innerHTML = "";
    document.getElementById("hero").style.display = "";
    document.getElementById("features").style.display = "";
}

function showFiles() {
    const names = Array.from(fileInput.files).map(f => f.name);
    fileInfo.textContent = names.length
        ? "Прикреплено: " + names.join(", ")
        : "";
}

function handleKey(event) {
    if (event.key === "Enter" && !event.shiftKey) {
        event.preventDefault();
        sendMessage();
    }
}

async function sendMessage() {
    const text = messageInput.value.trim();
    const files = Array.from(fileInput.files);

    if (!text && files.length === 0) return;

    if (files.length > 5) {
        addMessage("error", "Можно прикрепить максимум 5 файлов.");
        return;
    }

    document.getElementById("hero").style.display = "none";
    document.getElementById("features").style.display = "none";

    if (text) addMessage("user", text);
    if (files.length) {
        addMessage("user", "📎 Файлы: " + files.map(f => f.name).join(", "));
    }

    messageInput.value = "";
    fileInput.value = "";
    fileInfo.textContent = "";

    sendButton.disabled = true;
    sendButton.textContent = "Думаю...";

    const loading = document.createElement("div");
    loading.className = "message ai";
    loading.textContent = "MaksAI готовит ответ...";
    messagesBox.appendChild(loading);

    try {
        const form = new FormData();
        form.append("message", text);

        files.forEach(file => {
            form.append("files", file);
        });

        const response = await fetch("/api/chat/upload", {
            method: "POST",
            body: form
        });

        const data = await response.json();

        loading.remove();

        if (!response.ok) {
            throw new Error(data.detail || "Ошибка сервера");
        }

        addMessage("ai", data.reply || "Не удалось получить ответ.");

    } catch (error) {
        loading.remove();
        addMessage("error", "Ошибка: " + error.message);
    } finally {
        sendButton.disabled = false;
        sendButton.textContent = "Отправить ↑";
        messageInput.focus();
    }
}

renderHistory();
</script>
</body>
</html>
"""


# CHAT DATA
class ChatRequest(BaseModel):
    message: str


# DOCUMENT READER
def extract_document(filename, content):
    name = filename.lower()

    try:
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
            wb = load_workbook(
                BytesIO(content),
                read_only=True,
                data_only=True
            )
            result = []
            for sheet in wb.worksheets:
                result.append("Лист: " + sheet.title)
                for row in sheet.iter_rows(values_only=True):
                    result.append(
                        " | ".join(
                            str(v) if v is not None else ""
                            for v in row
                        )
                    )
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

    except Exception:
        raise HTTPException(
            status_code=400,
            detail=f"Не удалось прочитать файл {filename}"
        )

    raise HTTPException(
        status_code=400,
        detail="Неподдерживаемый формат файла"
    )


# AI ENGINE
async def ask_ai(message, images=None, documents=None):
    if not API_KEY:
        raise HTTPException(
            status_code=503,
            detail="Не задан AI_API_KEY в настройках Render"
        )

    images = images or []
    documents = documents or []

    full_text = message.strip()

    for filename, content in documents:
        full_text += (
            f"\n\nСодержимое файла {filename}:\n"
            f"{content[:MAX_DOCUMENT_TEXT]}"
        )

    if not full_text and images:
        full_text = "Проанализируй прикреплённые изображения."

    if images:
        user_content = [
            {"type": "text", "text": full_text}
        ]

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
                    "Ты MaksAI — профессиональный, умный и дружелюбный "
                    "ИИ-помощник. Отвечай на русском языке, если пользователь "
                    "не попросил другой язык. Давай понятные, полезные и "
                    "структурированные ответы. Если не знаешь ответ, "
                    "честно сообщи об этом."
                )
            },
            {
                "role": "user",
                "content": user_content
            }
        ],
        "temperature": 0.7,
        "max_tokens": 2048
    }

    try:
        async with httpx.AsyncClient(timeout=120) as client:
            response = await client.post(
                API_URL,
                json=payload,
                headers={
                    "Authorization": f"Bearer {API_KEY}",
                    "Content-Type": "application/json"
                }
            )

            response.raise_for_status()
            result = response.json()

        return result["choices"][0]["message"]["content"]

    except httpx.HTTPStatusError as error:
        status = error.response.status_code

        if status == 401:
            detail = "Неверный API-ключ AI_API_KEY."
        elif status == 429:
            detail = "Превышен лимит запросов AI-провайдера."
        elif status == 400:
            detail = "AI-провайдер отклонил запрос. Проверь модель и формат."
        else:
            detail = f"Ошибка AI-провайдера: HTTP {status}."

        raise HTTPException(status_code=502, detail=detail)

    except HTTPException:
        raise

    except Exception:
        raise HTTPException(
            status_code=502,
            detail="Не удалось подключиться к AI-провайдеру."
        )


# WEBSITE PAGE
@app.get("/", response_class=HTMLResponse)
async def home():
    return PAGE


# HEALTH CHECK
@app.get("/health")
async def health():
    return {
        "status": "ok",
        "app": "MaksAI 2.0"
    }


# TEXT CHAT
@app.post("/api/chat")
async def chat(data: ChatRequest):
    reply = await ask_ai(data.message)
    return {"reply": reply}


# CHAT WITH FILES
@app.post("/api/chat/upload")
async def chat_upload(
    message: str = Form(""),
    files: list[UploadFile] = File(default=[])
):
    if len(files) > MAX_FILES:
        raise HTTPException(
            status_code=400,
            detail="Можно прикрепить максимум 5 файлов."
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
                detail=f"Файл {filename} слишком большой. Лимит 10 МБ."
            )

        if name.endswith((".jpg", ".jpeg", ".png", ".webp")):
            if len(images) >= 3:
                raise HTTPException(
                    status_code=400,
                    detail="Можно прикрепить максимум 3 изображения."
                )

            extension = name.rsplit(".", 1)[-1]
            mime_types = {
                "jpg": "image/jpeg",
                "jpeg": "image/jpeg",
                "png": "image/png",
                "webp": "image/webp"
            }

            images.append((content, mime_types[extension]))

        elif name.endswith((".pdf", ".docx", ".txt", ".xlsx", ".pptx")):
            document_text = extract_document(filename, content)
            documents.append((filename, document_text))

        else:
            raise HTTPException(
                status_code=400,
                detail=f"Формат файла {filename} не поддерживается."
            )

    if not message.strip() and not images and not documents:
        raise HTTPException(
            status_code=400,
            detail="Напиши сообщение или прикрепи файл."
        )

    reply = await ask_ai(message, images, documents)

    return {"reply": reply}
