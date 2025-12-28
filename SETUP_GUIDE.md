# NeuroExplorer Setup Guide

## 🚀 Complete Installation and Deployment Instructions

This guide will walk you through setting up the NeuroExplorer Enhanced ADHD Assessment Platform on your system.

## 📋 System Requirements

### Minimum Requirements
- **Operating System**: Windows 10, macOS 10.14, or Linux Ubuntu 18.04+
- **Python**: Version 3.8 or higher
- **RAM**: 4GB minimum, 8GB recommended
- **Storage**: 1GB available space
- **Browser**: Chrome 80+, Firefox 75+, Safari 13+, or Edge 80+

### Recommended Development Environment
- **IDE**: Visual Studio Code, PyCharm, or similar
- **Terminal**: PowerShell (Windows), Terminal (macOS/Linux)
- **Git**: For version control (optional)

## 🔧 Installation Steps

### Step 1: Python Installation Verification
```bash
# Check Python version
python --version
# or
python3 --version

# Should return Python 3.8 or higher
```

If Python is not installed or version is too old:
- **Windows**: Download from [python.org](https://python.org) or install via Microsoft Store
- **macOS**: Use Homebrew: `brew install python3`
- **Linux**: Use package manager: `sudo apt install python3 python3-pip`

### Step 2: Extract Project Files
```bash
# Navigate to your desired directory
cd /path/to/your/projects

# Extract the NeuroExplorer project
# The project should be in: NeuroExplorer_Enhanced_ADHD_Assessment/
```

### Step 3: Navigate to Project Directory
```bash
cd NeuroExplorer_Enhanced_ADHD_Assessment
```

### Step 4: Create Virtual Environment (Recommended)
```bash
# Create virtual environment
python -m venv neuroeexplorer_env

# Activate virtual environment
# Windows:
neuroeexplorer_env\Scripts\activate
# macOS/Linux:
source neuroeexplorer_env/bin/activate
```

### Step 5: Install Dependencies
```bash
# Install required packages
pip install -r requirements.txt

# Verify installation
pip list
```

### Step 6: Initialize Database
```bash
# The database will be automatically created on first run
# No manual setup required
```

### Step 7: Run the Application
```bash
# Start the development server
python run.py
```

The application will start and display:
```
🧠 NeuroExplorer Enhanced ADHD Assessment Platform v2.0
================================================================================
🔬 Professional cognitive assessment tool for children aged 8-12
📊 Features: Advanced testing, timers, professional reports
🌐 Starting application server...
🚀 Access URL: http://localhost:5000
⏹️  Press Ctrl+C to stop the server
================================================================================
```

### Step 8: Access the Application
1. Open your web browser
2. Navigate to `http://localhost:5000`
3. The NeuroExplorer homepage should load

## 🌐 Production Deployment

### Deployment Preparation
1. **Environment Variables**:
```bash
export FLASK_ENV=production
export SECRET_KEY="your-super-secret-key-here"
```

2. **Database Configuration**:
```python
# The SQLite database is production-ready
# For larger deployments, consider PostgreSQL
```

### Heroku Deployment
```bash
# Install Heroku CLI
# Login to Heroku
heroku login

# Create new app
heroku create your-app-name

# Add Python buildpack
heroku buildpacks:set heroku/python

# Deploy
git init
git add .
git commit -m "Initial commit"
heroku git:remote -a your-app-name
git push heroku main
```

### AWS Deployment
1. **EC2 Instance Setup**:
```bash
# SSH into your instance
ssh -i your-key.pem ec2-user@your-instance-ip

# Install Python and dependencies
sudo yum update -y
sudo yum install python3 python3-pip -y

# Upload and run your application
```

2. **Elastic Beanstalk**:
```bash
# Install EB CLI
pip install awsebcli

# Initialize and deploy
eb init
eb create production-env
eb deploy
```

### Docker Deployment
```dockerfile
# Dockerfile (create this file)
FROM python:3.9-slim

WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt

COPY . .
EXPOSE 5000

CMD ["python", "run.py"]
```

```bash
# Build and run
docker build -t neuroexplorer .
docker run -p 5000:5000 neuroexplorer
```

## 🔧 Configuration Options

### Application Settings
Edit `run.py` or create environment variables:

```python
# Debug mode (development only)
app.run(debug=True)

# Production settings
app.run(debug=False, host='0.0.0.0', port=5000)
```

### Database Configuration
The application uses SQLite by default. For production:

```python
# In app.py, modify database connection
DATABASE_URL = os.environ.get('DATABASE_URL', 'sqlite:///adhd_assessment.db')
```

### Security Settings
```python
# Generate secure secret key
import secrets
SECRET_KEY = secrets.token_hex(16)
```

## 🛠️ Troubleshooting

### Common Issues

#### Issue 1: Python Version Error
```bash
# Error: Python version too old
# Solution: Upgrade Python
python --version  # Check current version
# Install Python 3.8+ from python.org
```

#### Issue 2: Module Import Errors
```bash
# Error: ModuleNotFoundError
# Solution: Install dependencies
pip install -r requirements.txt

# If still failing:
pip install Flask==2.3.3 matplotlib==3.7.2 reportlab==4.0.4
```

#### Issue 3: Port Already in Use
```bash
# Error: Address already in use
# Solution: Change port or kill process
# Find process using port 5000:
lsof -i :5000  # macOS/Linux
netstat -ano | findstr :5000  # Windows

# Kill process or change port in run.py
```

#### Issue 4: Database Creation Error
```bash
# Error: Database file creation failed
# Solution: Check permissions
chmod 755 .  # Ensure write permissions
```

#### Issue 5: Static Files Not Loading
```bash
# Error: CSS/JS files not found
# Solution: Check directory structure
ls -la static/  # Verify static files exist
```

### Performance Optimization

#### For Large User Bases
1. **Database Optimization**:
```sql
-- Add indexes for better performance
CREATE INDEX idx_user_sessions ON test_sessions(user_id);
CREATE INDEX idx_session_date ON test_sessions(session_date);
```

2. **Caching Configuration**:
```python
# Add Flask-Caching for better performance
from flask_caching import Cache
cache = Cache(app, config={'CACHE_TYPE': 'simple'})
```

3. **Static File Serving**:
```python
# Use CDN or nginx for static files in production
```

## 🔒 Security Hardening

### Production Security Checklist
- [ ] Change default secret key
- [ ] Enable HTTPS (SSL/TLS)
- [ ] Set secure session cookies
- [ ] Implement rate limiting
- [ ] Add CSRF protection
- [ ] Configure secure headers
- [ ] Regular security updates

### Security Configuration
```python
# Add to app.py for production
app.config['SESSION_COOKIE_SECURE'] = True
app.config['SESSION_COOKIE_HTTPONLY'] = True
app.config['SESSION_COOKIE_SAMESITE'] = 'Lax'
```

## 📊 Monitoring and Maintenance

### Health Checks
```python
# Add health check endpoint
@app.route('/health')
def health_check():
    return {'status': 'healthy', 'timestamp': datetime.now().isoformat()}
```

### Logging Configuration
```python
import logging
logging.basicConfig(level=logging.INFO)
```

### Backup Strategy
```bash
# Database backup
cp adhd_assessment.db backup_$(date +%Y%m%d).db

# Automated backup script
#!/bin/bash
backup_dir="/backups"
cp adhd_assessment.db "$backup_dir/backup_$(date +%Y%m%d_%H%M%S).db"
```

## 🧪 Testing

### Running Tests
```bash
# Unit tests (if implemented)
python -m pytest

# Manual testing checklist:
# 1. User registration
# 2. Login/logout
# 3. Complete assessment
# 4. Generate report
# 5. View dashboard
```

### Load Testing
```bash
# Install testing tools
pip install locust

# Basic load test
locust -f load_test.py --host=http://localhost:5000
```

## 📞 Support and Resources

### Getting Help
1. **Documentation**: Check README.md and code comments
2. **Error Logs**: Check console output for error messages
3. **Browser Console**: Check for JavaScript errors (F12)
4. **Network Issues**: Verify firewall and port settings

### Useful Commands
```bash
# View running processes
ps aux | grep python

# Check disk space
df -h

# Monitor system resources
top  # or htop

# View application logs
tail -f app.log
```

### Development Tools
```bash
# Code formatting
pip install black
black *.py

# Code linting
pip install flake8
flake8 *.py

# Security scanning
pip install bandit
bandit -r .
```

---

## ✅ Success Checklist

After completing setup, verify these items:
- [ ] Application starts without errors
- [ ] Homepage loads at http://localhost:5000
- [ ] User can register new account
- [ ] User can log in successfully
- [ ] Assessment tests load and function
- [ ] Results page displays correctly
- [ ] PDF reports generate properly
- [ ] Dashboard shows user data
- [ ] All interactive elements work
- [ ] Mobile responsiveness functions

## 🎯 Next Steps

After successful installation:
1. **Familiarize** yourself with the interface
2. **Create test accounts** for different scenarios
3. **Complete sample assessments** to understand workflow
4. **Review generated reports** for quality assurance
5. **Plan deployment strategy** for your target environment
6. **Set up monitoring** for production use
7. **Establish backup procedures** for data protection

---

**Need Help?** 
- Review error messages carefully
- Check system requirements
- Verify all dependencies are installed
- Ensure proper file permissions
- Contact technical support if issues persist

**Version**: 2.0 Enhanced Professional Edition  
**Last Updated**: October 2024
