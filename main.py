from fastapi import FastAPI, Depends, HTTPException
from fastapi.responses import HTMLResponse
from sqlalchemy import create_engine, Column, Integer, String, Text
from sqlalchemy.orm import sessionmaker, declarative_base, Session
from pydantic import BaseModel
from datetime import datetime
import json
import webbrowser
import threading
import pandas as pd
# ================= DATABASE =================
engine = create_engine("sqlite:///./trax.db", connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(bind=engine)
Base = declarative_base()

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# ================= MODELS =================
class Item(Base):
    __tablename__ = "items"
    id = Column(Integer, primary_key=True)
    name = Column(String)
    hospital = Column(String)
    status = Column(String)
    history = Column(Text)
    autoclave = Column(String)

class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True)
    username = Column(String, unique=True)
    password = Column(String)
    role = Column(String)

class Lotto(Base):
    __tablename__ = "lotti"
    id = Column(Integer, primary_key=True)
    codice = Column(String)
    autoclave = Column(String)
    operator = Column(String)
    start_time = Column(String)
    end_time = Column(String)
    items = Column(Text)

Base.metadata.create_all(bind=engine)

# ================= SCHEMI =================
class LoginData(BaseModel):
    username: str
    password: str

class RegisterData(BaseModel):
    username: str
    password: str
    role: str = "user"

class ItemCreate(BaseModel):
    name: str
    hospital: str
    operator: str

class StatusUpdate(BaseModel):
    operator: str
    status: str

class AutoclaveLoad(BaseModel):
    id: int
    macchina: str
    operator: str

# ================= APP =================
app = FastAPI()

# ================= KIT EXCEL =================
KIT_LIST = []

def load_excel():
    global KIT_LIST
    try:
        df = pd.read_excel("kit.xlsx")
        KIT_LIST = df["nome"].dropna().tolist()
        print("Kit caricati:", KIT_LIST)
    except:
        KIT_LIST = []

# ================= STARTUP =================
@app.on_event("startup")
def startup():
    load_excel()

# ================= API KIT =================
@app.get("/kit")
def get_kits():
    return KIT_LIST


from fastapi import Query

@app.post("/kit")
def add_kit(name: str = Query(...)):
    global KIT_LIST

    print("👉 Ricevuto:", name)

    if name not in KIT_LIST:
        KIT_LIST.append(name)

        df = pd.DataFrame({"nome": KIT_LIST})
        df.to_excel("kit.xlsx", index=False)

        print("✅ Salvato")

    return {"ok": True}

# ================= UTILS =================
def now():
    return datetime.now().strftime("%d/%m/%Y %H:%M")


def add_history(item, operator, phase):
    try:
        history = json.loads(item.history) if item.history else []
    except:
        history = []
    history.append({
        "phase": phase,
        "operator": operator,
        "time": now()
    })
    item.history = json.dumps(history)

