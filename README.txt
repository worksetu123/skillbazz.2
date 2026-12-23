SkillBaaz chalane ka tarika (Python install hona chahiye)
1. Zip kholo, skillbaaz folder mein terminal/cmd kholo
2. pip install -r requirements.txt
3. Admin password set karo (apna lamba password likho)
   Windows cmd:  set ADMIN_PASSWORD=yahan_password
   PowerShell:   $env:ADMIN_PASSWORD="yahan_password"
   Mac/Linux:    export ADMIN_PASSWORD=yahan_password
4. python app.py
5. Browser: http://localhost:5000   Admin: http://localhost:5000/admin/login
Backup: python backup.py
Hosting par SECRET_KEY aur ADMIN_PASSWORD dono set karo. [ ] wali jagah bharo.

=== INTERNET PAR DAALNA (PythonAnywhere, aasaan) ===
1. pythonanywhere.com par account banao.
2. Files tab mein zip upload karo. Bash console kholo:
     unzip skillbaaz_fixed.zip
     cd skillbaaz
     python3 -m venv venv && source venv/bin/activate
     pip install -r requirements.txt
3. Web tab > Add new web app > Manual configuration > Python chuno
   (wahi version jo console mein "python3 --version" dikhata hai).
4. Virtualenv box: /home/USERNAME/skillbaaz/venv
5. WSGI configuration file kholo, sab mita ke yeh likho (USERNAME badlo):
     import os, sys
     sys.path.insert(0, '/home/USERNAME/skillbaaz')
     os.environ['ADMIN_PASSWORD'] = 'apna lamba password'
     os.environ['HOSTED'] = '1'
     from app import app as application
6. Reload dabao. Site: https://USERNAME.pythonanywhere.com

=== Render (dusra option) ===
Code GitHub par daalo > New Web Service
Build command: pip install -r requirements.txt
Start command: gunicorn app:app
Environment: ADMIN_PASSWORD, SECRET_KEY, HOSTED=1
Dhyan: Render free plan par restart/deploy hone par database (accounts, orders) mit jata hai.

Streamlit: yeh Flask website hai, Streamlit Cloud par seedhi nahi chalegi.
