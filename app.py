import os,re,secrets,sqlite3
from functools import wraps
from flask import Flask,render_template as page,request,redirect,session,abort,flash,g,Response
from jinja2 import DictLoader
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from werkzeug.security import generate_password_hash as hashpw,check_password_hash as checkpw
from werkzeug.middleware.proxy_fix import ProxyFix


# ================= DATABASE =================
BASE=os.path.dirname(os.path.abspath(__file__))
DB=os.environ.get('DB_PATH') or os.path.join(BASE,'skillbaaz.db')
def db():
    if 'db' not in g:
        g.db=sqlite3.connect(DB); g.db.row_factory=sqlite3.Row
    return g.db
def close_db(e=None):
    d=g.pop('db',None)
    if d: d.close()
def init_db():
    c=sqlite3.connect(DB)
    c.executescript('''
    CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY,name TEXT,email TEXT UNIQUE,phone TEXT UNIQUE,pw TEXT,skill TEXT,created TEXT DEFAULT CURRENT_TIMESTAMP);
    CREATE TABLE IF NOT EXISTS orders(id INTEGER PRIMARY KEY,user_id INTEGER,service TEXT,plan TEXT,details TEXT,status TEXT DEFAULT 'new',created TEXT DEFAULT CURRENT_TIMESTAMP);''')
    c.execute('CREATE TABLE IF NOT EXISTS ratings(user_id INTEGER PRIMARY KEY,name TEXT,stars INTEGER,service INTEGER,text TEXT)')
    c.commit(); c.close()

