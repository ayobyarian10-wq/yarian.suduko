from flask import Flask, request, jsonify
from copy import deepcopy

app = Flask(__name__)

PUZZLES = [
[[5,3,0,0,7,0,0,0,0],[6,0,0,1,9,5,0,0,0],[0,9,8,0,0,0,0,6,0],
 [8,0,0,0,6,0,0,0,3],[4,0,0,8,0,3,0,0,1],[7,0,0,0,2,0,0,0,6],
 [0,6,0,0,0,0,2,8,0],[0,0,0,4,1,9,0,0,5],[0,0,0,0,8,0,0,7,9]],
[[0,0,0,2,6,0,7,0,1],[6,8,0,0,7,0,0,9,0],[1,9,0,0,0,4,5,0,0],
 [8,2,0,1,0,0,0,4,0],[0,0,4,6,0,2,9,0,0],[0,5,0,0,0,3,0,2,8],
 [0,0,9,3,0,0,0,7,4],[0,4,0,0,5,0,0,3,6],[7,0,3,0,1,8,0,0,0]]
]

def peers(r,c):
    s={(r,j) for j in range(9) if j!=c}|{(i,c) for i in range(9) if i!=r}
    return s|{(i,j) for i in range(r//3*3,r//3*3+3)
              for j in range(c//3*3,c//3*3+3) if (i,j)!=(r,c)}
PEERS={(r,c):peers(r,c) for r in range(9) for c in range(9)}
DIGITS=set(range(1,10))

def valid(g):
    if not isinstance(g,list) or len(g)!=9 or any(not isinstance(row,list) or len(row)!=9 for row in g): return False
    if any(type(v)!=int or v<0 or v>9 for row in g for v in row): return False
    units=[g[r] for r in range(9)]+[[g[r][c] for r in range(9)] for c in range(9)]
    units += [[g[r][c] for r in range(br,br+3) for c in range(bc,bc+3)]
              for br in (0,3,6) for bc in (0,3,6)]
    return all(len([v for v in u if v])==len(set(v for v in u if v)) for u in units)

def solve_csp(g):
    stats={"assignments":0,"backtracks":0}
    def domain(cell):
        r,c=cell
        return DIGITS-{g[a][b] for a,b in PEERS[cell] if g[a][b]}
    def search():
        empty=[(r,c) for r in range(9) for c in range(9) if not g[r][c]]
        if not empty: return True
        ds={p:domain(p) for p in empty}
        cell=min(empty,key=lambda p:len(ds[p])) # MRV
        if not ds[cell]:
            stats["backtracks"]+=1
            return False
        def impact(v):
            return sum(v in ds.get(p,domain(p)) and not g[p[0]][p[1]] for p in PEERS[cell])
        for v in sorted(ds[cell],key=impact): # LCV
            stats["assignments"]+=1
            r,c=cell; g[r][c]=v
            # Forward checking: every unassigned peer must retain a value
            failed=any(not domain(p) for p in PEERS[cell] if not g[p[0]][p[1]])
            if not failed and search(): return True
            g[r][c]=0
        stats["backtracks"]+=1
        return False
    return search(),stats

PAGE = r"""<!doctype html><html lang="fa" dir="rtl"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>Sudoku AI</title>
<style>
*{box-sizing:border-box}body{margin:0;background:#f2f6fb;color:#182b40;font-family:Tahoma,Arial,sans-serif}
main{max-width:1050px;margin:30px auto;padding:15px}header{display:flex;justify-content:space-between;align-items:center;gap:15px;margin-bottom:20px}
h1{margin:0;color:#173a5e}h1 span{color:#2878c8}.sub{color:#6b7c8f;font-size:14px}
.tag{background:#e1effd;color:#245a8d;padding:10px 15px;border-radius:30px;font-size:13px}
.layout{display:grid;grid-template-columns:1.4fr .8fr;gap:18px}.card{background:white;border:1px solid #e1e9f1;border-radius:18px;padding:20px;box-shadow:0 10px 30px #233b550d}
.stats{display:flex;justify-content:space-around;text-align:center;color:#718096;font-size:12px;margin-bottom:15px}.stats b{display:block;color:#173a5e;font-size:18px;margin-top:5px}
#board{width:min(100%,520px);aspect-ratio:1;display:grid;grid-template-columns:repeat(9,1fr);margin:auto;border:2px solid #173a5e}
.cell{border:0;border-left:1px solid #d4dfeb;border-top:1px solid #d4dfeb;background:white;color:#182b40;font-size:clamp(14px,2.5vw,22px);font-weight:bold;cursor:pointer}
.cell:nth-child(9n){border-left:0}.cell:nth-child(n+73){border-top:0}
.cell:nth-child(3n):not(:nth-child(9n)){border-left:2px solid #173a5e}
.cell:nth-child(n+19):nth-child(-n+27),.cell:nth-child(n+46):nth-child(-n+54){border-bottom:2px solid #173a5e}
.fixed{background:#edf5fd;color:#205d96}.selected{background:#cde6ff!important;outline:2px solid #2878c8;outline-offset:-2px}
.error{background:#ffe5e7!important;color:#c43c4a}.pad{display:grid;grid-template-columns:repeat(5,1fr);gap:7px;max-width:520px;margin:15px auto}
button{font-family:inherit;cursor:pointer}.pad button{border:1px solid #d6e4f2;background:#f4f8fc;border-radius:9px;padding:10px;color:#245a8d;font-weight:bold}
.actions{display:flex;gap:8px;flex-wrap:wrap}.actions button{flex:1;min-width:110px;border:0;border-radius:10px;padding:12px;font-weight:bold}
.primary{background:#2878c8;color:white}.secondary{background:#e7f1fb;color:#245a8d}.ghost{background:#eef1f5;color:#536579}
#status{min-height:24px;font-size:13px;color:#536579;margin:14px 0 0}.ok{color:#16835d!important}.bad{color:#c43c4a!important}
aside h2{margin-top:0}li{line-height:2;color:#5d6e80;font-size:14px}.note{background:#eff7ff;padding:13px;border-radius:12px;color:#42698e;font-size:13px;line-height:1.9;margin-top:20px}
footer{text-align:center;color:#91a0af;font-size:12px;margin:20px}
@media(max-width:760px){.layout{grid-template-columns:1fr}header{display:block}.tag{display:inline-block;margin-top:12px}.card{padding:13px}}
</style></head><body><main>
<header><div><p style="color:#2878c8;font-size:13px">پروژه هوش مصنوعی · CSP</p>
<h1>سودوکو <span>هوشمند</span></h1><p class="sub">بازی کن، پاسخ را بررسی کن یا حل را به هوش مصنوعی بسپار.</p></div>
<div class="tag">Backtracking · MRV · LCV</div></header>
<div class="layout"><section class="card">
<div class="stats"><div>زمان<b id="timer">۰۰:۰۰</b></div><div>حرکت‌ها<b id="moves">۰</b></div><div>سطح<b id="level">آسان</b></div></div>
<div id="board"></div><div class="pad" id="pad">
<button data-v="1">۱</button><button data-v="2">۲</button><button data-v="3">۳</button><button data-v="4">۴</button><button data-v="5">۵</button>
<button data-v="6">۶</button><button data-v="7">۷</button><button data-v="8">۸</button><button data-v="9">۹</button><button data-v="0">پاک‌کردن</button></div>
<div class="actions"><button class="secondary" id="check">بررسی پاسخ</button><button class="primary" id="solve">حل با هوش مصنوعی</button><button class="ghost" id="new">بازی جدید</button></div>
<p id="status">یک خانه خالی را انتخاب کن و عدد وارد کن.</p></section>
<aside class="card"><h2>راهنمای بازی</h2><ul><li>در هر سطر، ستون و مربع ۳×۳ اعداد ۱ تا ۹ تکرار نمی‌شوند.</li>
<li>خانه‌های آبی اعداد اولیه و غیرقابل‌تغییر هستند.</li><li>خانه را انتخاب کن و با صفحه اعداد یا کیبورد مقدار بده.</li></ul>
<div class="note"><b>موتور هوش مصنوعی</b><br>این بازی از CSP، الگوریتم Backtracking، انتخاب متغیر MRV، ترتیب مقدار LCV و Forward Checking استفاده می‌کند.</div></aside></div>
<footer>Sudoku AI · Python + Flask</footer></main>
<script>
let g=[],initial=[],sel=null,level=0,moves=0,secs=0,tick;
const fa=n=>String(n).replace(/\d/g,d=>"۰۱۲۳۴۵۶۷۸۹"[d]);
const status=(s,k="")=>{let e=document.getElementById("status");e.textContent=s;e.className=k};
async function fresh(){let d=await (await fetch("/api/new?level="+level)).json();g=d.puzzle;initial=g.map(r=>r.slice());sel=null;moves=0;secs=0;
document.getElementById("moves").textContent=fa(0);document.getElementById("level").textContent=level?"متوسط":"آسان";
clearInterval(tick);tick=setInterval(()=>{secs++;document.getElementById("timer").textContent=fa(String(Math.floor(secs/60)).padStart(2,"0"))+":"+fa(String(secs%60).padStart(2,"0"))},1000);draw();status("یک خانه خالی را انتخاب کن و عدد وارد کن.")}
function conflicts(){let bad=new Set();for(let r=0;r<9;r++)for(let c=0;c<9;c++){let v=g[r][c];if(!v)continue;
for(let k=0;k<9;k++){if(k!==c&&g[r][k]===v){bad.add(r+","+c);bad.add(r+","+k)}if(k!==r&&g[k][c]===v){bad.add(r+","+c);bad.add(k+","+c)}}
for(let i=Math.floor(r/3)*3;i<Math.floor(r/3)*3+3;i++)for(let j=Math.floor(c/3)*3;j<Math.floor(c/3)*3+3;j++)if((i!==r||j!==c)&&g[i][j]===v){bad.add(r+","+c);bad.add(i+","+j)}}return bad}
function draw(){let b=document.getElementById("board");b.innerHTML="";let bad=conflicts();for(let r=0;r<9;r++)for(let c=0;c<9;c++){let x=document.createElement("button");x.className="cell";x.textContent=g[r][c]?fa(g[r][c]):"";
if(initial[r][c])x.classList.add("fixed");if(sel&&sel[0]===r&&sel[1]===c)x.classList.add("selected");if(bad.has(r+","+c))x.classList.add("error");
x.onclick=()=>{sel=[r,c];draw()};b.appendChild(x)}}
function put(v){if(!sel){status("ابتدا یک خانه خالی انتخاب کن.");return}let [r,c]=sel;if(initial[r][c]){status("خانه‌های اولیه قابل تغییر نیستند.","bad");return}
if(g[r][c]!==v){g[r][c]=v;moves++;document.getElementById("moves").textContent=fa(moves)}draw();status("عدد ثبت شد.")}
document.getElementById("pad").onclick=e=>{let b=e.target.closest("button[data-v]");if(b)put(+b.dataset.v)};
document.addEventListener("keydown",e=>{if(e.key>="1"&&e.key<="9")put(+e.key);if(["0","Backspace","Delete"].includes(e.key))put(0)});
document.getElementById("check").onclick=async()=>{let d=await(await fetch("/api/check",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({grid:g})})).json();draw();status(d.message,d.complete&&d.valid?"ok":d.valid?"":"bad")};
document.getElementById("solve").onclick=async()=>{let b=document.getElementById("solve");b.disabled=true;b.textContent="در حال حل...";
try{let res=await fetch("/api/solve",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({grid:g})}),d=await res.json();
if(!res.ok||!d.solved){status(d.message,"bad");return}g=d.grid;draw();clearInterval(tick);status(d.message+" تلاش: "+fa(d.stats.assignments)+" | بازگشت: "+fa(d.stats.backtracks),"ok")}
catch(e){status("ارتباط با سرور برقرار نشد.","bad")}finally{b.disabled=false;b.textContent="حل با هوش مصنوعی"}};
document.getElementById("new").onclick=()=>{level=(level+1)%2;fresh()};fresh();
</script></body></html>"""

@app.get("/")
def home():
    return PAGE

@app.get("/api/new")
def new():
    try: level=int(request.args.get("level",0))%len(PUZZLES)
    except ValueError: level=0
    return jsonify({"puzzle":deepcopy(PUZZLES[level]),"level":level})

@app.post("/api/check")
def check():
    g=(request.get_json(silent=True) or {}).get("grid")
    if not valid(g): return jsonify({"valid":False,"complete":False,"message":"در سطر، ستون یا مربع ۳×۳ تعارض وجود دارد."})
    if any(0 in row for row in g): return jsonify({"valid":True,"complete":False,"message":"تا اینجا تعارضی نیست؛ هنوز خانه خالی وجود دارد."})
    return jsonify({"valid":True,"complete":True,"message":"آفرین! جدول کامل و معتبر است."})

@app.post("/api/solve")
def solve():
    g=(request.get_json(silent=True) or {}).get("grid")
    if not valid(g): return jsonify({"solved":False,"message":"جدول ورودی تعارض دارد؛ ابتدا آن را اصلاح کن."}),400
    work=deepcopy(g); ok,stats=solve_csp(work)
    return jsonify({"solved":ok,"grid":work if ok else None,"stats":stats,
                    "message":"هوش مصنوعی جدول را حل کرد." if ok else "برای این جدول راه‌حلی پیدا نشد."})

if __name__ == "__main__":
    import os
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)
