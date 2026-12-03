from flask import Flask, send_from_directory, request, jsonify
import os, json, threading

app = Flask(__name__)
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
    data = load_shared()
    return jsonify({"data": data})

@app.route("/api/data", methods=["POST"])
def post_data():
    j = request.get_json(force=True, silent=True) or {}
    data = j.get("data")
    if data is not None:
        save_shared(data)
        return jsonify({"ok": True})
    return jsonify({"ok": False}), 400

@app.route("/")
def home():
    # Serve your original index.html + inject V2 SYNC script
    with open("index.html", "r", encoding="utf-8") as f:
        html = f.read()
    sync = """
<script>
// ===== V2 SHARED SYNC =====
(function(){
  const KEY='diamond';
  // 1. On load, get shared data from server
  fetch('/api/data').then(r=>r.json()).then(j=>{
    if(j.data){
      const server = JSON.stringify(j.data);
      const local = localStorage.getItem(KEY);
      if(local !== server){
        localStorage.setItem('__v2_syncing','1');
        localStorage.setItem(KEY, server);
        location.reload();
      }
    }
  }).catch(()=>{});
  // 2. Every time app saves, also save to server
  const origSet = localStorage.setItem.bind(localStorage);
  localStorage.setItem = function(k,v){
    origSet(k,v);
    if(k===KEY && localStorage.getItem('__v2_syncing')!=='1'){
      fetch('/api/data',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({data:JSON.parse(v)})}).catch(()=>{});
    }
    if(localStorage.getItem('__v2_syncing')==='1') localStorage.removeItem('__v2_syncing');
  };
  // 3. Auto-refresh every 30 sec to get other people's changes
  setInterval(()=>{
    fetch('/api/data').then(r=>r.json()).then(j=>{
      if(j.data){
        const server = JSON.stringify(j.data);
        if(localStorage.getItem(KEY) !== server){
          localStorage.setItem(KEY, server);
          location.reload();
        }
      }
    }).catch(()=>{});
  }, 30000);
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
