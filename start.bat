@echo off
echo ============================================
echo     CAMPUS HUB - Full Stack Project
echo ============================================
echo.

echo Step 1: Installing Python packages...
pip install flask mysql-connector-python bcrypt

echo.
echo Step 2: Setting up database...
python database_setup.py

echo.
echo Step 3: Starting Flask application...
echo.
echo ============================================
echo 🌐 Application URL: http://localhost:5000
echo.
echo 📝 TEST ACCOUNTS:
echo    Admin:     username: admin     password: password123
echo    Teacher:   username: teacher1  password: password123
echo    Student 1: username: student1  password: password123
echo    Student 2: username: student2  password: password123
echo ============================================
echo.
python app.py

pause