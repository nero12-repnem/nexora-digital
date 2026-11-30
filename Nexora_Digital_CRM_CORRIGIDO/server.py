#!/usr/bin/env python3
# Nexora servidor HTTP CRM
import os,json,sqlite3,secrets,time,re,urllib.request,urllib.error
from pathlib import Path
from datetime import datetime,timezone
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
from urllib.parse import urlparse
from collections import defaultdict
ROOT=Path(__file__).resolve().parent
DB=Path(os.environ.get('NEXORA_DB',str(ROOT/'data'/'nexora.sqlite3')))
TOKEN=os.environ.get('NEXORA_ADMIN_TOKEN','')
PORT=int(os.environ.get('PORT','8000'))
LIMIT=defaultdict(list)
STAGES={'Novo','Contatado','Respondeu','Reunião','Proposta','Ganho','Perdido'}
def connect():
 DB.parent.mkdir(parents=True,exist_ok=True)
 c=sqlite3.connect(DB);c.row_factory=sqlite3.Row;c.execute('PRAGMA journal_mode=WAL');return c
def init():
 with connect() as c:
  c.executescript('''CREATE TABLE IF NOT EXISTS leads(id INTEGER PRIMARY KEY AUTOINCREMENT,name TEXT NOT NULL,company TEXT DEFAULT '',email TEXT NOT NULL,service TEXT DEFAULT '',details TEXT DEFAULT '',source TEXT NOT NULL DEFAULT 'site',stage TEXT NOT NULL DEFAULT 'Novo',notes TEXT DEFAULT '',created_at TEXT NOT NULL,updated_at TEXT NOT NULL);CREATE INDEX IF NOT EXISTS idx_leads_stage ON leads(stage);''')
