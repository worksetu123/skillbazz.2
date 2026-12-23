import os,sqlite3,datetime
from database import DB
os.chdir(os.path.dirname(os.path.abspath(__file__)))
os.makedirs('backups',exist_ok=True)
n=f"backups/skillbaaz_{datetime.datetime.now():%Y%m%d_%H%M%S}.db"
a,b=sqlite3.connect(DB),sqlite3.connect(n); a.backup(b); a.close(); b.close(); print('Backup ban gaya:',n)
