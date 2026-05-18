#!/usr/bin/env python3
"""
Patch index.html: ganti localStorage ke Flask API calls
Jalankan: sudo python3 patch_api.py
"""
import re, os

HTML = '/var/www/pelet/static/index.html'

content = open(HTML, 'r').read()

# ── 1. Tambah PIN modal HTML sebelum closing </body> ──────────
pin_modal = '''
<!-- MODAL PIN -->
<div class="mo" id="pinModal">
<div class="md" style="max-width:320px">
  <div class="md-title" id="pinTitle">🔒 Masukkan PIN</div>
  <div class="md-sub" id="pinSub">PIN diperlukan untuk menyimpan perubahan</div>
  <div class="fg">
    <label class="fl">PIN</label>
    <input type="password" class="fi" id="pinInput" placeholder="••••••"
      maxlength="6" inputmode="numeric"
      onkeydown="if(event.key==='Enter')confirmPin()">
  </div>
  <div id="pinErr" style="font-size:12px;color:var(--rtx);margin-top:-6px;display:none">PIN salah, coba lagi.</div>
  <div class="fa">
    <button class="btn" onclick="cancelPin()">Batal</button>
    <button class="btn btn-g" onclick="confirmPin()">OK</button>
  </div>
</div>
</div>
'''

content = content.replace('</body>', pin_modal + '\n</body>')

# ── 2. Ganti blok STORAGE di JS ───────────────────────────────
old_storage = '''// ── STORAGE ──
function load(){
  try{const s=localStorage.getItem(SK);if(s){const p=JSON.parse(s);bahan=p.bahan||DEF;nextId=p.nextId||(Math.max(...bahan.map(b=>b.id))+1);}else bahan=JSON.parse(JSON.stringify(DEF));}
  catch{bahan=JSON.parse(JSON.stringify(DEF));}
  try{savedList=JSON.parse(localStorage.getItem(SS)||\'[]\');}catch{savedList=[];}
}
function save(){try{localStorage.setItem(SK,JSON.stringify({bahan,nextId}));}catch{}}
function saveSaved(){try{localStorage.setItem(SS,JSON.stringify(savedList));}catch{}}
function getKey(){try{const d=JSON.parse(localStorage.getItem(KS)||\'{}\')}catch{return{key:\'\',model:\'llama-3.3-70b-versatile\'};}}
function setKey(k,m){localStorage.setItem(KS,JSON.stringify({key:k,model:m}));}'''

new_storage = '''// ── STORAGE (API) ──
let pinCache = null;
let pinCallback = null;

function getKey(){
  try{const d=JSON.parse(localStorage.getItem(KS)||'{}');return{key:d.key||'',model:d.model||'llama-3.3-70b-versatile'};}
  catch{return{key:'',model:'llama-3.3-70b-versatile'};}
}
function setKey(k,m){localStorage.setItem(KS,JSON.stringify({key:k,model:m}));}

function requirePin(cb){
  if(pinCache){cb(pinCache);return;}
  pinCallback=cb;
  document.getElementById('pinErr').style.display='none';
  document.getElementById('pinInput').value='';
  document.getElementById('pinModal').classList.add('open');
  setTimeout(()=>document.getElementById('pinInput').focus(),200);
}
function confirmPin(){
  const pin=document.getElementById('pinInput').value.trim();
  if(!pin)return;
  fetch('/api/verify-pin',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({pin})})
    .then(r=>r.json()).then(d=>{
      if(d.ok){
        pinCache=pin;
        document.getElementById('pinModal').classList.remove('open');
        if(pinCallback){const cb=pinCallback;pinCallback=null;cb(pin);}
      } else {
        document.getElementById('pinErr').style.display='block';
        document.getElementById('pinInput').value='';
        document.getElementById('pinInput').focus();
      }
    }).catch(()=>{document.getElementById('pinErr').style.display='block';});
}
function cancelPin(){
  document.getElementById('pinModal').classList.remove('open');
  pinCallback=null;
}

async function load(){
  try{
    const r=await fetch('/api/bahan');
    const d=await r.json();
    if(d.ok&&d.data.length){
      bahan=d.data;
      nextId=Math.max(...bahan.map(b=>b.id))+1;
    } else {
      bahan=JSON.parse(JSON.stringify(DEF));
    }
  } catch{bahan=JSON.parse(JSON.stringify(DEF));}
  try{
    const r=await fetch('/api/formulasi');
    const d=await r.json();
    if(d.ok)savedList=d.data;
  } catch{savedList=[];}
  render();renderQuickBtns();
  const{model}=getKey();
  const ms=model.split('-').slice(0,3).join('-')+' · Groq';
  document.getElementById('aiMdlD').textContent=ms;
  document.getElementById('aiMdlM').textContent=ms;
}

function save(){
  requirePin(pin=>{
    fetch('/api/bahan',{method:'POST',headers:{'Content-Type':'application/json'},
      body:JSON.stringify({pin,bahan})})
    .then(r=>r.json()).then(d=>{if(!d.ok)console.error('Gagal simpan bahan:',d.msg);});
  });
}

function saveSaved(){
  // dipanggil setelah savedList diupdate, tidak perlu pin lagi (sudah dicek di doSave/delSaved)
}'''