# ================= HTML =================
html = """
<!DOCTYPE html>
<html>
<head>
<title>ZTrack</title>

<style>
:root {
 --bg-card:#3498db;
 --text-color:white;
 --btn-bg:#2c3e50;
 --btn-text:white;
}

body {font-family:Arial;margin:0;}

.navbar {background:var(--btn-bg);padding:10px;display:none;}
.navbar button {
 background:transparent;color:var(--btn-text);
 border:none;margin-right:10px;cursor:pointer;
}

.page {display:none;padding:20px;}
.active {display:block;}

.card {
 background:var(--bg-card);
 color:var(--text-color);
 padding:10px;margin:10px;
 border-radius:10px;
}

button {
 background:var(--btn-bg);
 color:var(--btn-text);
 border:none;padding:5px 10px;
 margin-top:5px;border-radius:5px;cursor:pointer;
}
</style>
</head>

<body>

<div id="loginPage" class="page active" style="display:flex;justify-content:center;align-items:center;height:100vh;background:#ecf0f1;">

<div style="background:white;padding:30px;border-radius:15px;box-shadow:0 5px 15px rgba(0,0,0,0.2);width:300px;text-align:center;">

<h2 style="margin-bottom:20px;">ZTrack</h2>

<input id="username" placeholder="Username" style="width:100%;padding:8px;margin-bottom:10px;"><br>
<input id="password" type="password" placeholder="Password" style="width:100%;padding:8px;margin-bottom:20px;"><br>

<button onclick="login()">ENTRA</button>

<br><br>

<button onclick="openRegister()" style="background:#3498db;width:100%;padding:10px;">
 Registrati
</button>

</div>
</div>

<div id="registerModal" style="display:none;position:fixed;top:0;left:0;width:100%;height:100%;background:rgba(0,0,0,0.5);justify-content:center;align-items:center;z-index:1000;">

<div style="background:white;padding:30px;border-radius:15px;width:300px;text-align:center;">

<h3>Registrazione</h3>

<input id="reg_username" placeholder="Username" style="width:100%;padding:8px;margin-bottom:10px;"><br>
<input id="reg_password" type="password" placeholder="Password" style="width:100%;padding:8px;margin-bottom:20px;"><br>

<button onclick="register()">Crea Account</button>
<br><br>
<button onclick="closeRegister()">Chiudi</button>

</div>
</div>

<div class="navbar" id="navbar">
<button onclick="showPage('accettazione')">Accettazione</button>
<button onclick="showPage('lavaggio')">Lavaggio</button>
<button onclick="showPage('confezionamento')">Confezionamento</button>
<button onclick="showPage('autoclavi')">Autoclavi</button>
<button onclick="showPage('sterilizzati')">Sterilizzati</button>
<button onclick="logout()">Logout</button>
</div>

<div id="accettazione" class="page">
<h2>Accettazione</h2>
<input id="kit_name" list="kit_suggestions" placeholder="Nome Kit">
<datalist id="kit_suggestions"></datalist><br><br>
<select id="kit_hospital">
<option>PAPARDO</option>
<option>PIEMONTE</option>
</select><br><br>
<button onclick="addItem()">AGGIUNGI</button>
<div id="list_accettazione"></div>
</div>

<div id="lavaggio" class="page"><h2>Lavaggio</h2><div id="list_lavaggio"></div></div>
<div id="confezionamento" class="page"><h2>Confezionamento</h2><div id="list_confezionamento"></div></div>

<div id="autoclavi" class="page">
<h2>Autoclavi</h2>
<h3>A1</h3><div id="auto1"></div>
<h3>A2</h3><div id="auto2"></div>
<h3>A3</h3><div id="auto3"></div>
</div>

<div id="sterilizzati" class="page">
<h2>Lotti Sterilizzazione</h2>

<input type="date" id="filtro_data" onchange="loadLotti()">
<button onclick="resetFiltro()">Oggi</button>

<br><br>

<div id="list_sterilizzati"></div>
</div>

<script>
let KIT_DB = [];

async function loadKitSuggestions(){
 let r = await fetch('/kit');
 KIT_DB = await r.json();

 let dl = document.getElementById("kit_suggestions");
 dl.innerHTML = "";

 KIT_DB.forEach(k => {
   dl.innerHTML += `<option value="${k}"></option>`;
 });
}
let currentUser=null;
let LOTTI_GLOBAL = [];

function logout(){
 currentUser = null;

 document.getElementById("navbar").style.display = "none";

 document.querySelectorAll('.page').forEach(p => {
   p.classList.remove('active');
   p.style.display = "none";
 });

 let login = document.getElementById("loginPage");
 login.style.display = "flex";
 login.classList.add("active");
}

async function login(){
 try{
   let user = document.getElementById("username").value;
   let pass = document.getElementById("password").value;

   console.log("Invio login:", user, pass);

   let r = await fetch('/login',{
     method:'POST',
     headers:{'Content-Type':'application/json'},
     body:JSON.stringify({
       username: user,
       password: pass
     })
   });

   console.log("Status:", r.status);

   if(r.status != 200){
     alert("Login fallito");
     return;
   }

   currentUser = await r.json();

document.getElementById("loginPage").style.display = "none";
document.getElementById("loginPage").classList.remove("active");

document.getElementById("navbar").style.display = "block";

// 🔥 usa showPage (ora corretto)
showPage('accettazione');

// 🔥 forza refresh dati
loadAll();

 }catch(e){
   console.error("ERRORE LOGIN:", e);
   alert("Errore JS login");
 }
}

async function register(){
 await fetch('/register',{
  method:'POST',
  headers:{'Content-Type':'application/json'},
  body:JSON.stringify({username:reg_username.value,password:reg_password.value})
 });
 alert("Creato");
}

function showPage(p){
 if(!currentUser) return;

 document.querySelectorAll('.page').forEach(x=>{
   x.classList.remove('active');
   x.style.display = "none";
 });

 let page = document.getElementById(p);

 // 🔥 QUESTO È IL FIX
 if(p === "loginPage"){
   page.style.display = "flex";
 } else {
   page.style.display = "block";
 }

 page.classList.add('active');

 loadKitSuggestions();
 loadAll();
}

async function addItem(){
 if(!currentUser) return;

 let nome = kit_name.value;

 if(nome && !KIT_DB.includes(nome)){
   await fetch('/kit?name=' + encodeURIComponent(nome), {
     method:'POST'
   });

   // 🔥 aggiorna suggerimenti subito
   await loadKitSuggestions();
 }

 await fetch('/items',{
  method:'POST',
  headers:{'Content-Type':'application/json'},
  body:JSON.stringify({
   name: nome,
   hospital: kit_hospital.value,
   operator: currentUser.username
  })
 });

 kit_name.value="";
 loadAll();
}

async function updateStatus(id,status){
 if(!currentUser) return;

 await fetch('/items/'+id+'/status',{
  method:'PUT',
  headers:{'Content-Type':'application/json'},
  body:JSON.stringify({operator:currentUser.username,status:status})
 });

 loadAll();
}

async function loadAutoclave(id,macchina){
 if(!currentUser) return;

 await fetch('/autoclave/load',{
  method:'POST',
  headers:{'Content-Type':'application/json'},
  body:JSON.stringify({id:id,macchina:macchina,operator:currentUser.username})
 });

 loadAll();
}

async function startCycle(a, btn){
 if(!currentUser) return;
 if(btn.disabled) return;

 let codice = prompt("Inserisci numero lotto:");

 if(!codice){
   alert("Numero lotto obbligatorio");
   return;
 }

 btn.disabled = true;
 btn.innerText = "⏳ Avvio...";

 try{
   let r = await fetch('/autoclave/start/'+a+
     '?operator='+currentUser.username+
     '&codice='+encodeURIComponent(codice),
   {
     method:'POST'
   });

   if(!r.ok){
     alert(await r.text());
     btn.disabled = false;
     btn.innerText = "▶️ Avvia ciclo";
     return;
   }

   alert("Ciclo avviato su " + a);
   btn.innerText = "✅ Avviato";

 }catch(e){
   alert("Errore rete");
   btn.disabled = false;
   btn.innerText = "▶️ Avvia ciclo";
 }
}

async function finishCycle(a){
 if(!currentUser) return;

 let r=await fetch('/autoclave/end/'+a,{method:'POST'});
 let lotto=await r.json();

 showPrint(lotto);
 loadAll();
}

function showPrint(l){
 let w=window.open('');
 w.document.write(`
  <h2>Lotto Sterilizzazione</h2>
  Codice: ${l.codice}<br>
  Autoclave: ${l.autoclave}<br>
  Operatore: ${l.operator}<br>
  Inizio: ${l.start_time}<br>
  Fine: ${l.end_time}<br>

  ${l.items.map(i=>`
    <h4>${i.name}</h4>
    <ul>
      ${i.history.map(h=>`
        <li>${h.phase} - ${h.operator} - ${h.time}</li>
      `).join("")}
    </ul>
  `).join("")}

  <button onclick="window.print()">STAMPA</button>
 `);
}

function reprintLotto(id){
 let l = LOTTI_GLOBAL.find(x => x.id === id);
 if(!l) return alert("Lotto non trovato");

 let items = JSON.parse(l.items);

 let w=window.open('');
 w.document.write(`
  <h2>Lotto Sterilizzazione</h2>
  Codice: ${l.codice}<br>
  Autoclave: ${l.autoclave}<br>
  Operatore: ${l.operator}<br>
  Inizio: ${l.start_time}<br>
  Fine: ${l.end_time}<br>

  ${items.map(i=>`
    <h4>${i.name}</h4>
    <ul>
      ${i.history.map(h=>`
        <li>${h.phase} - ${h.operator} - ${h.time}</li>
      `).join("")}
    </ul>
  `).join("")}

  <button onclick="window.print()">STAMPA</button>
 `);
}

function render(list,id,phase){
 let div=document.getElementById(id);
 div.innerHTML="";

 list.forEach(i=>{
  let btn="";
  if(phase=="lav") btn=`<button onclick="updateStatus(${i.id},'lavato')">Lavato</button>`;
  if(phase=="conf") btn=`<button onclick="updateStatus(${i.id},'confezionato')">Confeziona</button>`;
  if(phase=="auto") btn=`
   <button onclick="loadAutoclave(${i.id},'A1')">A1</button>
   <button onclick="loadAutoclave(${i.id},'A2')">A2</button>
   <button onclick="loadAutoclave(${i.id},'A3')">A3</button>`;

  div.innerHTML+=`<div class="card">${i.name}<br>${btn}</div>`;
 });
}

function loadAutoclavi(data){
 auto1.innerHTML="";
 auto2.innerHTML="";
 auto3.innerHTML="";

 ["A1","A2","A3"].forEach(a=>{
  let div = document.getElementById("auto"+a.replace("A",""));

  div.innerHTML += `
    <button onclick="startCycle('${a}', this)">▶️ Avvia ciclo</button>
    <button onclick="finishCycle('${a}')">⏹️ Fine ciclo</button>
    <hr>
  `;

  data.filter(i=>i.status=="in_autoclave" && i.autoclave==a)
  .forEach(i=>{
    div.innerHTML += `<div class="card">${i.name}</div>`;
  });
 });
}

async function loadLotti(){
 let data = document.getElementById("filtro_data").value;

 let url = "/lotti";
 if(data){
   url += "?date=" + data;
 }

 let r = await fetch(url);
 let lotti = await r.json();

 LOTTI_GLOBAL = lotti;

 let div=document.getElementById("list_sterilizzati");
 div.innerHTML="";

 if(lotti.length === 0){
   div.innerHTML = "<p>Nessun lotto trovato</p>";
   return;
 }

 lotti.forEach(l=>{
  let items=JSON.parse(l.items);

  div.innerHTML+=`
   <div class="card">
    <b>${l.codice}</b><br>
    Autoclave: ${l.autoclave}<br>
    Operatore: ${l.operator}<br>
    Inizio: ${l.start_time}<br>
    Fine: ${l.end_time}<br>
    Kit: ${items.map(i=>i.name).join(", ")}<br><br>

    <button onclick="reprintLotto(${l.id})">
     🖨️ Ristampa
    </button>
   </div>`;
 });
}

async function loadAll(){
 if(!currentUser) return;

 let r=await fetch('/items');
 let d=await r.json();

 render(d.filter(i=>i.status=='accettato'),"list_accettazione","lav");
 render(d.filter(i=>i.status=='lavato'),"list_lavaggio","conf");
 render(d.filter(i=>i.status=='confezionato'),"list_confezionamento","auto");
 loadAutoclavi(d);
 loadLotti();
}

function resetFiltro(){
 document.getElementById("filtro_data").value = "";
 loadLotti();
}

function openRegister(){
 document.getElementById("registerModal").style.display = "flex";
}

function closeRegister(){
 document.getElementById("registerModal").style.display = "none";
}
function test(){
 alert("CLICK FUNZIONA");
}
</script>
</body>
</html>
"""

