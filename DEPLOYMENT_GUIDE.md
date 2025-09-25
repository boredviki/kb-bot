# KB_Bot Production Deployment Guide for Windows Server
================================================================

## 📋 OVERVIEW
This document provides comprehensive instructions for deploying KB_Bot to a Windows Server environment for production use, making it accessible to clients on the same network.

## 🎯 DEPLOYMENT OBJECTIVES
- Deploy KB_Bot on Windows Server
- Configure network access for internal clients
- Ensure security and performance optimization
- Set up monitoring and maintenance procedures
- Provide backup and recovery procedures

## 🖥️ SERVER REQUIREMENTS

### **Minimum Hardware Requirements:**
- **CPU**: 4 cores @ 2.4GHz (8 cores recommended)
- **RAM**: 8GB minimum (16GB recommended)
- **Storage**: 50GB available space (SSD preferred)
- **Network**: Gigabit Ethernet connection

### **Software Requirements:**
- **OS**: Windows Server 2019/2022 (or Windows 10/11 Pro)
- **Python**: 3.8+ (3.10+ recommended)
- **IIS**: Internet Information Services (optional)
- **Firewall**: Windows Defender Firewall configured
- **Antivirus**: Exclusions configured for application directory

## 🚀 INSTALLATION PROCEDURES

### **Step 1: Python Installation**
```powershell
# Download Python from https://www.python.org/downloads/windows/
# Choose "Windows installer (64-bit)" for Python 3.10+

# During installation:
# ✅ Check "Add Python to PATH"
# ✅ Check "Install for all users"
# ✅ Choose "Customize installation"
# ✅ Enable "pip", "py launcher", "for all users"

# Verify installation
python --version
pip --version
```

### **Step 2: Application Deployment**
```powershell
# Create application directory
mkdir C:\KB_Bot
cd C:\KB_Bot

# Copy application files to C:\KB_Bot\
# Ensure all files are copied including:
# - All .py files
# - templates/ folder
# - static/ folder
# - requirements.txt
# - users.json
# - docs/ folder (with initial documents)
# - faiss_index/ folder (if exists)

# Create virtual environment
python -m venv venv

# Activate virtual environment
.\venv\Scripts\activate

# Install dependencies
pip install --upgrade pip
pip install -r requirements.txt

# Verify installation
python -c "import flask, faiss, sentence_transformers; print('Dependencies OK')"
```

### **Step 3: Configuration Setup**
```powershell
# Create application configuration
# Edit chat.py for production settings:

# In chat.py, modify these settings:
app.config['SECRET_KEY'] = 'YOUR_PRODUCTION_SECRET_KEY_HERE'  # Generate strong key
app.config['DEBUG'] = False  # Disable debug mode for production

# Create logs directory
mkdir C:\KB_Bot\logs

# Set file permissions
icacls C:\KB_Bot /grant "IIS_IUSRS:(OI)(CI)F" /T
icacls C:\KB_Bot /grant "Users:(OI)(CI)RX" /T
```

## 🔧 NETWORK CONFIGURATION

### **Step 4: Firewall Configuration**
```powershell
# Open Windows Firewall with Advanced Security
# Create inbound rule for KB_Bot

# PowerShell commands:
New-NetFirewallRule -DisplayName "KB_Bot HTTP" -Direction Inbound -Protocol TCP -LocalPort 5000 -Action Allow
New-NetFirewallRule -DisplayName "KB_Bot HTTPS" -Direction Inbound -Protocol TCP -LocalPort 443 -Action Allow

# For custom port (if needed):
New-NetFirewallRule -DisplayName "KB_Bot Custom" -Direction Inbound -Protocol TCP -LocalPort 8080 -Action Allow
```

### **Step 5: Network Access Configuration**
```powershell
# Modify chat.py to bind to all interfaces
# Change the app.run() line to:
if __name__ == "__main__":
    app.run(host='0.0.0.0', port=5000, debug=False)

# Or for custom configuration:
if __name__ == "__main__":
    import os
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port, debug=False)
```

## 🏭 PRODUCTION DEPLOYMENT OPTIONS

