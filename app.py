"""
CAMPUS HUB - Full Stack Web Platform
A multi-module campus management system
"""

from flask import Flask, render_template, request, redirect, url_for, session, flash, jsonify
import mysql.connector
import bcrypt
from functools import wraps
import os
from datetime import datetime

# Initialize Flask app
app = Flask(__name__)
app.secret_key = 'campus-hub-secret-key-2025-dec'
app.config['PERMANENT_SESSION_LIFETIME'] = 3600

# ===================== CUSTOM TEMPLATE FILTERS =====================
@app.template_filter('format_datetime')
def format_datetime(value, format='%d/%m/%Y'):
    if value is None:
        return ''
    if hasattr(value, 'strftime'):
        return value.strftime(format)
    return str(value)

# ===================== DATABASE CONNECTION =====================
def get_db_connection():
    """Establish connection to MySQL database"""
    try:
        conn = mysql.connector.connect(
            host="localhost",
            user="root",
            password="laiba",
            database="campus_hub",
            auth_plugin='mysql_native_password',
            charset='utf8mb4',
            use_unicode=True
        )
        return conn
    except mysql.connector.Error as err:
        print(f"Database Error: {err}")
        return None

# ===================== HELPER FUNCTIONS =====================
def hash_password(password):
    """Hash password using bcrypt"""
    return bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')

def check_password(password, hashed):
    """Verify password against hash"""
    if hashed is None:
        return False
    return bcrypt.checkpw(password.encode('utf-8'), hashed.encode('utf-8'))

def login_required(f):
    """Decorator to require login"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            flash('Please login first!', 'warning')
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function

def role_required(*roles):
    """Decorator to require specific role"""
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            if 'user_role' not in session:
                return redirect(url_for('login'))
            if session['user_role'] not in roles:
                flash('Access denied! You do not have permission.', 'danger')
                return redirect(url_for('dashboard'))
            return f(*args, **kwargs)
        return decorated_function
    return decorator

def log_audit(user_id, action, table_name, record_id, old_values="", new_values=""):
    """Log action to audit table"""
    conn = get_db_connection()
    if conn:
        try:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO audit_log (user_id, action, table_name, record_id, old_values, new_values)
                VALUES (%s, %s, %s, %s, %s, %s)
            """, (user_id, action, table_name, record_id, old_values, new_values))
            conn.commit()
            cursor.close()
        except Exception as e:
            print(f"Audit log error: {e}")
        finally:
            conn.close()

# ===================== AUTHENTICATION ROUTES =====================
@app.route('/')
def home():
    """Home page - redirect to login"""
    return redirect(url_for('login'))