# ================= PAGES (templates) =================
TEMPLATES={'admin.html': '{% extends "base.html" %}{% block body %}\n<h2>Members ({{ users|length }})</h2><div class="wrap"><table><tr><th>Naam</th><th>Email</th><th>Phone</th><th>Skill</th></tr>{% for u in users %}<tr><td>{{u.name}}</td><td>{{u.email}}</td><td>{{u.phone or \'\'}}</td><td>{{u.skill}}</td></tr>{% endfor %}</table></div>\n<h2>Orders ({{ orders|length }})</h2><div class="wrap"><table>{% for o in orders %}<tr><td>{{o.name}}<br>{{o.email}}</td><td>{{o.service}}, {{o.plan}}<br>{{o.details}}</td><td>{% if o.status==\'done\' %}Done{% else %}<form method="post" action="/admin/done/{{o.id}}"><input type="hidden" name="_csrf" value="{{ csrf() }}"><button>Done</button></form>{% endif %}</td></tr>{% endfor %}</table></div>\n<h2>Ratings</h2>{% for r in ratings %}<div class="card">{{ r.stars }} ★ {{ r.name }}: {{ r.text }}</div>{% endfor %}\n<form method="post" action="/logout"><input type="hidden" name="_csrf" value="{{ csrf() }}"><button>Logout</button></form>\n{% endblock %}\n', 'admin_login.html': '{% extends "base.html" %}{% block body %}\n<div class="box"><h2>Admin Login</h2><form method="post"><input type="hidden" name="_csrf" value="{{ csrf() }}"><input type="password" name="password" required><button>Login</button></form></div>\n{% endblock %}\n', 'base.html': '<!doctype html><html lang="hi"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>SkillBaaz</title><link rel="stylesheet" href="/static/style.css"></head>\n<body><main>{% for m in get_flashed_messages() %}<p class="msg">{{ m }}</p>{% endfor %}{% block body %}{% endblock %}\n<p><a href="/terms">Terms</a> · <a href="/privacy">Privacy</a></p></main>\n<div id="ck" hidden>Hum sirf zaroori (login/security) cookies use karte hain. <button onclick="localStorage.ck=1;ck.hidden=true">Theek hai</button></div>\n<script>ck.hidden=!!localStorage.ck</script><button id="lg" style="position:fixed;top:10px;right:10px;z-index:9"></button>\n<script>const D={"Jaankari sahi bharo (password 8+ akshar)": ["जानकारी सही भरो (पासवर्ड 8+ अक्षर)", "Enter valid details (password 8+ characters)"], "Account ban gaya, ab login karo": ["अकाउंट बन गया, अब लॉगिन करो", "Account created, now log in"], "Email ya phone pehle se hai": ["ईमेल या फ़ोन पहले से है", "Email or phone already exists"], "Email, phone ya password galat hai": ["ईमेल, फ़ोन या पासवर्ड गलत है", "Wrong email, phone or password"], "Order mil gaya!": ["ऑर्डर मिल गया!", "Order received!"], "Galat password": ["गलत पासवर्ड", "Wrong password"], "Terms": ["शर्तें", "Terms"], "Privacy": ["प्राइवेसी", "Privacy"], "Hum sirf zaroori (login/security) cookies use karte hain.": ["हम सिर्फ़ ज़रूरी (लॉगिन/सुरक्षा) कुकीज़ इस्तेमाल करते हैं।", "We only use essential (login/security) cookies."], "Theek hai": ["ठीक है", "OK"], "Skill dikhao,": ["स्किल दिखाओ,", "Show your skill,"], "kaam pao.": ["काम पाओ।", "get work."], "Editing": ["एडिटिंग", "Editing"], "Promotion": ["प्रमोशन", "Promotion"], "Web Development": ["वेब डेवलपमेंट", "Web Development"], "Reel, YouTube aur ad video": ["रील, यूट्यूब और ऐड वीडियो", "Reels, YouTube and ad videos"], "Branding aur advertisement": ["ब्रांडिंग और विज्ञापन", "Branding and advertising"], "Business ki website": ["बिज़नेस की वेबसाइट", "Websites for businesses"], "Community": ["कम्युनिटी", "Community"], "Editors, promoters aur developers, sab ek saath. Aap bhi member ho.": ["एडिटर, प्रमोटर और डेवलपर, सब एक साथ। आप भी मेंबर हो।", "Editors, promoters and developers together. You are a member too."], "Order karo": ["ऑर्डर करो", "Place an order"], "Subscription": ["सब्सक्रिप्शन", "Subscription"], "Pay per work": ["काम के हिसाब से", "Pay per work"], "Kaam ki detail": ["काम की जानकारी", "Work details"], "Bhejo": ["भेजो", "Send"], "Logout": ["लॉगआउट", "Log out"], "Account delete": ["अकाउंट हटाओ", "Delete account"], "SkillBaaz Login": ["स्किलबाज़ लॉगिन", "SkillBaaz Login"], "Email": ["ईमेल", "Email"], "Phone": ["फ़ोन", "Phone"], "Phone number": ["फ़ोन नंबर", "Phone number"], "Facebook": ["फेसबुक", "Facebook"], "Password": ["पासवर्ड", "Password"], "Login": ["लॉगिन", "Log in"], "Naya account banao": ["नया अकाउंट बनाओ", "Create new account"], "Sign up": ["साइन अप", "Sign up"], "Naam": ["नाम", "Name"], "Phone (optional)": ["फ़ोन (वैकल्पिक)", "Phone (optional)"], "Aapki skill": ["आपकी स्किल", "Your skill"], "Password (8+)": ["पासवर्ड (8+)", "Password (8+)"], "Account banao": ["अकाउंट बनाओ", "Create account"], "Admin Login": ["एडमिन लॉगिन", "Admin Login"], "Members": ["मेंबर्स", "Members"], "Orders": ["ऑर्डर", "Orders"], "Skill": ["स्किल", "Skill"], "Done": ["पूरा हुआ", "Done"]};\nlet L=localStorage.lang||\'hi\';\nfunction t(s){const k=s.trim(),m=k.match(/^(.*?)( \\(\\d+\\))?$/),v=D[k]?[D[k],\'\']:D[m[1]]?[D[m[1]],m[2]||\'\']:null;return v?s.replace(k,()=>v[0][L==\'hi\'?0:1]+v[1]):s}\nfunction tr(){document.documentElement.dataset.l=L;lg.textContent=L==\'hi\'?\'English\':\'हिंदी\';\nconst w=document.createTreeWalker(document.querySelector(\'main\').parentNode,NodeFilter.SHOW_TEXT);let n;\nwhile(n=w.nextNode()){if(/SCRIPT|STYLE/.test(n.parentNode.nodeName)||n.parentNode==lg)continue;n._o??=n.nodeValue;n.nodeValue=t(n._o)}\ndocument.querySelectorAll(\'[placeholder]\').forEach(e=>{e._o||=e.placeholder;e.placeholder=t(e._o)})}\nlg.onclick=()=>{L=L==\'hi\'?\'en\':\'hi\';localStorage.lang=L;tr()};tr();</script></body></html>\n', 'index.html': '<!doctype html><html lang="hi"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">\n<title>SkillBaaz</title>\n<meta name="claude:search" content="SkillBaaz is a prototype site for a skill community for small businesses and creators. Visitors pick a service card that flies down the page, and can leave a star rating. Animated, Hindi and English.">\n<link href="https://fonts.googleapis.com/css2?family=Archivo+Black&family=Inter:wght@400;700&display=swap" rel="stylesheet">\n<style>\n:root{--f:#ab9ac4;--ink:#1c1a1f;--cream:#f0e8e0;box-sizing:border-box;padding-bottom:env(safe-area-inset-bottom,0px)}*{box-sizing:border-box;margin:0}\nbody{font:16px/1.6 Inter,sans-serif;background:var(--cream);color:var(--ink);overflow-x:hidden}\nh1,h2,h3,.d{font-family:\'Archivo Black\',Impact,sans-serif;line-height:1.1;font-weight:400}\nsection{position:relative;padding:60px 6vw}button{font:inherit;cursor:pointer;border:0;border-radius:40px;padding:10px 20px;background:var(--ink);color:#fff}\n#hero,#in{background:var(--f);transition:background .6s}\n#hero{height:100vh;min-height:620px;padding:0;text-align:center;overflow:hidden}\n#rv{position:absolute;inset:0;clip-path:circle(0 at 50% 40%)}\n#lang{position:absolute;right:16px;top:calc(14px + env(safe-area-inset-top,0px));z-index:9}\n#brand{position:absolute;left:16px;top:20px;z-index:2}\n#arc{position:absolute;left:50%;top:40%;perspective:900px;touch-action:pan-y}\n.card{position:absolute;width:190px;height:360px;margin:-180px -95px;border-radius:14px;color:var(--ink);display:flex;flex-direction:column;align-items:center;justify-content:center;gap:14px;padding:16px;text-align:center;box-shadow:0 20px 34px #281c3c55;border-block:18px dashed #fff8;transition:transform .7s cubic-bezier(.25,.75,.2,1),opacity .5s}\n.card i{font-size:74px;font-style:normal}\n#ttl{position:absolute;left:0;right:0;bottom:120px;font-size:clamp(28px,8vw,80px);padding:0 10px}\n#ttl span{display:inline-block;white-space:pre;animation:up .6s both cubic-bezier(.22,1,.36,1)}@keyframes up{from{transform:translateY(100%);opacity:0}}\n#nav{position:absolute;left:0;right:0;bottom:50px;display:flex;gap:10px;justify-content:center}\n#in{min-height:260vh;padding-top:0}#pin{position:sticky;top:0;height:100vh;display:grid;place-items:center;align-content:center;gap:24px;text-align:center}\n#flip{width:190px;height:360px;position:relative;z-index:2}#flip .card{left:95px;top:180px;transition:transform .7s}\n.bit{position:absolute;font-size:34px;left:50%;top:50%}\n#step{max-width:380px;background:#fffc;border-radius:16px;padding:16px;min-height:110px}\n.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(210px,1fr));gap:16px;margin-top:24px}\n.tile{background:#fff;border-radius:16px;padding:20px;border-top:12px solid;transition:transform .4s}.tile.on{transform:translateY(-12px) scale(1.04);box-shadow:0 18px 30px #0002}\n#stars button{background:none;color:#b8aea4;font-size:40px;padding:0 4px}#stars button.on{color:#e8920c}\ninput,textarea,select{width:100%;padding:12px;margin:6px 0;border:1px solid #c9bfb5;border-radius:10px;font:inherit;background:#fff;color:var(--ink)}\n.box{max-width:520px}.rev{background:#fff;border-radius:12px;padding:14px;margin-top:10px;overflow-wrap:anywhere}\n@media(prefers-reduced-motion:reduce){*{transition:none!important;animation:none!important}}\n</style></head><body>\n<section id="hero"><div id="rv"></div><b id="brand" class="d">SkillBaaz</b><button id="lang"></button>\n<div id="arc"></div><h1 id="ttl" aria-live="polite"></h1>\n<div id="nav"><button id="prev" aria-label="Previous">←</button><button id="go"></button><button id="next" aria-label="Next">→</button></div></section>\n<section id="in"><div id="pin"><h2 data-k="inside"></h2><div id="flip"></div><div id="step"></div></div></section>\n<section id="shop"><h2 data-k="shop"></h2><div class="grid" id="grid"></div></section>\n<section id="trust"><h2 data-k="trust"></h2><div class="grid" id="tg"></div></section>\n<section id="rate"><div class="box"><h2 data-k="rate"></h2><p id="avg"></p>\n<div id="stars" role="group" aria-label="Rating"></div><input id="nm" maxlength="40"><select id="sv"></select><textarea id="tx" maxlength="300" rows="3"></textarea>\n<button id="send"></button><p id="msg" role="status"></p><div id="list"></div></div></section>\n<section id="acc"><div class="box">{% for m in get_flashed_messages() %}<p>{{ m }}</p>{% endfor %}\n<h2>Order</h2><form id="order" method="post" action="/order"><input type="hidden" name="_csrf" value="{{ csrf() }}">\n<select name="service"><option>Editing</option><option>Promotion</option><option>Web Development</option></select>\n<select name="plan"><option>Subscription</option><option>Pay per work</option></select>\n<textarea name="details" maxlength="500" placeholder="Work details / काम की जानकारी"></textarea><button>Order</button></form>\n<form method="post" action="/logout"><input type="hidden" name="_csrf" value="{{ csrf() }}"><p><button>Logout</button></p></form>\n<form method="post" action="/delete-account" onsubmit="return confirm(\'Delete account? / अकाउंट हटाएँ?\')"><input type="hidden" name="_csrf" value="{{ csrf() }}"><button>Delete account</button></form>\n<p><a href="/terms">Terms</a> <a href="/privacy">Privacy</a></p></div></section>\n<script>\nconst S=[[\'🎬\',\'#d1ad6c\',\'एडिटिंग\',\'Editing\',\'रील, यूट्यूब और ऐड वीडियो\',\'Reels, YouTube and ad videos\'],\n[\'📣\',\'#d396a7\',\'प्रमोशन\',\'Promotion\',\'विज्ञापन और सोशल मीडिया\',\'Ads and social media\'],\n[\'💻\',\'#94bdb4\',\'वेब डेवलपमेंट\',\'Web Development\',\'बिज़नेस की वेबसाइट\',\'Websites for businesses\'],\n[\'🎨\',\'#ab9ac4\',\'ब्रांडिंग\',\'Branding\',\'लोगो, पोस्टर और पहचान\',\'Logo, posters and identity\'],\n[\'🤝\',\'#b79474\',\'कम्युनिटी\',\'Community\',\'सीखो, जुड़ो, काम पाओ\',\'Learn, join, get work\']];\nconst T={hi:{inside:\'अंदर क्या है\',shop:\'हमारी सर्विस\',trust:\'भरोसा कैसे बनाएँगे\',rate:\'रेटिंग दो\',go:\'इसे चुनो\',send:\'रेटिंग भेजो\',nm:\'आपका नाम\',tx:\'अपना अनुभव लिखो\',none:\'अभी कोई रेटिंग नहीं। पहली रेटिंग आप दो।\',need:\'नाम भरो और स्टार चुनो।\',ok:\'रेटिंग जुड़ गई।\',demo:\' (डेमो: सिर्फ़ इस फ़ोन पर सेव)\',\nsteps:[\'आप अपना काम बताते हो।\',\'कीमत पहले तय होती है: सब्सक्रिप्शन या हर काम के हिसाब से।\',\'कम्युनिटी का स्किल वाला मेंबर काम करता है।\',\'आप काम देखकर रेटिंग देते हो।\'],\ntr:[[\'साफ़ कीमत\',\'काम शुरू होने से पहले कीमत बताई जाएगी।\'],[\'असली रेटिंग\',\'कोई नकली रिव्यू नहीं।\'],[\'डेटा सुरक्षा\',\'आपका डेटा बेचा नहीं जाएगा।\'],[\'शिकायत सुनवाई\',\'हर शिकायत के लिए एक तय संपर्क होगा।\']]},\nen:{inside:\'What’s inside\',shop:\'Our services\',trust:\'How we earn your trust\',rate:\'Rate us\',go:\'Pick this\',send:\'Send rating\',nm:\'Your name\',tx:\'Share your experience\',none:\'No ratings yet. Be the first.\',need:\'Enter your name and pick stars.\',ok:\'Rating added.\',demo:\' (demo: saved on this phone only)\',\nsteps:[\'You tell us the work.\',\'Price is agreed first: subscription or pay per work.\',\'A skilled community member does the work.\',\'You check it and rate it.\'],\ntr:[[\'Clear price\',\'You see the price before work starts.\'],[\'Real ratings\',\'No fake reviews.\'],[\'Data safety\',\'Your data is not sold.\'],[\'Complaints\',\'A named contact for every complaint.\']]}};\nconst $=id=>document.getElementById(id);const C=\'{{ csrf() }}\';let L=localStorage.lang||\'hi\',at=0,stars=0,step=-1,R={{ ratings|tojson }};\nconst nm=i=>S[i][L==\'hi\'?2:3],ds=i=>S[i][L==\'hi\'?4:5],mod=n=>(n%5+5)%5;\nconst card=i=>`<i>${S[i][0]}</i><h3>${nm(i)}</h3><small>SkillBaaz</small>`;\nS.forEach((s,i)=>{const c=document.createElement(\'div\');c.className=\'card\';c.style.background=s[1];c.onclick=()=>{let k=mod(i-mod(at)+2)-2;move(k)};$(\'arc\').append(c)});\nfunction arc(){[...$(\'arc\').children].forEach((c,i)=>{const k=mod(i-mod(at)+2)-2,a=Math.abs(k),w=Math.min(innerWidth/720,1);\nc.style.transform=`translate3d(${k*230*w+k*20}px,${a*28}px,${-a*90}px) rotate(${k*5}deg) rotateY(${k*-20}deg)`;c.style.zIndex=5-a;c.innerHTML=card(i)})}\nfunction title(){$(\'ttl\').innerHTML=[...new Intl.Segmenter().segment(nm(mod(at)))].map((g,j)=>`<span style="animation-delay:${j*30}ms">${g.segment}</span>`).join(\'\')}\nfunction move(k){if(!k)return;at+=k;const i=mod(at),col=S[i][1],r=$(\'rv\');r.style.background=col;\nr.animate([{clipPath:\'circle(0 at 50% 40%)\'},{clipPath:\'circle(150% at 50% 40%)\'}],{duration:500,easing:\'ease-out\'}).onfinish=()=>document.documentElement.style.setProperty(\'--f\',S[mod(at)][1]);\narc();title();inside();shop()}\nfunction inside(){const i=mod(at);$(\'flip\').innerHTML=`<div class="card" style="background:${S[i][1]};border-color:#fff">${card(i)}</div>`;\nfor(let j=0;j<10;j++){const b=document.createElement(\'span\');b.className=\'bit\';b.textContent=[S[i][0],\'⭐\',\'✨\',\'💡\'][j%4];$(\'flip\').append(b)}step=-1;scroll_()}\nfunction scroll_(){const b=$(\'in\').getBoundingClientRect(),p=Math.min(1,Math.max(0,-b.top/(b.height-innerHeight))),n=Math.min(3,p*4|0),c=$(\'flip\').firstChild;\nc.style.transform=`rotateY(${n*180}deg) rotate(${p*12-6}deg)`;\ndocument.querySelectorAll(\'.bit\').forEach((e,j)=>{const a=j*.63+p*9,r=130+(j%3)*30;e.style.transform=`translate(${Math.cos(a)*r}px,${Math.sin(a)*r*1.3}px)`});\nif(n!=step){step=n;$(\'step\').textContent=T[L].steps[n];c.firstElementChild.style.opacity=1}\n[...c.children].forEach(x=>x.style.transform=n%2?\'scaleX(-1)\':\'\')}\nfunction shop(){$(\'grid\').innerHTML=S.map((s,i)=>`<div class="tile${i==mod(at)?\' on\':\'\'}" style="border-color:${s[1]}"><h3>${s[0]} ${nm(i)}</h3><p>${ds(i)}</p></div>`).join(\'\')}\nfunction reviews(){$(\'avg\').textContent=(R.length?\'★ \'+(R.reduce((a,r)=>a+r.s,0)/R.length).toFixed(1)+\' / 5 (\'+R.length+\')\':T[L].none);\n$(\'list\').textContent=\'\';R.slice(-5).reverse().forEach(r=>{const d=document.createElement(\'div\');d.className=\'rev\';d.textContent=\'★\'.repeat(r.s)+\' \'+r.n+\', \'+nm(r.v)+\': \'+r.t;$(\'list\').append(d)})}\nfunction paint(){const t=T[L];document.documentElement.lang=L;document.querySelectorAll(\'[data-k]\').forEach(e=>e.textContent=t[e.dataset.k]);\n$(\'lang\').textContent=L==\'hi\'?\'English\':\'हिंदी\';$(\'go\').textContent=t.go;$(\'send\').textContent=t.send;$(\'nm\').placeholder=t.nm;$(\'tx\').placeholder=t.tx;\n$(\'sv\').innerHTML=S.map((s,i)=>`<option value="${i}">${nm(i)}</option>`).join(\'\');\n$(\'tg\').innerHTML=t.tr.map(x=>`<div class="tile" style="border-color:var(--f)"><h3>${x[0]}</h3><p>${x[1]}</p></div>`).join(\'\');arc();title();inside();shop();reviews()}\nfor(let i=1;i<=5;i++){const b=document.createElement(\'button\');b.textContent=\'★\';b.setAttribute(\'aria-label\',i+\' star\');b.onclick=()=>{stars=i;[...$(\'stars\').children].forEach((x,j)=>x.classList.toggle(\'on\',j<i))};$(\'stars\').append(b)}\n$(\'send\').onclick=()=>{const n=$(\'nm\').value.trim();if(!n||!stars){$(\'msg\').textContent=T[L].need;return}\nconst f=new FormData();f.set(\'_csrf\',C);f.set(\'name\',n);f.set(\'stars\',stars);f.set(\'service\',$(\'sv\').value);f.set(\'text\',$(\'tx\').value.trim());\nfetch(\'/rate\',{method:\'POST\',body:f}).then(r=>{if(!r.ok)throw 0;location.hash=\'rate\';location.reload()}).catch(()=>$(\'msg\').textContent=\'Error / दोबारा कोशिश करो\')};\nlet x0=null;$(\'arc\').onpointerdown=e=>x0=e.clientX;addEventListener(\'pointerup\',e=>{if(x0!==null&&Math.abs(e.clientX-x0)>40)move(e.clientX<x0?1:-1);x0=null});\n$(\'next\').onclick=()=>move(1);$(\'prev\').onclick=()=>move(-1);$(\'go\').onclick=()=>$(\'in\').scrollIntoView({behavior:\'smooth\'});\n$(\'lang\').onclick=()=>{L=L==\'hi\'?\'en\':\'hi\';localStorage.lang=L;paint()};addEventListener(\'scroll\',scroll_,{passive:true});addEventListener(\'resize\',arc);paint();\n</script></body></html>\n', 'login.html': '{% extends "base.html" %}{% block body %}\n<div class="box"><h2>SkillBaaz Login</h2>\n<button type="button" onclick="id_.type=\'email\';id_.placeholder=\'Email\';id_._o=0;tr()">Email</button><button type="button" onclick="id_.type=\'tel\';id_.placeholder=\'Phone number\';id_._o=0;tr()">Phone</button><button type="button" onclick="alert(\'Facebook login coming soon / जल्द आएगा\')">Facebook</button>\n<form method="post"><input type="hidden" name="_csrf" value="{{ csrf() }}"><input id="id_" name="id" type="email" placeholder="Email" required><input type="password" name="password" placeholder="Password" required><button>Login</button></form>\n<p><a href="/signup">Naya account banao</a></p></div>\n{% endblock %}\n', 'privacy.html': '{% extends "base.html" %}{% block body %}<div class="hi"><h2>प्राइवेसी पॉलिसी</h2><p>हम नाम, ईमेल, फ़ोन, स्किल और ऑर्डर की जानकारी अकाउंट और ऑर्डर चलाने के लिए लेते हैं। पासवर्ड सिर्फ़ हैश रूप में रखा जाता है। डेटा बेचा नहीं जाता; कानूनी आदेश पर ही साझा होगा। कुकीज़ सिर्फ़ लॉगिन और सुरक्षा के लिए हैं, भाषा की पसंद आपके ब्राउज़र में रहती है।</p><p>डेटा देखने, सुधारने या मिटाने के लिए लिखें: [ईमेल]। होम पेज पर अकाउंट हटाने का बटन है। बच्चों का डेटा माता-पिता की सहमति से ही लिया जाएगा।</p></div><div class="en"><h2>Privacy Policy</h2><p>We collect name, email, phone, skill and order details to run your account and orders. Passwords are stored only as hashes. We do not sell data; it is shared only on legal order. Cookies are used only for login and security; your language choice stays in your browser.</p><p>To view, correct or erase your data, write to: [email]. The home page has an account delete button. Children\'s data is collected only with parental consent.</p></div>{% endblock %}\n', 'signup.html': '{% extends "base.html" %}{% block body %}\n<div class="box"><h2>Sign up</h2><form method="post"><input type="hidden" name="_csrf" value="{{ csrf() }}"><input name="name" placeholder="Naam" required><input type="email" name="email" placeholder="Email" required><input type="tel" name="phone" maxlength="10" placeholder="Phone (optional)"><input name="skill" placeholder="Aapki skill"><input type="password" name="password" minlength="8" placeholder="Password (8+)" required>\n<label><input type="checkbox" name="agree" value="1" required> <span class="hi">मैं <a href="/terms">शर्तें</a> और <a href="/privacy">प्राइवेसी पॉलिसी</a> मानता हूँ। मेरी उम्र 18+ है या माता-पिता की सहमति है।</span><span class="en">I accept the <a href="/terms">Terms</a> and <a href="/privacy">Privacy Policy</a>. I am 18+ or have parental consent.</span></label><button>Account banao</button></form><a href="/login">Login</a></div>\n{% endblock %}\n', 'terms.html': '{% extends "base.html" %}{% block body %}<div class="hi"><h2>नियम और शर्तें</h2><ol><li>स्किलबाज़ इस्तेमाल करने का मतलब है कि ये शर्तें मंज़ूर हैं।</li><li>18 से कम उम्र वाले माता-पिता की सहमति से ही इस्तेमाल करें।</li><li>यह अभी प्रोटोटाइप है। कीमत और रिफंड नीति ऑर्डर से पहले बताई जाएगी: [अपनी नीति लिखो]।</li><li>गैरकानूनी, धोखाधड़ी वाला, कॉपीराइट तोड़ने वाला, अश्लील या नफ़रत वाला कंटेंट मना है; अकाउंट बंद हो सकता है।</li><li>आपका बनाया काम आपका है।</li><li>भारत के कानून लागू होंगे (IT Act 2000, DPDP Act 2023, Consumer Protection (E-Commerce) Rules 2020)। कोर्ट: [शहर]।</li><li>शिकायत अधिकारी: [नाम, ईमेल]।</li></ol></div><div class="en"><h2>Terms and Conditions</h2><ol><li>By using SkillBaaz you accept these terms.</li><li>Users under 18 may use it only with parental consent.</li><li>This is a prototype. Price and refund policy will be shown before an order: [write your policy].</li><li>Illegal, fraudulent, copyright-infringing, obscene or hateful content is banned; accounts may be closed.</li><li>Work you create remains yours.</li><li>Indian law applies (IT Act 2000, DPDP Act 2023, Consumer Protection (E-Commerce) Rules 2020). Courts: [city].</li><li>Grievance officer: [name, email].</li></ol></div>{% endblock %}\n'}