### **Option A: Direct Python Deployment (Simple)**
```powershell
# Create startup script: C:\KB_Bot\start_kb_bot.bat
@echo off
cd /d C:\KB_Bot
call venv\Scripts\activate
python chat.py
pause

# Create Windows Service script: C:\KB_Bot\install_service.py
import win32serviceutil
import win32service
import win32event
import subprocess
import os

class KBBotService(win32serviceutil.ServiceFramework):
    _svc_name_ = "KBBot"
    _svc_display_name_ = "KB Bot Service"
    _svc_description_ = "Knowledge Base Chatbot Service"

    def __init__(self, args):
        win32serviceutil.ServiceFramework.__init__(self, args)
        self.hWaitStop = win32event.CreateEvent(None, 0, 0, None)
        self.process = None

    def SvcStop(self):
        self.ReportServiceStatus(win32service.SERVICE_STOP_PENDING)
        win32event.SetEvent(self.hWaitStop)
        if self.process:
            self.process.terminate()

    def SvcDoRun(self):
        os.chdir("C:\\KB_Bot")
        self.process = subprocess.Popen([
            "C:\\KB_Bot\\venv\\Scripts\\python.exe", 
            "chat.py"
        ])
        win32event.WaitForSingleObject(self.hWaitStop, win32event.INFINITE)

if __name__ == '__main__':
    win32serviceutil.HandleCommandLine(KBBotService)

# Install service:
# pip install pywin32
# python install_service.py install
# python install_service.py start
```

### **Option B: IIS Deployment (Recommended for Production)**
```powershell
# Install IIS and Python support
Enable-WindowsOptionalFeature -Online -FeatureName IIS-WebServerRole
Enable-WindowsOptionalFeature -Online -FeatureName IIS-HttpRedirect
Enable-WindowsOptionalFeature -Online -FeatureName IIS-HttpLogging

# Install wfastcgi
pip install wfastcgi
wfastcgi-enable

# Create web.config in C:\KB_Bot\
```

**web.config file:**
```xml
<?xml version="1.0" encoding="utf-8"?>
<configuration>
  <system.webServer>
    <handlers>
      <add name="PythonHandler" path="*" verb="*" modules="FastCgiModule" 
           scriptProcessor="C:\KB_Bot\venv\Scripts\python.exe|C:\KB_Bot\venv\lib\site-packages\wfastcgi.py" 
           resourceType="Unspecified" requireAccess="Script" />
    </handlers>
    <defaultDocument>
      <files>
        <clear />
        <add value="chat.py" />
      </files>
    </defaultDocument>
  </system.webServer>
  <appSettings>
    <add key="WSGI_HANDLER" value="chat.app" />
    <add key="PYTHONPATH" value="C:\KB_Bot" />
    <add key="WSGI_LOG" value="C:\KB_Bot\logs\wfastcgi.log" />
  </appSettings>
</configuration>
```

### **Option C: Waitress WSGI Server (Recommended)**
```powershell
# Install Waitress
pip install waitress

# Create production server script: C:\KB_Bot\run_production.py
from waitress import serve
from chat import app

if __name__ == '__main__':
    # Production WSGI server
    serve(app, host='0.0.0.0', port=5000, threads=4)

# Create service wrapper: C:\KB_Bot\kb_bot_service.py
import win32serviceutil
import win32service
import win32event
import subprocess
import os
import sys

class KBBotWaitressService(win32serviceutil.ServiceFramework):
    _svc_name_ = "KBBotWaitress"
    _svc_display_name_ = "KB Bot Waitress Service"
    _svc_description_ = "KB Bot with Waitress WSGI Server"

    def __init__(self, args):
        win32serviceutil.ServiceFramework.__init__(self, args)
        self.hWaitStop = win32event.CreateEvent(None, 0, 0, None)
        self.process = None

    def SvcStop(self):
        self.ReportServiceStatus(win32service.SERVICE_STOP_PENDING)
        win32event.SetEvent(self.hWaitStop)
        if self.process:
            self.process.terminate()

    def SvcDoRun(self):
        os.chdir("C:\\KB_Bot")
        self.process = subprocess.Popen([
            "C:\\KB_Bot\\venv\\Scripts\\python.exe", 
            "run_production.py"
        ], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        win32event.WaitForSingleObject(self.hWaitStop, win32event.INFINITE)

if __name__ == '__main__':
    win32serviceutil.HandleCommandLine(KBBotWaitressService)

# Install and start service
python kb_bot_service.py install
python kb_bot_service.py start
```