@app.route('/login', methods=['GET', 'POST'])
def login():
    """User login"""
    if 'user_id' in session:
        return redirect(url_for('dashboard'))
    
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '').strip()
        
        if not username or not password:
            flash('Please fill all fields!', 'danger')
            return render_template('auth/login.html')
        
        conn = get_db_connection()
        if not conn:
            flash('Database connection error!', 'danger')
            return render_template('auth/login.html')
        
        try:
            cursor = conn.cursor(dictionary=True)
            cursor.execute("SELECT * FROM users WHERE username = %s", (username,))
            user = cursor.fetchone()
            
            if user and check_password(password, user['password_hash']):
                session['user_id'] = user['id']
                session['username'] = user['username']
                session['user_role'] = user['role']
                session.permanent = True
                
                log_audit(user['id'], 'LOGIN', 'users', user['id'])
                
                flash(f'Welcome back, {user["username"]}!', 'success')
                return redirect(url_for('dashboard'))
            else:
                flash('Invalid username or password!', 'danger')
                
        except Exception as e:
            print(f"Login error: {e}")
            flash('Login error! Please try again.', 'danger')
        finally:
            if 'cursor' in locals():
                cursor.close()
            conn.close()
    
    return render_template('auth/login.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    """User registration"""
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        email = request.form.get('email', '').strip()
        password = request.form.get('password', '').strip()
        confirm_password = request.form.get('confirm_password', '').strip()
        role = request.form.get('role', 'student')
        security_question = request.form.get('security_question', '').strip()
        security_answer = request.form.get('security_answer', '').strip()
        
        errors = []
        if not all([username, email, password, confirm_password, security_question, security_answer]):
            errors.append('All fields are required!')
        if len(password) < 6:
            errors.append('Password must be at least 6 characters!')
        if password != confirm_password:
            errors.append('Passwords do not match!')
        if role not in ['student', 'teacher', 'admin']:
            errors.append('Invalid role selected!')
        
        if errors:
            for error in errors:
                flash(error, 'danger')
            return render_template('auth/register.html')
        
        hashed_pw = hash_password(password)
        
        conn = get_db_connection()
        if not conn:
            flash('Database connection error!', 'danger')
            return render_template('auth/register.html')
        
        try:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO users (username, email, password_hash, role, security_question, security_answer)
                VALUES (%s, %s, %s, %s, %s, %s)
            """, (username, email, hashed_pw, role, security_question, security_answer))
            
            user_id = cursor.lastrowid
            conn.commit()
            
            log_audit(user_id, 'REGISTER', 'users', user_id)
            
            flash('Registration successful! Please login.', 'success')
            return redirect(url_for('login'))
            
        except mysql.connector.Error as err:
            conn.rollback()
            if err.errno == 1062:
                flash('Username or email already exists!', 'danger')
            else:
                flash(f'Registration failed: {err}', 'danger')
        except Exception as e:
            flash(f'Registration error: {e}', 'danger')
        finally:
            if 'cursor' in locals():
                cursor.close()
            conn.close()
    
    return render_template('auth/register.html')

@app.route('/forgot-password', methods=['GET', 'POST'])
def forgot_password():
    """Password recovery"""
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        security_answer = request.form.get('security_answer', '').strip()
        new_password = request.form.get('new_password', '').strip()
        confirm_password = request.form.get('confirm_password', '').strip()
        
        if not all([username, security_answer, new_password, confirm_password]):
            flash('All fields are required!', 'danger')
            return render_template('auth/forgot_password.html')
        
        if new_password != confirm_password:
            flash('Passwords do not match!', 'danger')
            return render_template('auth/forgot_password.html')
        
        if len(new_password) < 6:
            flash('Password must be at least 6 characters!', 'danger')
            return render_template('auth/forgot_password.html')
        
        conn = get_db_connection()
        if not conn:
            flash('Database error!', 'danger')
            return render_template('auth/forgot_password.html')
        
        try:
            cursor = conn.cursor(dictionary=True)
            cursor.execute("SELECT * FROM users WHERE username = %s", (username,))
            user = cursor.fetchone()
            
            if user and user['security_answer'].lower() == security_answer.lower():
                hashed_pw = hash_password(new_password)
                cursor.execute("UPDATE users SET password_hash = %s WHERE id = %s", 
                             (hashed_pw, user['id']))
                conn.commit()
                
                log_audit(user['id'], 'PASSWORD_RESET', 'users', user['id'])
                
                flash('Password reset successful! Please login.', 'success')
                return redirect(url_for('login'))
            else:
                flash('Invalid username or security answer!', 'danger')
                
        except Exception as e:
            flash(f'Error resetting password: {e}', 'danger')
        finally:
            if 'cursor' in locals():
                cursor.close()
            conn.close()
    
    return render_template('auth/forgot_password.html')

@app.route('/logout')
@login_required
def logout():
    """User logout"""
    if 'user_id' in session:
        log_audit(session['user_id'], 'LOGOUT', 'users', session['user_id'])
    
    session.clear()
    flash('You have been logged out successfully.', 'info')
    return redirect(url_for('login'))

# ===================== ADMIN USER MANAGEMENT =====================
@app.route('/admin/add-user', methods=['POST'])
@login_required
@role_required('admin')
def admin_add_user():
    """Admin: Add new user"""
    username = request.form.get('username', '').strip()
    email = request.form.get('email', '').strip()
    password = request.form.get('password', '').strip()
    role = request.form.get('role', 'student')
    security_question = request.form.get('security_question', '').strip()
    security_answer = request.form.get('security_answer', '').strip()
    
    if not all([username, email, password, role, security_question, security_answer]):
        flash('All fields are required!', 'danger')
        return redirect(url_for('dashboard'))
    
    if len(password) < 6:
        flash('Password must be at least 6 characters!', 'danger')
        return redirect(url_for('dashboard'))
    
    hashed_pw = hash_password(password)
    
    conn = get_db_connection()
    if not conn:
        flash('Database connection error!', 'danger')
        return redirect(url_for('dashboard'))
    
    try:
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO users (username, email, password_hash, role, security_question, security_answer)
            VALUES (%s, %s, %s, %s, %s, %s)
        """, (username, email, hashed_pw, role, security_question, security_answer))
        
        user_id = cursor.lastrowid
        conn.commit()
        
        log_audit(session['user_id'], 'ADMIN_ADD_USER', 'users', user_id)
        
        flash(f'User "{username}" added successfully!', 'success')
        
    except mysql.connector.Error as err:
        conn.rollback()
        if err.errno == 1062:
            flash('Username or email already exists!', 'danger')
        else:
            flash(f'Error adding user: {err}', 'danger')
    except Exception as e:
        flash(f'Error: {e}', 'danger')
    finally:
        if 'cursor' in locals():
            cursor.close()
        conn.close()
    
    return redirect(url_for('dashboard'))

