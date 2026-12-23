import os,re,secrets,sqlite3
from functools import wraps
from flask import Flask,render_template as page,request,redirect,session,abort,flash
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from werkzeug.security import generate_password_hash as hashpw,check_password_hash as checkpw
from werkzeug.middleware.proxy_fix import ProxyFix
from database import db,close_db,init_db,BASE

app=Flask(__name__)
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

@app.route('/terms')
def terms(): return page('terms.html')
@app.route('/privacy')
def privacy(): return page('privacy.html')

if __name__=='__main__': app.run()