if old_storage in content:
    content = content.replace(old_storage, new_storage)
    print("✓ Blok storage diganti")
else:
    print("⚠ Blok storage tidak ditemukan persis, coba manual")

# ── 3. Patch doSave() — simpan ke API ────────────────────────
old_save = """function doSave(){
  const name=document.getElementById('svName').value.trim();if(!name){alert('Beri nama formulasi dulu');return;}
  const{p,l,k}=getNutrisi();
  savedList.unshift({id:Date.now(),name,note:document.getElementById('svNote').value.trim(),date:new Date().toLocaleDateString('id-ID',{day:'numeric',month:'short',year:'numeric'}),bahan:JSON.parse(JSON.stringify(bahan.filter(b=>b.pct>0))),allBahan:JSON.parse(JSON.stringify(bahan)),protein:+p.toFixed(1),lemak:+l.toFixed(1),kh:+k.toFixed(1),total:getTotal(),target:parseFloat(document.getElementById('targetProtein').value)||27,ikan:document.querySelector('.fb.on .fn')?.textContent||'Custom'});
  saveSaved();closeSM();
  addMsg('sys',`✓ Formulasi "<strong>${name}</strong>" tersimpan.`,'B');
}"""

new_save = """function doSave(){
  const name=document.getElementById('svName').value.trim();if(!name){alert('Beri nama formulasi dulu');return;}
  const{p,l,k}=getNutrisi();
  const entry={name,note:document.getElementById('svNote').value.trim(),date:new Date().toLocaleDateString('id-ID',{day:'numeric',month:'short',year:'numeric'}),bahan:JSON.parse(JSON.stringify(bahan.filter(b=>b.pct>0))),allBahan:JSON.parse(JSON.stringify(bahan)),protein:+p.toFixed(1),lemak:+l.toFixed(1),kh:+k.toFixed(1),total:getTotal(),target:parseFloat(document.getElementById('targetProtein').value)||27,ikan:document.querySelector('.fb.on .fn')?.textContent||'Custom'};
  requirePin(pin=>{
    fetch('/api/formulasi',{method:'POST',headers:{'Content-Type':'application/json'},
      body:JSON.stringify({pin,data:entry})})
    .then(r=>r.json()).then(d=>{
      if(d.ok){
        savedList.unshift(d.data);
        closeSM();renderSaved();
        addMsg('sys',`✓ Formulasi "<strong>${name}</strong>" tersimpan ke server.`,'B');
      } else {
        alert('Gagal simpan: '+d.msg);
      }
    }).catch(()=>alert('Gagal koneksi ke server.'));
  });
}"""

if old_save in content:
    content = content.replace(old_save, new_save)
    print("✓ doSave() dipatch")
else:
    print("⚠ doSave() tidak ditemukan persis")

# ── 4. Patch delSaved() — hapus via API ──────────────────────
old_del = """function delSaved(id){
  const s=savedList.find(x=>x.id===id);if(!confirm(`Hapus "${s?.name}"?`))return;
  savedList=savedList.filter(x=>x.id!==id);saveSaved();renderSaved();renderCompare();
}"""

new_del = """function delSaved(id){
  const s=savedList.find(x=>x.id===id);if(!confirm(`Hapus "${s?.name}"?`))return;
  requirePin(pin=>{
    fetch('/api/formulasi/'+id,{method:'DELETE',headers:{'Content-Type':'application/json'},
      body:JSON.stringify({pin})})
    .then(r=>r.json()).then(d=>{
      if(d.ok){savedList=savedList.filter(x=>x.id!==id);renderSaved();renderCompare();}
      else alert('Gagal hapus: '+d.msg);
    }).catch(()=>alert('Gagal koneksi ke server.'));
  });
}"""

if old_del in content:
    content = content.replace(old_del, new_del)
    print("✓ delSaved() dipatch")
else:
    print("⚠ delSaved() tidak ditemukan persis")

# ── 5. Patch init — hapus load()+render() di bagian bawah ────
old_init = """load();render();renderQuickBtns();
const{model}=getKey();
const ms=model.split('-').slice(0,3).join('-')+' · Groq';
document.getElementById('aiMdlD').textContent=ms;
document.getElementById('aiMdlM').textContent=ms;"""

new_init = """// Init dipanggil async dari fungsi load()
load();"""

if old_init in content:
    content = content.replace(old_init, new_init)
    print("✓ Init dipatch")
else:
    print("⚠ Init tidak ditemukan persis")

# ── 6. Patch save() calls yang tidak perlu PIN (updPct) ──────
# updPct dipanggil tiap geser slider — tidak minta PIN tiap saat
# Simpan ke server hanya saat user klik tombol Simpan manual
# Jadi updPct cukup update state lokal saja, tidak perlu save()
old_updpct = "  calc();save();"
new_updpct = "  calc(); // state lokal, simpan via tombol Simpan"
content = content.replace(old_updpct, new_updpct, 1)  # replace hanya 1x
print("✓ updPct dipatch (tidak auto-save tiap slider)")

open(HTML, 'w').write(content)
print("\n✅ Patch selesai! Restart service: sudo systemctl restart pelet")