## 🔐 SECURITY CONFIGURATION

### **Step 6: Security Hardening**
```powershell
# 1. Change default admin password
# First login with admin/admin, then immediately change password

# 2. Create production secret key
# Generate in Python:
python -c "import secrets; print(secrets.token_hex(32))"

# 3. Configure HTTPS (Optional but recommended)
# Generate self-signed certificate or use company CA
New-SelfSignedCertificate -DnsName "kbbot.yourcompany.local" -CertStoreLocation "cert:\LocalMachine\My"

# 4. Configure antivirus exclusions
# Add C:\KB_Bot\ to antivirus exclusions
# Add Python.exe processes to exclusions

# 5. Set file permissions
icacls C:\KB_Bot\users.json /grant "Administrators:F" /grant "SYSTEM:F" /inheritance:r
icacls C:\KB_Bot\docs /grant "IIS_IUSRS:(OI)(CI)M" /grant "Users:(OI)(CI)RX"
icacls C:\KB_Bot\faiss_index /grant "IIS_IUSRS:(OI)(CI)M" /grant "Users:(OI)(CI)RX"
```

### **Step 7: Environment Variables**
```powershell
# Set system environment variables
setx KB_BOT_SECRET_KEY "your_generated_secret_key_here" /M
setx KB_BOT_DEBUG "False" /M
setx KB_BOT_PORT "5000" /M
setx KB_BOT_HOST "0.0.0.0" /M

# Modify chat.py to use environment variables
import os
app.config['SECRET_KEY'] = os.environ.get('KB_BOT_SECRET_KEY', 'fallback-key')
app.config['DEBUG'] = os.environ.get('KB_BOT_DEBUG', 'False').lower() == 'true'
```

## 🌐 CLIENT ACCESS CONFIGURATION

### **Step 8: DNS and Network Setup**
```powershell
# Option A: Use server IP address
# Clients access: http://SERVER_IP:5000

# Option B: Configure local DNS (Recommended)
# Add DNS record in company DNS server:
# kbbot.yourcompany.local -> SERVER_IP

# Option C: Edit hosts file on client machines
# C:\Windows\System32\drivers\etc\hosts
# Add line: SERVER_IP kbbot.yourcompany.local
```

### **Step 9: Load Balancer Configuration (If Needed)**
```powershell
# For high availability, use Windows NLB or hardware load balancer
# Configure multiple KB_Bot instances on different ports
# Instance 1: Port 5001
# Instance 2: Port 5002
# Load balancer: Port 80/443
```

## 📊 MONITORING AND LOGGING

### **Step 10: Monitoring Setup**
```powershell
# Create monitoring script: C:\KB_Bot\monitor.ps1
$service = Get-Service -Name "KBBotWaitress" -ErrorAction SilentlyContinue
if ($service.Status -ne "Running") {
    Start-Service -Name "KBBotWaitress"
    Write-EventLog -LogName Application -Source "KBBot" -EventID 1001 -Message "KB Bot service restarted"
}

# Check application health
$response = Invoke-WebRequest -Uri "http://localhost:5000" -TimeoutSec 10
if ($response.StatusCode -ne 200) {
    Write-EventLog -LogName Application -Source "KBBot" -EventID 1002 -Message "KB Bot health check failed"
}

# Schedule monitoring task
schtasks /create /tn "KB Bot Monitor" /tr "powershell.exe -File C:\KB_Bot\monitor.ps1" /sc minute /mo 5
```