# ================= LOOK (style.css) =================
STYLE='*{box-sizing:border-box}body{margin:0;font-family:system-ui,sans-serif;color:#fff;background:linear-gradient(120deg,#1b0b3a,#0b2a4a,#3a0b2a) fixed;background-size:300% 300%;animation:g 12s ease infinite;line-height:1.6}\n@keyframes g{50%{background-position:100% 50%}}@keyframes up{from{opacity:0;transform:translateY(30px)}}@keyframes f{50%{transform:translateY(-10px)}}\nmain{max-width:900px;margin:auto;padding:24px 18px 90px;animation:up .8s}a{color:#ffb03d}\n.box,.card{background:#ffffff14;border:1px solid #ffffff22;border-radius:18px;padding:22px;margin:14px 0}.box{max-width:420px;margin:30px auto}\n.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:14px}.card{transition:.3s}.card:hover{transform:translateY(-8px)}\n.ic{font-size:2.4rem;display:inline-block;animation:f 3s ease-in-out infinite}h1{font-size:clamp(2rem,8vw,4rem);line-height:1.15}\ninput:not([type=checkbox]),select,textarea{width:100%;padding:12px;margin:6px 0;border-radius:10px;border:1px solid #ffffff33;background:#ffffff12;color:#fff;font-size:1rem}option{color:#000}\nbutton{padding:11px 22px;margin:6px 4px 6px 0;border:0;border-radius:30px;background:#ff3d81;color:#fff;cursor:pointer;font-size:1rem}\n.wrap{overflow-x:auto}td,th{padding:8px;border-bottom:1px solid #fff3;text-align:left}.msg{color:#ffd27d}\n[data-l=hi] .en,[data-l=en] .hi{display:none}main{padding-top:60px!important}\n#ck{position:fixed;bottom:0;left:0;right:0;background:#000e;padding:12px;text-align:center}\n'