# ===================== DASHBOARD ROUTES =====================
@app.route('/dashboard')
@login_required
def dashboard():
    """User dashboard based on role"""
    conn = get_db_connection()
    if not conn:
        flash('Database connection error!', 'danger')
        return render_template('errors/500.html')
    
    try:
        cursor = conn.cursor(dictionary=True)
        
        if session['user_role'] == 'admin':
            # FIXED: Get accurate role counts
            cursor.execute("SELECT COUNT(*) as total_users FROM users")
            total_users = cursor.fetchone()['total_users'] or 0
            
            cursor.execute("SELECT COUNT(*) as admin_count FROM users WHERE role = 'admin'")
            admin_count = cursor.fetchone()['admin_count'] or 0
            
            cursor.execute("SELECT COUNT(*) as teacher_count FROM users WHERE role = 'teacher'")
            teacher_count = cursor.fetchone()['teacher_count'] or 0
            
            cursor.execute("SELECT COUNT(*) as student_count FROM users WHERE role = 'student'")
            student_count = cursor.fetchone()['student_count'] or 0
            
            cursor.execute("SELECT COUNT(*) as total_complaints FROM complaints WHERE is_deleted = FALSE")
            total_complaints = cursor.fetchone()['total_complaints'] or 0
            
            cursor.execute("SELECT COUNT(*) as pending FROM complaints WHERE status = 'pending' AND is_deleted = FALSE")
            pending = cursor.fetchone()['pending'] or 0
            
            stats = {
                'total_users': total_users,
                'admin_count': admin_count,
                'teacher_count': teacher_count,
                'student_count': student_count,
                'total_complaints': total_complaints,
                'pending_complaints': pending
            }
            
            cursor.execute("""
                SELECT c.id, c.title, c.description, c.status, c.priority, c.created_at, 
                       u.username as created_by_name
                FROM complaints c 
                LEFT JOIN users u ON c.created_by = u.id 
                WHERE c.is_deleted = FALSE
                ORDER BY c.created_at DESC 
                LIMIT 7
            """)
            complaints = cursor.fetchall() or []
            
            return render_template('dashboard/admin_dashboard.html', 
                                 stats=stats, 
                                 complaints=complaints)
            
        elif session['user_role'] == 'teacher':
            cursor.execute("""
                SELECT COUNT(*) as my_complaints 
                FROM complaints 
                WHERE (assigned_to = %s OR created_by = %s) AND is_deleted = FALSE
            """, (session['user_id'], session['user_id']))
            my_complaints = cursor.fetchone()['my_complaints'] or 0
            
            cursor.execute("""
                SELECT COUNT(*) as assigned 
                FROM complaints 
                WHERE assigned_to = %s AND status = 'pending' AND is_deleted = FALSE
            """, (session['user_id'],))
            assigned = cursor.fetchone()['assigned'] or 0
            
            stats = {'my_complaints': my_complaints, 'assigned_complaints': assigned}
            
            return render_template('dashboard/teacher_dashboard.html', stats=stats)
            
        else:
            cursor.execute("""
                SELECT COUNT(*) as my_complaints 
                FROM complaints 
                WHERE created_by = %s AND is_deleted = FALSE
            """, (session['user_id'],))
            my_complaints = cursor.fetchone()['my_complaints'] or 0
            
            cursor.execute("""
                SELECT COUNT(*) as pending 
                FROM complaints 
                WHERE created_by = %s AND status = 'pending' AND is_deleted = FALSE
            """, (session['user_id'],))
            pending = cursor.fetchone()['pending'] or 0
            
            cursor.execute("""
                SELECT c.id, c.title, c.category, c.status, c.priority, c.created_at
                FROM complaints c
                WHERE c.created_by = %s AND c.is_deleted = FALSE
                ORDER BY c.created_at DESC
                LIMIT 5
            """, (session['user_id'],))
            complaints = cursor.fetchall() or []
            
            stats = {
                'my_complaints': my_complaints,
                'pending_complaints': pending
            }
            
            return render_template('dashboard/student_dashboard.html', 
                                 stats=stats, 
                                 complaints=complaints)
            
    except Exception as e:
        print(f"Dashboard Error: {e}")
        import traceback
        traceback.print_exc()
        flash('Error loading dashboard!', 'danger')
        return render_template('errors/500.html')
    finally:
        if 'cursor' in locals():
            cursor.close()
        if conn:
            conn.close()

