How to run on your Windows machine                                                                                                                                                                                               
                                                                                                                                                                   
Prerequisites (install once on Windows)                                                                                                                                                                                          
                                                                                                                                                                   
1. Python 3.11/3.12 from python.org  (add to PATH during install)                                                                                                                                                              
2. Node.js LTS from nodejs.org                                                                                                                                                                                                   
3. Git (optional — or just copy the project folder)
                                                                                                                                                                   
Step 1 — Copy the project to Windows                                                                                                                                                                                             
                                                                                                                                                                   
Transfer the entire best-cendol/ folder to your Windows machine (USB, git clone, zip, etc.).                                                                                                                                     
                                                                                                                                                                 
Step 2 — Build the .exe (run once, inside the project folder)                                                                                                                                                                    
                                                                                                                                                                 
Open Command Prompt (or PowerShell) inside best-cendol/:                                                                                                                                                                         

build.bat                                                                                                                                                                                                                        

The script does everything automatically:                                                                                                                                                                                        
1. Builds Angular → static/                               
2. Installs all Python packages (Flask, reportlab, waitress …)                                                                                                                                                                   
3. Runs PyInstaller → dist\PayrollPro.exe                     
                                                                                                                                                                   
Total build time ≈ 3–5 minutes on first run.                                                                                                                                                                                     
                                                                                                                                                                   
Step 3 — Run the app                                                                                                                                                                                                             
                                                                                                                                                                   
dist\PayrollPro.exe                                       

- A console window opens showing startup messages                                                                                                                                                                                
- Your browser opens http://localhost:5000 automatically
- The SQLite database is created at data\payroll.db next to the .exe — keep that folder together                                                                                                                                 
- Log in with admin / admin123                                                                                                                                                                                                   
                                                                                                                                                                   
Step 4 — Distribute to other machines                                                                                                                                                                                            
                                                                                                                                                                   
Copy just two things to the target Windows PC:                                                                                                                                                                                   

📁 PayrollPro\                                                                                                                                                                                                                   
├── PayrollPro.exe   ← the executable                                                                                                                                                                                          
└── data\            ← created automatically on first run (holds the DB)
                                                                                                                                                                   
No Python, no Node.js needed on the target machine. Double-click the .exe to start.                                                                                                                                              
                                                                                                                                                                   
---                                                                                                                                                                                                                              
Notes:                                                    
- PyInstaller must run on Windows to produce a .exe — you cannot cross-compile from Linux. Run build.bat on the Windows machine where you want the exe.                                                                          
- The console window is intentional so you can see errors. To hide it, change console=True → console=False in payroll.spec and rebuild.                
- Email sending only works if you configure MAIL_* environment variables before launching the exe.  