# ================= WEBSITE =================
app=Flask(__name__)
app.jinja_loader=DictLoader(TEMPLATES)
def secret():
    # SECRET_KEY set na ho to ek baar bana ke file mein rakho, taaki restart par login na tute
    k=os.environ.get('SECRET_KEY')
    if k: return k
    f=os.path.join(BASE,'.secret_key')
    try:
        with open(f,'x') as h: h.write(secrets.token_hex(32))
    except FileExistsError: pass
    with open(f) as h: return h.read().strip()
app.secret_key=secret()
app.config.update(SESSION_COOKIE_HTTPONLY=True,SESSION_COOKIE_SAMESITE='Lax')
if os.environ.get('HOSTED')=='1':  # live website (HTTPS) par
    app.config['SESSION_COOKIE_SECURE']=True
    app.wsgi_app=ProxyFix(app.wsgi_app,x_for=1,x_proto=1)
limiter=Limiter(get_remote_address,app=app)
app.teardown_appcontext(close_db); init_db()
ADMIN=os.environ.get('ADMIN_PASSWORD')  # set nahi kiya to admin band

def token():
    session.setdefault('_csrf',secrets.token_hex(16)); return session['_csrf']
app.jinja_env.globals['csrf']=token

@app.before_request
def csrf_check():
    if request.method=='POST' and (not session.get('_csrf') or request.form.get('_csrf')!=session['_csrf']):
        abort(400)

