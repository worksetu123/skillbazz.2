import os,sqlite3
from flask import g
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