# ===================== COMPLAINTS MODULE ROUTES =====================
@app.route('/complaints')
@login_required
def view_complaints():
    """View all complaints (role-based)"""
    conn = get_db_connection()
    if not conn:
        flash('Database error!', 'danger')
        return render_template('errors/500.html')
    
    try:
        cursor = conn.cursor(dictionary=True)
        
        if session['user_role'] == 'admin':
            cursor.execute("""
                SELECT c.*, u.username as created_by_name, u2.username as assigned_to_name
                FROM complaints c
                LEFT JOIN users u ON c.created_by = u.id
                LEFT JOIN users u2 ON c.assigned_to = u2.id
                WHERE c.is_deleted = FALSE
                ORDER BY c.created_at DESC
            """)
        elif session['user_role'] == 'teacher':
            cursor.execute("""
                SELECT c.*, u.username as created_by_name, u2.username as assigned_to_name
                FROM complaints c
                LEFT JOIN users u ON c.created_by = u.id
                LEFT JOIN users u2 ON c.assigned_to = u2.id
                WHERE (c.created_by = %s OR c.assigned_to = %s) 
                AND c.is_deleted = FALSE
                ORDER BY c.created_at DESC
            """, (session['user_id'], session['user_id']))
        else:
            cursor.execute("""
                SELECT c.*, u.username as created_by_name, u2.username as assigned_to_name
                FROM complaints c
                LEFT JOIN users u ON c.created_by = u.id
                LEFT JOIN users u2 ON c.assigned_to = u2.id
                WHERE c.created_by = %s AND c.is_deleted = FALSE
                ORDER BY c.created_at DESC
            """, (session['user_id'],))
        
        complaints = cursor.fetchall()
        
        cursor.execute("SELECT DISTINCT category FROM complaints WHERE category IS NOT NULL AND is_deleted = FALSE")
        categories = [row['category'] for row in cursor.fetchall()]
        
        statuses = ['pending', 'in_progress', 'resolved', 'rejected']
        
    except Exception as e:
        print(f"View complaints error: {e}")
        flash('Error loading complaints!', 'danger')
        return render_template('errors/500.html')
    finally:
        cursor.close()
        conn.close()
    
    return render_template('complaints/view_complaints.html', 
                         complaints=complaints, 
                         categories=categories, 
                         statuses=statuses)