def need(key):
    def deco(f):
        @wraps(f)
        def w(*a,**k):
            if key not in session: return redirect('/admin/login' if key=='admin' else '/login')
            return f(*a,**k)
        return w
    return deco

def val(k,n=100): return request.form.get(k,'').strip()[:n]

@app.route('/')
@need('uid')
def index():
    u=db().execute('SELECT * FROM users WHERE id=?',(session['uid'],)).fetchone()
    if not u: session.clear(); return redirect('/login')
    R=[dict(n=r['name'],s=r['stars'],v=r['service'],t=r['text']) for r in db().execute('SELECT * FROM ratings ORDER BY rowid')]
    return page('index.html',u=u,ratings=R)

@app.route('/signup',methods=['GET','POST'])
@limiter.limit('10/minute',methods=['POST'])
def signup():
    if request.method=='POST':
        name,email,phone=val('name',60),val('email').lower(),val('phone',10)
        pw=request.form.get('password','')
        if (len(name)<2 or not re.match(r'^[^@\s]+@[^@\s]+\.[^@\s]+$',email) or (phone and not re.match(r'^[6-9]\d{9}$',phone))
                or len(pw)<8 or not request.form.get('agree')):
            flash('Jaankari sahi bharo (password 8+ akshar)')
        else:
            try:
                db().execute('INSERT INTO users(name,email,phone,pw,skill) VALUES(?,?,?,?,?)',(name,email,phone or None,hashpw(pw),val('skill',60)))
                db().commit(); flash('Account ban gaya, ab login karo'); return redirect('/login')
            except sqlite3.IntegrityError: flash('Email ya phone pehle se hai')
    return page('signup.html')

