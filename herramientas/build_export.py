"""Genera la versión protegida con contraseña de la app de promos.
Uso: python3 -I build_export.py <app_dir> <salida.html> <contraseña>
Los datos se cifran con AES-256-GCM; la clave sale de la contraseña con PBKDF2-SHA256.
"""
import sys, os, json, base64, re
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
from cryptography.hazmat.primitives import hashes

app, out, pw = sys.argv[1], sys.argv[2], sys.argv[3]
ITER = 600000
b64 = lambda b: base64.b64encode(b).decode()

s = open(os.path.join(app, 'index.html'), encoding='utf-8').read()
data = open(os.path.join(app, 'data.json'), 'rb').read()

salt, iv = os.urandom(16), os.urandom(12)
key = PBKDF2HMAC(algorithm=hashes.SHA256(), length=32, salt=salt, iterations=ITER).derive(pw.encode())
ct = AESGCM(key).encrypt(iv, data, None)
blob = json.dumps({'s': b64(salt), 'i': b64(iv), 'n': ITER, 'c': b64(ct)})

for n in ['fe', 'med', 'eco']:
    uri = 'data:image/png;base64,' + b64(open(os.path.join(app, 'logos', n + '.png'), 'rb').read())
    s = s.replace(f'logos/{n}.png', uri)
fe_logo = re.search(r'data:image/png;base64,[^"\']+', s).group(0)

# quitar meta de búsqueda propia de claude.ai
s = re.sub(r'<meta name="claude:search"[^>]*>\n?', '', s)
s = s.replace('<title>Promos del mes PDV</title>', '<title>Promociones PDV</title>\n<meta name="robots" content="noindex,nofollow">')

lock = f'''
<style>
body.locked header,body.locked nav.tabs,body.locked main{{display:none}}
body.locked{{padding-bottom:0}}
#lock{{display:none;min-height:100vh;min-height:100svh;align-items:center;justify-content:center;padding:24px max(16px,env(safe-area-inset-left,0px));background:#001689}}
body.locked #lock{{display:flex}}
#lock form{{width:100%;max-width:380px;background:var(--bg);color:var(--ink);border-radius:20px;padding:26px 22px;display:flex;flex-direction:column;gap:14px}}
#lock .lg{{background:#fff;border-radius:12px;padding:8px 4px;align-self:flex-start}}
#lock .lg img{{height:34px;display:block}}
#lock h1{{font-size:30px}}
#lock p{{margin:0;font-size:15px;color:var(--mut)}}
#lock input[type=password]{{min-height:50px;border:1.5px solid var(--line);border-radius:12px;padding:0 14px;font-size:16px;background:var(--soft);color:var(--ink)}}
#lock input[type=password]:focus{{border-color:#001689;outline:0}}
#lock .rm{{display:flex;align-items:center;gap:8px;font-size:15px;min-height:44px}}
#lock .rm input{{width:22px;height:22px;accent-color:#001689}}
#lock button{{min-height:50px;border:0;border-radius:12px;background:#001689;color:#fff;font-weight:700;font-size:17px}}
#lock button:disabled{{opacity:.6}}
#lock .err{{color:#d10c18;font-weight:600;min-height:1.4em}}
</style>
<div id="lock">
  <form id="lockf" autocomplete="off">
    <div class="lg"><img src="{fe_logo}" alt="Farmaenlace"></div>
    <h1>Promociones PDV</h1>
    <p>Contenido de uso interno. Ingresa la contraseña que te compartió tu coordinador.</p>
    <input type="password" id="lockpw" placeholder="Contraseña" aria-label="Contraseña" autocomplete="current-password" required>
    <label class="rm"><input type="checkbox" id="lockrm"> Recordar en este dispositivo</label>
    <button id="lockbtn">Entrar</button>
    <div class="err" id="lockerr" role="alert"></div>
  </form>
</div>
<script type="application/json" id="promo-enc">{blob}</script>
'''
s = s.replace('<body>', '<body class="locked">' + lock, 1)

old = "fetch('data.json').then(r=>{if(!r.ok)throw new Error(r.status);return r.json()}).then(d=>{"
assert s.count(old) == 1
new = r'''const ENC=JSON.parse(document.getElementById('promo-enc').textContent);
const ub=b=>Uint8Array.from(atob(b),c=>c.charCodeAt(0));
const KEYID='promo.k.'+ENC.s.slice(0,12);
async function keyFrom(pw){const base=await crypto.subtle.importKey('raw',new TextEncoder().encode(pw),'PBKDF2',false,['deriveKey']);return crypto.subtle.deriveKey({name:'PBKDF2',salt:ub(ENC.s),iterations:ENC.n,hash:'SHA-256'},base,{name:'AES-GCM',length:256},true,['decrypt'])}
async function openWith(key){const pt=await crypto.subtle.decrypt({name:'AES-GCM',iv:ub(ENC.i)},key,ub(ENC.c));return JSON.parse(new TextDecoder().decode(pt))}
async function savedKey(){const r=store.get(KEYID);if(!r)return null;try{return await crypto.subtle.importKey('raw',ub(r),'AES-GCM',true,['decrypt'])}catch(e){return null}}
const unlock=new Promise(res=>{
  (async()=>{const k=await savedKey();if(k){try{res(await openWith(k));return}catch(e){try{localStorage.removeItem(KEYID)}catch(_){}}}})();
  $('#lockf').addEventListener('submit',async e=>{e.preventDefault();const b=$('#lockbtn');b.disabled=true;b.textContent='Verificando…';$('#lockerr').textContent='';
    try{if(!crypto.subtle)throw new Error('nosubtle');const k=await keyFrom($('#lockpw').value);const d=await openWith(k);
      if($('#lockrm').checked){const raw=new Uint8Array(await crypto.subtle.exportKey('raw',k));store.set(KEYID,btoa(String.fromCharCode(...raw)))}
      res(d)}
    catch(err){$('#lockerr').textContent=err.message==='nosubtle'?'Abre este enlace en Chrome o Safari actualizados.':'Contraseña incorrecta.';b.disabled=false;b.textContent='Entrar'}});
});
unlock.then(d=>{document.body.classList.remove('locked');$('#lockpw').value='';'''
s = s.replace(old, new)
open(out, 'w', encoding='utf-8').write(s)
print('ok', len(s))