# ================= API =================
@app.get("/", response_class=HTMLResponse)
def home():
    return html

@app.post("/login")
def login(data: LoginData, db: Session = Depends(get_db)):
    user = db.query(User).filter(
        User.username == data.username,
        User.password == data.password
    ).first()
    if not user:
        raise HTTPException(401, "Errore login")
    return {"username": user.username}

@app.post("/register")
def register(data: RegisterData, db: Session = Depends(get_db)):
    db.add(User(username=data.username, password=data.password, role=data.role))
    db.commit()
    return {"ok": True}

class UserCreate(BaseModel):
    username: str
    password: str


from pydantic import BaseModel

class UserCreate(BaseModel):
    username: str
    password: str


@app.post("/register")
def register(user: UserCreate, db: Session = Depends(get_db)):

    try:
        existing = db.query(User).filter(User.username == user.username).first()
        if existing:
            raise HTTPException(400, "Utente già esistente")

        new_user = User(
            username=user.username,
            password=user.password
        )

        db.add(new_user)
        db.commit()

        return {"ok": True}

    except Exception as e:
        print("ERRORE REGISTER:", e)  # 👈 IMPORTANTISSIMO
        raise HTTPException(500, "Errore server")

@app.get("/items")
def items(db: Session = Depends(get_db)):
    return db.query(Item).all()

