
import os
import httpx
from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse
from pydantic import BaseModel

app = FastAPI(title="MaksAI 2.0")

API_KEY = os.getenv("AI_API_KEY", "")
API_URL = os.getenv(
    "AI_API_URL",
    "https://api.openai.com/v1/chat/completions"
)
AI_MODEL = os.getenv("AI_MODEL", "gpt-4o-mini")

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
.msg{padding:14px 17px;border-radius:15px;margin:12px 0;max-width:85%;line-height:1.5;white-space:pre-wrap}
.user{background:#33236b;margin-left:auto}
.bot{background:#191925;border:1px solid #292938}
.bottom{display:flex;gap:10px;position:sticky;bottom:0;background:#0b0b12;padding:12px 0}
textarea{flex:1;resize:none;min-height:55px;max-height:140px;background:#171722;color:white;border:1px solid #343448;border-radius:13px;padding:16px;font-size:15px;outline:none}
button{background:#7954f6;color:white;border:0;border-radius:13px;padding:0 24px;font-size:15px;cursor:pointer}
button:disabled{opacity:.5}
.status{color:#88889c;font-size:12px;margin-top:12px}
@media(max-width:600px){.app{padding:15px}.msg{max-width:95%}button{padding:0 15px}}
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
<div class="msg bot">Привет! Я MaksAI. Добро пожаловать! Напиши мне сообщение, чтобы начать общение.</div>
</div>
<div class="bottom">
<textarea id="message" placeholder="Напиши сообщение MaksAI..." rows="1"></textarea>
<button id="send" onclick="sendMessage()">Отправить</button>
</div>
<div class="status" id="status">MaksAI 2.0 · Онлайн-интерфейс</div>
</div>
<script>
const chat=document.getElementById('chat');
const input=document.getElementById('message');
const send=document.getElementById('send');
const statusText=document.getElementById('status');

function addMessage(text,role){
 const el=document.createElement('div');
 el.className='msg '+role;
 el.textContent=text;
 chat.appendChild(el);
 chat.scrollTop=chat.scrollHeight;
}

async function sendMessage(){
 const message=input.value.trim();
 if(!message)return;
 addMessage(message,'user');
 input.value='';
 send.disabled=true;
 statusText.textContent='MaksAI думает...';
 try{
  const response=await fetch('/api/chat',{
   method:'POST',
   headers:{'Content-Type':'application/json'},
   body:JSON.stringify({message})
  });
  const data=await response.json();
  if(!response.ok)throw new Error(data.detail||'Ошибка сервера');
  addMessage(data.reply,'bot');
 }catch(error){
  addMessage('Не удалось получить ответ: '+error.message,'bot');
 }finally{
  send.disabled=false;
  statusText.textContent='MaksAI 2.0';
  input.focus();
 }
}
input.addEventListener('keydown',e=>{
 if(e.key==='Enter'&&!e.shiftKey){e.preventDefault();sendMessage();}
});
</script>
</body>
</html>
"""


class ChatRequest(BaseModel):
    message: str


@app.get("/", response_class=HTMLResponse)
async def home():
    return PAGE


@app.get("/health")
async def health():
    return {"status": "ok", "app": "MaksAI 2.0"}


@app.post("/api/chat")
async def chat(data: ChatRequest):
    if not API_KEY:
        raise HTTPException(
            status_code=503,
            detail="AI пока не подключён. Нужно добавить AI_API_KEY в настройках Render."
        )

    payload = {
        "model": AI_MODEL,
        "messages": [
            {
                "role": "system",
                "content": "Ты MaksAI — профессиональный, полезный и дружелюбный ИИ-помощник. Отвечай на русском языке, если пользователь не попросил другой язык."
            },
            {"role": "user", "content": data.message}
        ]
    }

    headers = {"Authorization": f"Bearer {API_KEY}"}

    try:
        async with httpx.AsyncClient(timeout=90) as client:
            response = await client.post(
                API_URL,
                json=payload,
                headers=headers
            )
            response.raise_for_status()
            result = response.json()

        reply = result["choices"][0]["message"]["content"]
        return {"reply": reply}

    except httpx.HTTPStatusError as error:
        raise HTTPException(
            status_code=502,
            detail=f"Ошибка AI-провайдера: HTTP {error.response.status_code}"
        )
    except Exception:
        raise HTTPException(
            status_code=502,
            detail="Не удалось получить ответ от AI-провайдера."
        )
