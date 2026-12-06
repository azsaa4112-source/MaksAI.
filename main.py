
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
<title>MaksAI — AI без границ</title>
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800;900&display=swap');

:root {
 --bg:#080914;
 --panel:#101222;
 --panel2:#15182c;
 --border:rgba(255,255,255,.09);
 --purple:#8965ff;
 --blue:#4c9dff;
 --pink:#e46bff;
 --text:#f7f6ff;
 --muted:#9295b2;
}
*{box-sizing:border-box}
body{
 margin:0;background:var(--bg);color:var(--text);
 font-family:Inter,Arial,sans-serif;min-height:100vh;
 overflow-x:hidden;
}
body:before{
 content:"";position:fixed;inset:0;pointer-events:none;z-index:-1;
 background:
 radial-gradient(ellipse at 60% 0%,rgba(108,65,255,.20),transparent 40%),
 radial-gradient(ellipse at 95% 55%,rgba(30,130,255,.10),transparent 35%),
 radial-gradient(ellipse at 5% 90%,rgba(207,70,255,.10),transparent 35%);
}
button{font-family:inherit}
.layout{display:flex;min-height:100vh}
.sidebar{
 width:255px;flex-shrink:0;background:rgba(12,14,29,.92);
 border-right:1px solid var(--border);padding:24px 17px;
 display:flex;flex-direction:column;gap:25px;
}
.brand{display:flex;align-items:center;gap:12px;padding:2px 5px}
.logo{
 width:43px;height:43px;border-radius:14px;
 background:linear-gradient(135deg,#a16bff,#5540e8 55%,#35a4ff);
 display:grid;place-items:center;font-size:23px;font-weight:900;
 box-shadow:0 0 28px rgba(137,101,255,.35);
}
.brand-name{font-size:21px;font-weight:900;letter-spacing:-.7px}
.brand-name span{
 background:linear-gradient(90deg,#ad8aff,#5dbaff);
 -webkit-background-clip:text;color:transparent;
}
.brand-sub{font-size:9px;color:#8588a8;letter-spacing:2px;margin-top:3px}
.new-chat{
 border:1px solid rgba(151,119,255,.35);
 background:linear-gradient(110deg,rgba(126,82,255,.22),rgba(67,139,255,.10));
 color:white;border-radius:13px;padding:14px;text-align:left;
 font-size:13px;font-weight:700;cursor:pointer;transition:.2s;
}
.new-chat:hover{border-color:#a78bff;transform:translateY(-2px)}
.side-label{font-size:10px;color:#737794;letter-spacing:1.6px;font-weight:800;padding:0 9px}
.nav-item{
 padding:12px 11px;border-radius:11px;color:#a6a8c1;
 font-size:13px;display:flex;gap:12px;align-items:center;
 cursor:pointer;transition:.2s;
}
.nav-item:hover,.nav-item.active{background:#1b1b35;color:#fff}
.nav-icon{font-size:17px;width:20px;text-align:center}
.sidebar-bottom{margin-top:auto}
.pro-card{
 padding:15px;border-radius:15px;
 background:linear-gradient(145deg,rgba(122,82,255,.19),rgba(41,125,255,.08));
 border:1px solid rgba(145,119,255,.2);
}
.pro-card strong{font-size:13px}
.pro-card p{font-size:11px;line-height:1.6;color:#aaa9c3;margin:8px 0 0}
.main{flex:1;min-width:0;padding:24px 5%;max-width:1600px;margin:0 auto;width:100%}
.topbar{display:flex;align-items:center;justify-content:space-between;margin-bottom:45px}
.online{display:flex;align-items:center;gap:8px;color:#a9acc6;font-size:12px}
.dot{width:8px;height:8px;background:#48e6a3;border-radius:50%;box-shadow:0 0 12px #48e6a3}
.top-actions{display:flex;align-items:center;gap:12px}
.top-pill{border:1px solid var(--border);border-radius:20px;padding:9px 14px;color:#b9bbd0;font-size:11px}
.avatar{width:35px;height:35px;border-radius:12px;background:linear-gradient(135deg,#805cff,#39a8ff);display:grid;place-items:center;font-weight:800}
.hero{text-align:center;max-width:800px;margin:30px auto 36px}
.hero-badge{
 display:inline-flex;align-items:center;gap:8px;padding:8px 13px;
 border:1px solid rgba(151,124,255,.28);border-radius:30px;
 color:#c6b7ff;background:rgba(117,81,255,.09);font-size:11px;
}
.hero h1{font-size:clamp(35px,5vw,62px);line-height:1.12;letter-spacing:-2.8px;margin:23px 0 14px;font-weight:900}
.gradient{
 background:linear-gradient(95deg,#a98aff,#69aaff 52%,#e58bff);
 -webkit-background-clip:text;color:transparent;
}
.hero p{color:#999cb9;font-size:14px;line-height:1.8;max-width:540px;margin:auto}
.cards{
 display:grid;grid-template-columns:repeat(4,minmax(0,1fr));
 gap:13px;max-width:950px;margin:35px auto 28px;
}
.feature{
 padding:19px 16px;border:1px solid var(--border);
 background:linear-gradient(145deg,rgba(26,28,52,.9),rgba(15,17,32,.8));
 border-radius:17px;transition:.25s;cursor:pointer;min-height:125px;
}
.feature:hover{transform:translateY(-4px);border-color:rgba(157,126,255,.5);box-shadow:0 10px 35px rgba(105,75,255,.10)}
.feature-icon{
 width:38px;height:38px;border-radius:12px;display:grid;place-items:center;
 font-size:19px;margin-bottom:13px;
}
.fi1{background:rgba(139,99,255,.18);color:#b69aff}
.fi2{background:rgba(53,163,255,.16);color:#75c5ff}
.fi3{background:rgba(235,102,255,.15);color:#f2a0ff}
.fi4{background:rgba(60,225,171,.13);color:#73eac0}
.feature strong{font-size:12px;display:block}
.feature small{font-size:10px;color:#888ba8;display:block;margin-top:6px}
.chat-wrap{max-width:950px;margin:0 auto}
.chat{
 display:none;max-height:48vh;min-height:120px;overflow-y:auto;
 padding:12px 5px 20px;scroll-behavior:smooth;
}
.msg{
 padding:15px 18px;border-radius:16px;margin:12px 0;
 max-width:85%;line-height:1.7;font-size:13px;
 white-space:pre-wrap;overflow-wrap:anywhere;
}
.user{
 background:linear-gradient(120deg,#6848d6,#4058bc);
 margin-left:auto;border:1px solid rgba(255,255,255,.12);
}
.bot{background:#171a2d;border:1px solid var(--border)}
.composer{
 border:1px solid rgba(148,123,255,.28);border-radius:20px;
 padding:15px;background:rgba(19,21,39,.94);
 box-shadow:0 0 40px rgba(92,70,200,.10);
 transition:.2s;
}
.composer:focus-within{border-color:rgba(153,119,255,.7);box-shadow:0 0 35px rgba(115,82,255,.15)}
.file-list{font-size:11px;color:#b9a8ff;padding:0 5px 9px;overflow-wrap:anywhere}
.input-row{display:flex;align-items:flex-end;gap:12px}
textarea{
 flex:1;resize:none;min-height:48px;max-height:150px;
 background:transparent;border:0;outline:0;color:white;
 font:13px Inter,Arial;padding:13px 7px;
}
textarea::placeholder{color:#777b9c}
.attach{
 width:43px;height:43px;border:1px solid var(--border);
 border-radius:13px;background:#20233c;color:#c5b5ff;
 font-size:22px;cursor:pointer;flex-shrink:0;
}
.attach:hover{background:#302956}
.send{
 height:43px;padding:0 21px;border:0;border-radius:13px;
 color:white;font-size:12px;font-weight:800;cursor:pointer;
 background:linear-gradient(110deg,#8a5cff,#526eff);
 box-shadow:0 5px 20px rgba(117,84,255,.28);transition:.2s;
}
.send:hover{transform:translateY(-2px);filter:brightness(1.13)}
.send:disabled{opacity:.5;cursor:default;transform:none}
.composer-footer{display:flex;justify-content:space-between;align-items:center;margin-top:10px;padding:0 5px}
.hint{font-size:10px;color:#777b98}
.status{font-size:10px;color:#8e91ae}
.suggestions{display:flex;justify-content:center;flex-wrap:wrap;gap:9px;margin:18px auto 0}
.suggestion{
 background:#15172a;border:1px solid var(--border);color:#aeb0ca;
 padding:9px 13px;border-radius:20px;font-size:10px;cursor:pointer;
}
.suggestion:hover{border-color:#9271ff;color:white}
.footer{text-align:center;color:#555a78;font-size:10px;margin:35px 0 20px}
.mobile-brand{display:none}
@media(max-width:900px){
 .sidebar{width:215px}.main{padding:22px 3%}.cards{grid-template-columns:repeat(2,1fr)}
}
@media(max-width:650px){
 .sidebar{display:none}.main{padding:17px 14px}
 .topbar{margin-bottom:28px}.hero{margin:18px auto 25px}
 .hero h1{letter-spacing:-1.6px}
 .cards{gap:9px;margin:25px auto 20px}
 .feature{padding:14px;min-height:112px}
 .msg{max-width:96%}.top-pill{display:none}
 .mobile-brand{display:flex;align-items:center;gap:9px;font-weight:800}
 .mobile-brand .logo{width:34px;height:34px;font-size:18px}
 .send{padding:0 14px}
}
</style>
</head>
<body>
<div class="layout">

<aside class="sidebar">
 <div class="brand">
  <div class="logo">M</div>
  <div>
   <div class="brand-name">Maks<span>AI</span></div>
   <div class="brand-sub">INTELLIGENCE REDEFINED</div>
  </div>
 </div>

 <button class="new-chat" onclick="newChat()">＋　Новый чат</button>

 <div>
  <div class="side-label">РАБОЧЕЕ ПРОСТРАНСТВО</div>
  <div class="nav-item active" onclick="newChat()"><span class="nav-icon">⌂</span> Главная</div>
  <div class="nav-item" onclick="chooseFile()"><span class="nav-icon">▧</span> Мои файлы</div>
  <div class="nav-item" onclick="focusInput()"><span class="nav-icon">✧</span> AI-ассистент</div>
 </div>

 <div class="sidebar-bottom">
  <div class="pro-card">
   <strong>✦ MaksAI Intelligence</strong>
   <p>Твой цифровой помощник для идей, знаний, творчества и работы.</p>
  </div>
  <div class="nav-item" style="margin-top:12px"><span class="nav-icon">⚙</span> MaksAI 2.0</div>
 </div>
</aside>

<main class="main">
 <div class="topbar">
  <div class="mobile-brand"><div class="logo">M</div> MaksAI</div>
  <div class="online"><span class="dot"></span> Система готова к работе</div>
  <div class="top-actions">
   <div class="top-pill">✦ PREMIUM EXPERIENCE</div>
   <div class="avatar">M</div>
  </div>
 </div>

 <section class="hero" id="hero">
  <div class="hero-badge">✦ <span>НОВОЕ ПОКОЛЕНИЕ ИСКУССТВЕННОГО ИНТЕЛЛЕКТА</span></div>
  <h1>Твой интеллект.<br><span class="gradient">Без границ.</span></h1>
  <p>Привет! Я MaksAI. Помогаю находить ответы, создавать идеи, анализировать информацию и превращать сложные задачи в простые решения.</p>
 </section>

 <section class="cards" id="cards">
  <div class="feature" onclick="usePrompt('Помоги мне разобраться в сложной теме')">
   <div class="feature-icon fi1">✧</div>
   <strong>Умный чат</strong><small>Общение и ответы на вопросы</small>
  </div>
  <div class="feature" onclick="chooseFile()">
   <div class="feature-icon fi2">▧</div>
   <strong>Анализ изображений</strong><small>Загружай фото и исследуй</small>
  </div>
  <div class="feature" onclick="chooseFile()">
   <div class="feature-icon fi3">◈</div>
   <strong>Работа с файлами</strong><small>Документы и таблицы</small>
  </div>
  <div class="feature" onclick="usePrompt('Помоги придумать интересную идею для проекта')">
   <div class="feature-icon fi4">⌘</div>
   <strong>Творчество</strong><small>Идеи, тексты и проекты</small>
  </div>
 </section>

 <section class="chat-wrap">
  <div id="chat" class="chat">
   <div class="msg bot">Привет! Я MaksAI. Чем могу помочь тебе сегодня?</div>
  </div>

  <div class="composer">
   <div class="file-list" id="fileList"></div>
   <div class="input-row">
    <input id="fileInput" type="file" multiple hidden
     accept=".jpg,.jpeg,.png,.webp,.pdf,.docx,.txt,.xlsx,.pptx">
    <button class="attach" type="button" onclick="chooseFile()" title="Прикрепить файл">＋</button>
    <textarea id="message" rows="1" placeholder="Спроси что-нибудь у MaksAI..."></textarea>
    <button class="send" id="send" onclick="sendMessage()">Отправить ↑</button>
   </div>
   <div class="composer-footer">
    <span class="hint">＋ Изображения и документы</span>
    <span class="status" id="status">MaksAI готов</span>
   </div>
  </div>

  <div class="suggestions" id="suggestions">
   <button class="suggestion" onclick="usePrompt('Расскажи интересный факт')">✦ Интересный факт</button>
   <button class="suggestion" onclick="usePrompt('Помоги написать текст')">✎ Написать текст</button>
   <button class="suggestion" onclick="usePrompt('Объясни сложную тему простыми словами')">◈ Объяснить тему</button>
   <button class="suggestion" onclick="usePrompt('Помоги придумать новый проект')">⌘ Новая идея</button>
  </div>
 </section>

 <div class="footer">MAKSAI 2.0 · YOUR PERSONAL AI · POWERED BY INTELLIGENCE</div>
</main>
</div>

<script>
const chat=document.getElementById('chat');
const input=document.getElementById('message');
const send=document.getElementById('send');
const statusText=document.getElementById('status');
const fileInput=document.getElementById('fileInput');
const fileList=document.getElementById('fileList');
const hero=document.getElementById('hero');
const cards=document.getElementById('cards');
const suggestions=document.getElementById('suggestions');

function chooseFile(){fileInput.click()}
function focusInput(){input.focus()}
function usePrompt(text){input.value=text;input.focus()}
function newChat(){
 chat.innerHTML='<div class="msg bot">Привет! Я MaksAI. Чем могу помочь тебе сегодня?</div>';
 chat.style.display='none';
 hero.style.display='';
 cards.style.display='';
 suggestions.style.display='';
 input.value='';
 fileInput.value='';
 fileList.textContent='';
 statusText.textContent='MaksAI готов';
}

function addMessage(text,role){
 const el=document.createElement('div');
 el.className='msg '+role;
 el.textContent=text;
 chat.appendChild(el);
 chat.style.display='block';
 chat.scrollTop=chat.scrollHeight;
}

fileInput.addEventListener('change',()=>{
 const files=Array.from(fileInput.files);
 fileList.textContent=files.length
  ? '📎 Прикреплено: '+files.map(f=>f.name).join(', ')
  : '';
});

async function sendMessage(){
 const message=input.value.trim();
 const files=Array.from(fileInput.files);
 if(!message&&!files.length)return;
 if(files.length>5){
  addMessage('Можно прикрепить не более 5 файлов за раз.','bot');
  return;
 }

 hero.style.display='none';
 cards.style.display='none';
 suggestions.style.display='none';

 addMessage(
  (message||'Проанализируй прикреплённые файлы.')+
  (files.length?'\\nФайлы: '+files.map(f=>f.name).join(', '):''),
  'user'
 );

 input.value='';
 fileInput.value='';
 fileList.textContent='';
 send.disabled=true;
 statusText.textContent='✦ MaksAI думает...';

 try{
  const form=new FormData();
  form.append('message',message||'Проанализируй прикреплённые файлы.');
  for(const file of files)form.append('files',file);

  const response=await fetch('/api/chat/upload',{
   method:'POST',
   body:form
  });
  const data=await response.json();
  if(!response.ok)throw new Error(data.detail||'Ошибка сервера');
  addMessage(data.reply,'bot');
 }catch(error){
  addMessage('Не удалось получить ответ: '+error.message,'bot');
 }finally{
  send.disabled=false;
  statusText.textContent='MaksAI готов';
  input.focus();
 }
}

input.addEventListener('keydown',e=>{
 if(e.key==='Enter'&&!e.shiftKey){
  e.preventDefault();
  sendMessage();
 }
});
</script>
</body>
</html>
"""


 
 