@app.post("/items")
def create_item(data: ItemCreate, db: Session = Depends(get_db)):
    item = Item(name=data.name, hospital=data.hospital, status="accettato")
    add_history(item, data.operator, "accettato")
    db.add(item)
    db.commit()
    return {"ok": True}

@app.put("/items/{id}/status")
def update_status(id: int, data: StatusUpdate, db: Session = Depends(get_db)):
    item = db.query(Item).filter(Item.id == id).first()
    if not item:
        raise HTTPException(404, "Item non trovato")

    item.status = data.status
    add_history(item, data.operator, data.status)
    db.commit()
    return {"ok": True}

@app.post("/autoclave/load")
def load_auto(data: AutoclaveLoad, db: Session = Depends(get_db)):
    item = db.query(Item).filter(Item.id == data.id).first()
    if not item:
        raise HTTPException(404, "Item non trovato")

    item.status = "in_autoclave"
    item.autoclave = data.macchina
    add_history(item, data.operator, "caricato "+data.macchina)
    db.commit()
    return {"ok": True}

from fastapi import Query

from fastapi import Query

@app.post("/autoclave/start/{a}")
def start_auto(a: str, operator: str, codice: str = Query(...), db: Session = Depends(get_db)):

    existing = db.query(Lotto).filter(
        Lotto.autoclave == a,
        Lotto.end_time == None
    ).first()

    if existing:
        raise HTTPException(400, "Ciclo già attivo")

    items = db.query(Item).filter(
        Item.status == "in_autoclave",
        Item.autoclave == a
    ).all()

    if not items:
        raise HTTPException(400, "Nessun item nell'autoclave")

    # 🚫 blocco duplicati lotto SOLO per autoclave
    existing_code = db.query(Lotto).filter(
        Lotto.codice == codice,
        Lotto.autoclave == a
    ).first()

    if existing_code:
        raise HTTPException(400, f"Numero lotto già usato su {a}")

    lotto = Lotto(
        codice=codice,
        autoclave=a,
        operator=operator,
        start_time=now(),
        end_time=None,
        items=json.dumps([
            {
                "name": i.name,
                "history": json.loads(i.history) if i.history else []
            }
            for i in items
        ])
    )

    db.add(lotto)
    db.commit()

    return {"ok": True}