@app.route('/login',methods=['GET','POST'])
@limiter.limit('10/minute',methods=['POST'])
def login():
    if request.method=='POST':
        i=val('id').lower()
        u=db().execute('SELECT * FROM users WHERE email=? OR phone=?',(i,i)).fetchone()
        if u and checkpw(u['pw'],request.form.get('password','')):
            session.clear(); session['uid']=u['id']; return redirect('/')
        flash('Email, phone ya password galat hai')
    return page('login.html')

@app.post('/order')
@need('uid')
def order():
    s,p=val('service'),val('plan')
    if s in ('Editing','Promotion','Web Development') and p in ('Subscription','Pay per work'):
        db().execute('INSERT INTO orders(user_id,service,plan,details) VALUES(?,?,?,?)',(session['uid'],s,p,val('details',500)))
        db().commit(); flash('Order mil gaya!')
    return redirect('/#order')

@app.post('/rate')
@need('uid')
def rate():
    s,v,n=request.form.get('stars',type=int),request.form.get('service',type=int),val('name',40)
    if s not in range(1,6) or v not in range(5) or not n: abort(400)
    db().execute('INSERT OR REPLACE INTO ratings VALUES(?,?,?,?,?)',(session['uid'],n,s,v,val('text',300)))
    db().commit(); return {'ok':True}

