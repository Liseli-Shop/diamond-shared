from flask import Flask, request, jsonify
import os, json, threading

app = Flask(__name__)
@app.after_request
def no_cache(resp):
    resp.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
    resp.headers["Pragma"] = "no-cache"
    return resp
DATA_FILE = "diamond_shared.json"
lock = threading.Lock()

def load_shared():
    if not os.path.exists(DATA_FILE):
        return None
    try:
        with open(DATA_FILE, "r") as f:
            return json.load(f)
    except:
        return None

def save_shared(data):
    with lock:
        with open(DATA_FILE, "w") as f:
            json.dump(data, f)

@app.route("/api/data", methods=["GET"])
def get_data():
    return jsonify({"data": load_shared()})

@app.route("/api/data", methods=["POST"])
def post_data():
    j = request.get_json(force=True, silent=True) or {}
    if j.get("data") is not None:
        save_shared(j.get("data"))
        return jsonify({"ok": True})
    return jsonify({"ok": False}), 400

@app.route("/")
def home():
    with open("index.html", "r", encoding="utf-8") as f:
        html = f.read()
    sync = """
<script>
// ===== V3 - SHARED + STAY LOGGED IN =====
(function(){
  const KEY='diamond';
  const SESS='__v3_session';

  // 1. SAVE LOGIN when user logs in
  // Watch for password field - when Login is clicked, remember it
  document.addEventListener('click', function(e){
    const btn = e.target.closest('button');
    if(btn && /login|sign in/i.test(btn.textContent)){
      const inputs = [...document.querySelectorAll('input')];
      const userIn = inputs.find(i=>i.type==='text' || i.placeholder.toLowerCase().includes('user') || i.placeholder.toLowerCase().includes('name'));
      const passIn = inputs.find(i=>i.type==='password');
      if(userIn && passIn && userIn.value && passIn.value){
        sessionStorage.setItem(SESS, JSON.stringify({u:userIn.value, p:passIn.value}));
      }
    }
  }, true);

  // Also save when we see "ADMIN -" / "TREASURER -" header appear
  setInterval(()=>{
    const txt = document.body.innerText || '';
    const m = txt.match(/(ADMIN|TREASURER|MEMBER)\\s*-\\s*(\\w+)/);
    if(m && sessionStorage.getItem(SESS)){
      // already saved, keep it
    }
  }, 2000);

  // 2. AUTO-LOGIN after a sync reload
  function tryAutoLogin(){
    const saved = sessionStorage.getItem(SESS);
    if(!saved) return;
    // If already logged in (we see Logout button), don't do anything
    if(document.body.innerText.includes('Logout') || document.body.innerText.includes('LOGOUT')) return;
    const cred = JSON.parse(saved);
    const inputs = [...document.querySelectorAll('input')];
    const userIn = inputs.find(i=>i.type==='text' || i.placeholder.toLowerCase().includes('user'));
    const passIn = inputs.find(i=>i.type==='password');
    const btn = [...document.querySelectorAll('button')].find(b=>/login|sign in/i.test(b.textContent));
    if(userIn && passIn && btn){
      userIn.value = cred.u;
      userIn.dispatchEvent(new Event('input',{bubbles:true}));
      userIn.dispatchEvent(new Event('change',{bubbles:true}));
      passIn.value = cred.p;
      passIn.dispatchEvent(new Event('input',{bubbles:true}));
      passIn.dispatchEvent(new Event('change',{bubbles:true}));
      // Small delay so React / JS picks up values
      setTimeout(()=>btn.click(), 300);
    }
  }
  // Try auto-login on load, and again after 1 sec (in case form renders late)
  setTimeout(tryAutoLogin, 500);
  setTimeout(tryAutoLogin, 1500);

  // 3. CLEAR session on Logout
  document.addEventListener('click', function(e){
    const btn = e.target.closest('button');
    if(btn && /logout/i.test(btn.textContent)){
      sessionStorage.removeItem(SESS);
    }
  }, true);

  // 4. SYNC - save to server on every save
  const origSet = localStorage.setItem.bind(localStorage);
  localStorage.setItem = function(k,v){
    origSet(k,v);
    if(k===KEY){
      try{ fetch('/api/data',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({data:JSON.parse(v)})}).catch(()=>{}); }catch(e){}
    }
  };

  // 5. POLL every 5 sec - if new data, reload (auto-login will bring you back!)
  setInterval(()=>{
    fetch('/api/data').then(r=>r.json()).then(j=>{
      if(j.data){
        const server = JSON.stringify(j.data);
        if(localStorage.getItem(KEY) !== server){
          localStorage.setItem(KEY, server);
          // reload - V3 will auto-login you
          location.reload();
        }
      }
    }).catch(()=>{});
  }, 5000);

  // 6. First load - get shared data
  fetch('/api/data').then(r=>r.json()).then(j=>{
    if(j.data){
      const server = JSON.stringify(j.data);
      if(localStorage.getItem(KEY) !== server && !sessionStorage.getItem('__v3_first')){
        sessionStorage.setItem('__v3_first','1');
        localStorage.setItem(KEY, server);
        location.reload();
      }
    }
  }).catch(()=>{});
})();
</script>
</body>
"""
    if "</body>" in html:
        html = html.replace("</body>", sync)
    else:
        html += sync
    return html

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=10000)