### **Step 11: Log Management**
```powershell
# Configure log rotation
# Create log rotation script: C:\KB_Bot\rotate_logs.ps1
$logPath = "C:\KB_Bot\chat_web.log"
$maxSize = 10MB
$maxFiles = 5

if (Test-Path $logPath) {
    $logFile = Get-Item $logPath
    if ($logFile.Length -gt $maxSize) {
        for ($i = $maxFiles; $i -gt 1; $i--) {
            $oldLog = "$logPath.$($i-1)"
            $newLog = "$logPath.$i"
            if (Test-Path $oldLog) {
                Move-Item $oldLog $newLog -Force
            }
        }
        Move-Item $logPath "$logPath.1" -Force
    }
}

# Schedule log rotation
schtasks /create /tn "KB Bot Log Rotation" /tr "powershell.exe -File C:\KB_Bot\rotate_logs.ps1" /sc daily /st 02:00
```

## 💾 BACKUP AND RECOVERY

### **Step 12: Backup Configuration**
```powershell
# Create backup script: C:\KB_Bot\backup.ps1
$backupPath = "C:\Backups\KB_Bot"
$timestamp = Get-Date -Format "yyyyMMdd_HHmmss"
$backupFolder = "$backupPath\KB_Bot_$timestamp"

# Create backup directory
New-Item -Path $backupFolder -ItemType Directory -Force

# Backup critical files
Copy-Item "C:\KB_Bot\users.json" $backupFolder
Copy-Item "C:\KB_Bot\docs" $backupFolder -Recurse
Copy-Item "C:\KB_Bot\faiss_index" $backupFolder -Recurse
Copy-Item "C:\KB_Bot\chat_web.log" $backupFolder -ErrorAction SilentlyContinue

# Compress backup
Compress-Archive -Path $backupFolder -DestinationPath "$backupFolder.zip"
Remove-Item $backupFolder -Recurse

# Clean old backups (keep 30 days)
Get-ChildItem $backupPath -Filter "KB_Bot_*.zip" | Where-Object { $_.CreationTime -lt (Get-Date).AddDays(-30) } | Remove-Item

Write-EventLog -LogName Application -Source "KBBot" -EventID 1003 -Message "KB Bot backup completed: $backupFolder.zip"

# Schedule backup
schtasks /create /tn "KB Bot Backup" /tr "powershell.exe -File C:\KB_Bot\backup.ps1" /sc daily /st 01:00
```

### **Step 13: Recovery Procedures**
```powershell
# Recovery script: C:\KB_Bot\restore.ps1
param(
    [Parameter(Mandatory=$true)]
    [string]$BackupPath
)

# Stop service
Stop-Service -Name "KBBotWaitress"

# Extract backup
Expand-Archive -Path $BackupPath -DestinationPath "C:\Temp\KB_Bot_Restore" -Force

# Restore files
Copy-Item "C:\Temp\KB_Bot_Restore\users.json" "C:\KB_Bot\" -Force
Copy-Item "C:\Temp\KB_Bot_Restore\docs\*" "C:\KB_Bot\docs\" -Recurse -Force
Copy-Item "C:\Temp\KB_Bot_Restore\faiss_index\*" "C:\KB_Bot\faiss_index\" -Recurse -Force

# Clean up
Remove-Item "C:\Temp\KB_Bot_Restore" -Recurse

# Start service
Start-Service -Name "KBBotWaitress"

Write-Host "Restore completed from $BackupPath"
```

## 🚀 PERFORMANCE OPTIMIZATION

### **Step 14: Performance Tuning**
```powershell
# 1. Configure Python optimizations
# Set environment variables
setx PYTHONOPTIMIZE "2" /M
setx PYTHONDONTWRITEBYTECODE "1" /M

# 2. Configure memory settings
# Add to run_production.py:
import gc
gc.set_threshold(700, 10, 10)

# 3. Configure threading
# Modify Waitress serve() call:
serve(app, host='0.0.0.0', port=5000, threads=8, connection_limit=1000)

# 4. Enable Windows performance features
# Enable large pages for Python
# Configure process priority
schtasks /create /tn "KB Bot Priority" /tr "wmic process where name='python.exe' CALL setpriority 'High Priority'" /sc onstart
```

## 📋 DEPLOYMENT CHECKLIST

### **Pre-Deployment Checklist:**
- [ ] Server meets minimum requirements
- [ ] Python 3.8+ installed with PATH configured
- [ ] All application files copied to C:\KB_Bot
- [ ] Virtual environment created and dependencies installed
- [ ] Firewall rules configured
- [ ] Network connectivity tested
- [ ] Admin password changed from default
- [ ] Production secret key generated
- [ ] File permissions configured
- [ ] Antivirus exclusions added