@app.post("/autoclave/end/{a}")
def end_auto(a: str, db: Session = Depends(get_db)):
    items = db.query(Item).filter(
        Item.status=="in_autoclave",
        Item.autoclave==a
    ).all()

    if not items:
        raise HTTPException(400, "Nessun item in autoclave")

    lotto = db.query(Lotto).filter(
        Lotto.autoclave==a,
        Lotto.end_time==None
    ).order_by(Lotto.id.desc()).first()

    if not lotto:
        raise HTTPException(400, "Ciclo non avviato")

    lotto.end_time = now()

    for i in items:
        i.status="sterilizzato"

    db.commit()

    return {
        "codice":lotto.codice,
        "autoclave":a,
        "operator":lotto.operator,
        "start_time":lotto.start_time,
        "end_time":lotto.end_time,
        "items":json.loads(lotto.items)
    }

from fastapi import Query

@app.get("/lotti")
def lotti(date: str = Query(None), db: Session = Depends(get_db)):
    all_lotti = db.query(Lotto).all()

    if not date:
        # 👉 default = oggi
        today = datetime.now().strftime("%d/%m/%Y")
        filtered = [l for l in all_lotti if l.start_time.startswith(today)]
    else:
        # 👉 filtro per data scelta
        formatted = datetime.strptime(date, "%Y-%m-%d").strftime("%d/%m/%Y")
        filtered = [l for l in all_lotti if l.start_time.startswith(formatted)]

    return filtered

@app.get("/lotti/last")
def get_last_lotto(db: Session = Depends(get_db)):
    last = db.query(Lotto).order_by(Lotto.id.desc()).first()
    if not last:
        return {"codice": ""}
    return {"codice": last.codice}

# ================= START =================
if __name__ == "__main__":
    import uvicorn
    threading.Timer(1.5, lambda: webbrowser.open("http://127.0.0.1:8000")).start()
    uvicorn.run(app)