@app.post('/logout')
def logout():
    session.clear(); return redirect('/login')

@app.post('/delete-account')
@need('uid')
def delete_account():
    for q in ('DELETE FROM orders WHERE user_id=?','DELETE FROM ratings WHERE user_id=?','DELETE FROM users WHERE id=?'):
        db().execute(q,(session['uid'],))
    db().commit(); session.clear(); return redirect('/signup')

@app.route('/admin/login',methods=['GET','POST'])
@limiter.limit('5/minute',methods=['POST'])
def admin_login():
    if request.method=='POST':
        if ADMIN and secrets.compare_digest(request.form.get('password','').encode(),ADMIN.encode()):
            session.clear(); session['admin']=True; return redirect('/admin')
        flash('Galat password')
    return page('admin_login.html')

@app.route('/admin')
@need('admin')
def admin():
    users=db().execute('SELECT * FROM users ORDER BY id DESC').fetchall()
    orders=db().execute('SELECT o.*,u.name,u.email FROM orders o JOIN users u ON u.id=o.user_id ORDER BY o.id DESC').fetchall()
    return page('admin.html',users=users,orders=orders,ratings=db().execute('SELECT * FROM ratings ORDER BY rowid DESC').fetchall())

@app.post('/admin/done/<int:i>')
@need('admin')
def done(i):
    db().execute("UPDATE orders SET status='done' WHERE id=?",(i,)); db().commit(); return redirect('/admin')

@app.route('/static/style.css')
def style(): return Response(STYLE,mimetype='text/css')

@app.route('/terms')
def terms(): return page('terms.html')
@app.route('/privacy')
def privacy(): return page('privacy.html')

if __name__=='__main__': app.run()