@app.route('/complaints/create', methods=['GET', 'POST'])
@login_required
def create_complaint():
    """Create new complaint"""
    if request.method == 'POST':
        title = request.form.get('title', '').strip()
        description = request.form.get('description', '').strip()
        category = request.form.get('category', 'other')
        priority = request.form.get('priority', 'medium')
        
        if not title or not description:
            flash('Title and description are required!', 'danger')
            return render_template('complaints/create_complaint.html')
        
        if len(title) > 200:
            flash('Title must be less than 200 characters!', 'danger')
            return render_template('complaints/create_complaint.html')
        
        conn = get_db_connection()
        if not conn:
            flash('Database error!', 'danger')
            return render_template('complaints/create_complaint.html')
        
        try:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO complaints (title, description, category, priority, created_by)
                VALUES (%s, %s, %s, %s, %s)
            """, (title, description, category, priority, session['user_id']))
            
            complaint_id = cursor.lastrowid
            conn.commit()
            
            log_audit(session['user_id'], 'CREATE_COMPLAINT', 'complaints', complaint_id)
            
            flash('Complaint submitted successfully!', 'success')
            return redirect(url_for('view_complaints'))
            
        except Exception as e:
            conn.rollback()
            flash(f'Error creating complaint: {e}', 'danger')
        finally:
            if 'cursor' in locals():
                cursor.close()
            conn.close()
    
    return render_template('complaints/create_complaint.html')

@app.route('/complaints/<int:complaint_id>/edit', methods=['GET', 'POST'])
@login_required
def edit_complaint(complaint_id):
    """Edit complaint - FIXED VERSION"""
    conn = get_db_connection()
    if not conn:
        flash('Database error!', 'danger')
        return redirect(url_for('view_complaints'))
    
    try:
        cursor = conn.cursor(dictionary=True)
        
        cursor.execute("""
            SELECT c.*, u.username as created_by_name 
            FROM complaints c 
            LEFT JOIN users u ON c.created_by = u.id 
            WHERE c.id = %s
        """, (complaint_id,))
        complaint = cursor.fetchone()
        
        if not complaint:
            flash('Complaint not found!', 'danger')
            return redirect(url_for('view_complaints'))
        
        if session['user_role'] != 'admin' and complaint['created_by'] != session['user_id']:
            flash('You do not have permission to edit this complaint!', 'danger')
            return redirect(url_for('view_complaints'))
        
        if request.method == 'POST':
            title = request.form.get('title', '').strip()
            description = request.form.get('description', '').strip()
            category = request.form.get('category', 'other')
            status = request.form.get('status', 'pending')
            priority = request.form.get('priority', 'medium')
            
            print(f"DEBUG: Updating complaint {complaint_id}")
            print(f"Title: {title}, Status: {status}, Priority: {priority}")
            
            assigned_to = None
            if session['user_role'] == 'admin':
                assigned_to_str = request.form.get('assigned_to', '')
                if assigned_to_str and assigned_to_str.isdigit():
                    assigned_to = int(assigned_to_str)
            
            if not title or not description:
                flash('Title and description are required!', 'danger')
                teachers = []
                if session['user_role'] == 'admin':
                    cursor.execute("SELECT id, username FROM users WHERE role = 'teacher'")
                    teachers = cursor.fetchall()
                
                return render_template('complaints/edit_complaint.html', 
                                     complaint=complaint, 
                                     teachers=teachers)
            
            # FIXED: Update query
            if session['user_role'] == 'admin':
                cursor.execute("""
                    UPDATE complaints 
                    SET title = %s, description = %s, category = %s, 
                        status = %s, priority = %s, assigned_to = %s,
                        updated_at = NOW()
                    WHERE id = %s
                """, (title, description, category, status, priority, assigned_to, complaint_id))
            else:
                cursor.execute("""
                    UPDATE complaints 
                    SET title = %s, description = %s, category = %s, priority = %s,
                        updated_at = NOW()
                    WHERE id = %s
                """, (title, description, category, priority, complaint_id))
            
            rows_affected = cursor.rowcount
            conn.commit()
            
            print(f"DEBUG: Rows affected: {rows_affected}")
            
            log_audit(session['user_id'], 'UPDATE_COMPLAINT', 'complaints', complaint_id)
            
            flash('Complaint updated successfully!', 'success')
            return redirect(url_for('view_complaints'))
        
        teachers = []
        if session['user_role'] == 'admin':
            cursor.execute("SELECT id, username FROM users WHERE role = 'teacher'")
            teachers = cursor.fetchall()
        
        return render_template('complaints/edit_complaint.html', 
                             complaint=complaint, 
                             teachers=teachers)
        
    except Exception as e:
        print(f"Edit complaint error: {e}")
        import traceback
        traceback.print_exc()
        flash('Error editing complaint!', 'danger')
        return redirect(url_for('view_complaints'))
    finally:
        if 'cursor' in locals():
            cursor.close()
        conn.close()

@app.route('/complaints/<int:complaint_id>/delete', methods=['POST'])
@login_required
@role_required('admin')
def delete_complaint(complaint_id):
    """Delete complaint (soft delete - admin only)"""
    conn = get_db_connection()
    if not conn:
        flash('Database error!', 'danger')
        return redirect(url_for('view_complaints'))
    
    try:
        cursor = conn.cursor()
        cursor.execute("UPDATE complaints SET is_deleted = TRUE WHERE id = %s", (complaint_id,))
        conn.commit()
        
        log_audit(session['user_id'], 'DELETE_COMPLAINT', 'complaints', complaint_id)
        
        flash('Complaint deleted successfully!', 'success')
    except Exception as e:
        flash(f'Error deleting complaint: {e}', 'danger')
    finally:
        if 'cursor' in locals():
            cursor.close()
        conn.close()
    
    return redirect(url_for('view_complaints'))

# ===================== API ENDPOINTS =====================
@app.route('/api/complaints', methods=['GET'])
@login_required
def api_get_complaints():
    """API endpoint to get complaints (for AJAX)"""
    conn = get_db_connection()
    if not conn:
        return jsonify({'error': 'Database error'}), 500
    
    try:
        cursor = conn.cursor(dictionary=True)
        
        if session['user_role'] == 'admin':
            cursor.execute("""
                SELECT c.*, u.username as created_by_name
                FROM complaints c
                LEFT JOIN users u ON c.created_by = u.id
                WHERE c.is_deleted = FALSE
                ORDER BY c.created_at DESC
            """)
        elif session['user_role'] == 'teacher':
            cursor.execute("""
                SELECT c.*, u.username as created_by_name
                FROM complaints c
                LEFT JOIN users u ON c.created_by = u.id
                WHERE (c.created_by = %s OR c.assigned_to = %s) 
                AND c.is_deleted = FALSE
                ORDER BY c.created_at DESC
            """, (session['user_id'], session['user_id']))
        else:
            cursor.execute("""
                SELECT c.*, u.username as created_by_name
                FROM complaints c
                LEFT JOIN users u ON c.created_by = u.id
                WHERE c.created_by = %s AND c.is_deleted = FALSE
                ORDER BY c.created_at DESC
            """, (session['user_id'],))
        
        complaints = cursor.fetchall()
        
        for complaint in complaints:
            if complaint.get('created_at'):
                complaint['created_at'] = str(complaint['created_at'])
            if complaint.get('updated_at'):
                complaint['updated_at'] = str(complaint['updated_at'])
        
        return jsonify(complaints)
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500
    finally:
        if 'cursor' in locals():
            cursor.close()
        conn.close()

@app.route('/api/user-info')
@login_required
def api_user_info():
    """API endpoint to get current user info"""
    return jsonify({
        'user_id': session.get('user_id'),
        'username': session.get('username'),
        'role': session.get('user_role')
    })

# ===================== ERROR HANDLERS =====================
@app.errorhandler(404)
def page_not_found(e):
    return render_template('errors/404.html'), 404

@app.errorhandler(401)
def unauthorized(e):
    return render_template('errors/401.html'), 401

@app.errorhandler(403)
def forbidden(e):
    return render_template('errors/401.html'), 403

@app.errorhandler(500)
def internal_server_error(e):
    return render_template('errors/500.html'), 500

# ===================== MAIN EXECUTION =====================
if __name__ == '__main__':
    print("="*50)
    print("CAMPUS HUB - Starting Server")
    print("="*50)
    
    conn = get_db_connection()
    if conn:
        print("✅ Database connection successful!")
        conn.close()
    else:
        print("⚠️ Database connection failed!")
        print("Run 'database_setup.py' first to setup database")
        print("Or check MySQL service is running")
    
    print(f"\n🌐 Server running at: http://localhost:5000")
    print("📝 Test Accounts:")
    print("   - Admin:     admin / password123")
    print("   - Teacher:   teacher1 / password123")
    print("   - Student:   student1 / password123")
    print("="*50)
    
    app.run(debug=True, host='0.0.0.0', port=5000)