### **Post-Deployment Checklist:**
- [ ] Service installed and running
- [ ] Web interface accessible from client machines
- [ ] Login functionality tested
- [ ] Document upload tested
- [ ] Search functionality verified
- [ ] Admin dashboard accessible
- [ ] Monitoring configured
- [ ] Backup scheduled
- [ ] Log rotation configured
- [ ] Performance optimizations applied
- [ ] User training scheduled

## 🆘 TROUBLESHOOTING

### **Common Issues and Solutions:**

**Issue: Service won't start**
```powershell
# Check service status
sc query KBBotWaitress

# Check service logs
Get-EventLog -LogName Application -Source "KBBot" -Newest 10

# Manual start for debugging
cd C:\KB_Bot
.\venv\Scripts\activate
python run_production.py
```

**Issue: Cannot access from client machines**
```powershell
# Test local access
curl http://localhost:5000

# Test network access
curl http://SERVER_IP:5000

# Check firewall
Get-NetFirewallRule -DisplayName "*KB_Bot*"

# Check port binding
netstat -an | findstr :5000
```

**Issue: Upload failures**
```powershell
# Check file permissions
icacls C:\KB_Bot\docs

# Check disk space
Get-PSDrive C

# Check logs
Get-Content C:\KB_Bot\chat_web.log -Tail 50
```

**Issue: Search not working**
```powershell
# Reindex documents
cd C:\KB_Bot
.\venv\Scripts\activate
python -c "from ingest import load_documents, build_faiss_index; docs = load_documents('docs'); build_faiss_index(docs)"
```

## 📞 SUPPORT AND MAINTENANCE

### **Regular Maintenance Tasks:**
- **Daily**: Check service status, review logs
- **Weekly**: Monitor disk space, check backup integrity
- **Monthly**: Update dependencies, review user access
- **Quarterly**: Performance review, security audit

### **Emergency Contacts:**
- **System Administrator**: [Your IT Contact]
- **Application Support**: [Development Team Contact]
- **Business Owner**: [Business Contact]

### **Documentation References:**
- Application logs: `C:\KB_Bot\chat_web.log`
- Service logs: Windows Event Viewer → Application
- Configuration: `C:\KB_Bot\chat.py`
- User database: `C:\KB_Bot\users.json`

## 🔄 UPDATE PROCEDURES

### **Application Updates:**
```powershell
# 1. Create backup
.\backup.ps1

# 2. Stop service
Stop-Service -Name "KBBotWaitress"

# 3. Update files (copy new application files)
# Preserve: users.json, docs/, faiss_index/

# 4. Update dependencies
.\venv\Scripts\activate
pip install -r requirements.txt --upgrade

# 5. Test configuration
python -c "from chat import app; print('Config OK')"

# 6. Start service
Start-Service -Name "KBBotWaitress"

# 7. Verify functionality
curl http://localhost:5000
```

## 📊 PRODUCTION CONFIGURATION SUMMARY

### **Final Production Settings:**
- **Application Path**: `C:\KB_Bot`
- **Service Name**: `KBBotWaitress`
- **Network Port**: `5000` (or configured port)
- **Access URL**: `http://SERVER_IP:5000` or `http://kbbot.yourcompany.local:5000`
- **Log Location**: `C:\KB_Bot\chat_web.log`
- **Backup Location**: `C:\Backups\KB_Bot`
- **Service Type**: Windows Service with Waitress WSGI
- **Security**: Production secret key, file permissions configured
- **Monitoring**: Automated health checks and log rotation

### **Client Configuration:**
- **Network Requirements**: Same network/subnet as server
- **Browser Requirements**: Modern web browser (Chrome, Firefox, Edge)
- **Access Method**: Direct IP or DNS name
- **Authentication**: Individual user accounts managed by admin
- **Upload Permissions**: Controlled by administrator per user

═══════════════════════════════════════════════════════════════════════════════
© 2025 KB_Bot Production Deployment Guide
For Technical Support: Contact your System Administrator
═══════════════════════════════════════════════════════════════════════════════