def now():return datetime.now(timezone.utc).isoformat(timespec='seconds')
def clean(v,maxlen=300):return str(v or '').strip()[:maxlen]
class Handler(SimpleHTTPRequestHandler):
 def __init__(self,*args,**kwargs):super().__init__(*args,directory=str(ROOT),**kwargs)
 def send_json(self,status,obj):
  b=json.dumps(obj,ensure_ascii=False).encode();self.send_response(status);self.send_header('Content-Type','application/json; charset=utf-8');self.send_header('Content-Length',str(len(b)));self.send_header('Cache-Control','no-store');self.send_header('X-Content-Type-Options','nosniff');self.end_headers();self.wfile.write(b)
 def read_json(self):
  try:
   n=int(self.headers.get('Content-Length','0'))
   if not 0<n<=16000:raise ValueError('Tamanho de requisição inválido')
   d=json.loads(self.rfile.read(n));
   if not isinstance(d,dict):raise ValueError('JSON inválido')
   return d
  except (ValueError,json.JSONDecodeError):raise ValueError('Dados inválidos')
 def authorized(self):return bool(TOKEN) and secrets.compare_digest(self.headers.get('Authorization',''), 'Bearer '+TOKEN)
 def require_admin(self):
  if not self.authorized():self.send_json(401,{'error':'Acesso não autorizado'});return False
  return True
 def do_GET(self):
  path=urlparse(self.path).path
  if path.startswith('/data/') or path.startswith('/.') or path in ['/server.py','/README.md','/requirements.txt']:
   return self.send_error(404)
  if path=='/api/health':return self.send_json(200,{'ok':True})
  if path=='/api/leads':
   if not self.require_admin():return
   with connect() as c: rows=[dict(x) for x in c.execute('SELECT * FROM leads ORDER BY id DESC LIMIT 1000')]
   return self.send_json(200,{'leads':rows})
  if path=='/admin':self.path='/admin.html'
  return super().do_GET()
 def do_POST(self):
  path=urlparse(self.path).path
  if path=='/api/quotes':
   ip=self.client_address[0];t=time.time();LIMIT[ip]=[x for x in LIMIT[ip] if t-x<3600]
   if len(LIMIT[ip])>=8:return self.send_json(429,{'error':'Muitas solicitações. Tente mais tarde.'})
   try:d=self.read_json()
   except ValueError as e:return self.send_json(400,{'error':str(e)})
   if d.get('website'):return self.send_json(200,{'ok':True})
   name=clean(d.get('name'),100);email=clean(d.get('email'),200);details=clean(d.get('details'),2000)
   if not name or not details or not re.fullmatch(r'[^\s@]+@[^\s@]+\.[^\s@]+',email):return self.send_json(400,{'error':'Preencha nome, e-mail válido e descrição.'})
   LIMIT[ip].append(t)
   with connect() as c:
    c.execute('INSERT INTO leads(name,company,email,service,details,source,created_at,updated_at) VALUES(?,?,?,?,?,?,?,?)',(name,clean(d.get('company'),100),email,clean(d.get('service'),100),details,'site',now(),now()))
   return self.send_json(201,{'ok':True})
  if path=='/api/leads':
   if not self.require_admin():return
   try:d=self.read_json()
   except ValueError as e:return self.send_json(400,{'error':str(e)})
   name=clean(d.get('name'),100);email=clean(d.get('email'),200)
   if not name or not email:return self.send_json(400,{'error':'Nome e contato obrigatórios'})
   with connect() as c:
    cur=c.execute('INSERT INTO leads(name,company,email,service,details,source,created_at,updated_at) VALUES(?,?,?,?,?,?,?,?)',(name,clean(d.get('company'),100),email,clean(d.get('service'),100),clean(d.get('details'),2000),'prospecção',now(),now()))
   return self.send_json(201,{'id':cur.lastrowid})
  if path=='/api/draft':
   if not self.require_admin():return
   try:d=self.read_json()
   except ValueError as e:return self.send_json(400,{'error':str(e)})
   company=clean(d.get('company'),100);service=clean(d.get('service'),100);context=clean(d.get('details'),600)
   if not company:return self.send_json(400,{'error':'Empresa obrigatória'})
   fallback=f'Olá, equipe da {company}! Somos a Nexora Digital e desenvolvemos sites e automações para negócios. Gostaríamos de entender se vocês têm interesse em conversar sobre {service or "melhorias digitais"}. Podemos apresentar uma ideia sem compromisso? Caso não tenham interesse, não voltaremos a contatar.'
   key=os.environ.get('OPENAI_API_KEY','')
   if not key:return self.send_json(200,{'draft':fallback,'ai':False})
   prompt=f'Escreva em português brasileiro uma mensagem curta, educada e não invasiva para PRIMEIRO contato comercial. Identifique Nexora Digital. Não invente diagnóstico, métricas, nem afirme que a empresa precisa de algo. Convide para conversar e permita recusa. Empresa: {company}. Serviço possível: {service}. Contexto público fornecido: {context}. Retorne somente a mensagem.'
   try:
    body=json.dumps({'model':os.environ.get('OPENAI_MODEL','gpt-4.1-mini'),'input':prompt,'max_output_tokens':230}).encode()
    req=urllib.request.Request('https://api.openai.com/v1/responses',data=body,headers={'Authorization':'Bearer '+key,'Content-Type':'application/json'})
    with urllib.request.urlopen(req,timeout=15) as r: result=json.load(r)
    output=' '.join(x.get('text','') for item in result.get('output',[]) for x in item.get('content',[]) if x.get('type')=='output_text').strip()
    return self.send_json(200,{'draft':output or fallback,'ai':bool(output)})
   except Exception:return self.send_json(200,{'draft':fallback,'ai':False,'notice':'IA indisponível; rascunho padrão utilizado.'})
  return self.send_json(404,{'error':'Rota inexistente'})
 def do_PATCH(self):
  path=urlparse(self.path).path
  if not self.require_admin():return
  m=re.fullmatch(r'/api/leads/(\d+)',path)
  if not m:return self.send_json(404,{'error':'Rota inexistente'})
  try:d=self.read_json()
  except ValueError as e:return self.send_json(400,{'error':str(e)})
  stage=clean(d.get('stage'),30);notes=clean(d.get('notes'),2000)
  if stage not in STAGES:return self.send_json(400,{'error':'Etapa inválida'})
  with connect() as c: cur=c.execute('UPDATE leads SET stage=?,notes=?,updated_at=? WHERE id=?',(stage,notes,now(),int(m.group(1))))
  return self.send_json(200 if cur.rowcount else 404,{'ok':bool(cur.rowcount)})
if __name__=='__main__':
 if not TOKEN:raise SystemExit('Configure NEXORA_ADMIN_TOKEN com um valor longo e aleatório antes de iniciar.')
 init();print(f'Nexora disponível em http://localhost:{PORT} | CRM em /admin');ThreadingHTTPServer(('0.0.0.0',PORT),Handler).serve_forever()
