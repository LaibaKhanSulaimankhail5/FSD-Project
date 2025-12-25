import mysql.connector
import bcrypt

DB_NAME = "campus_hub"

# ============================================================
# 🔧 Create MySQL Connection (no database)
# ============================================================
def connect_mysql():
    return mysql.connector.connect(
        host="localhost",
        user="root",
        password="laiba",
        auth_plugin="mysql_native_password"
    )


# ============================================================
# 🔧 Create MySQL Connection (with database)
# ============================================================
def connect_db():
    return mysql.connector.connect(
        host="localhost",
        user="root",
        password="laiba",
        database=DB_NAME,
        auth_plugin="mysql_native_password"
    )


# ============================================================
# 🚀 Create Database
# ============================================================
def create_database(cursor):
    cursor.execute(f"CREATE DATABASE IF NOT EXISTS {DB_NAME}")
    cursor.execute(f"USE {DB_NAME}")


# ============================================================
# 🏛 CREATE TABLES
# ============================================================
def create_tables(cursor):
    # --- USERS TABLE ---
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INT AUTO_INCREMENT PRIMARY KEY,
            username VARCHAR(50) UNIQUE NOT NULL,
            email VARCHAR(100) UNIQUE NOT NULL,
            password_hash VARCHAR(255) NOT NULL,
            role ENUM('student', 'teacher', 'admin') DEFAULT 'student',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

            security_question VARCHAR(255),
            security_answer VARCHAR(255),

            INDEX(username),
            INDEX(email)
        )
    """)

    # --- COMPLAINTS TABLE ---
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS complaints (
            id INT AUTO_INCREMENT PRIMARY KEY,
            title VARCHAR(200) NOT NULL,
            description TEXT NOT NULL,

            category ENUM(
                'academic', 'hostel', 'library', 
                'facility', 'technical', 'other'
            ),

            status ENUM('pending','in_progress','resolved','rejected') DEFAULT 'pending',
            priority ENUM('low','medium','high') DEFAULT 'medium',

            created_by INT,
            assigned_to INT NULL,

            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP 
                DEFAULT CURRENT_TIMESTAMP 
                ON UPDATE CURRENT_TIMESTAMP,

            is_deleted BOOLEAN DEFAULT FALSE,

            FOREIGN KEY (created_by) REFERENCES users(id) ON DELETE CASCADE,
            FOREIGN KEY (assigned_to) REFERENCES users(id) ON DELETE SET NULL,

            INDEX(category),
            INDEX(status),
            INDEX(priority)
        )
    """)

    # --- AUDIT LOG TABLE ---
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS audit_log (
            id INT AUTO_INCREMENT PRIMARY KEY,
            user_id INT,
            action VARCHAR(100),
            table_name VARCHAR(50),
            record_id INT,
            old_values TEXT,
            new_values TEXT,
            timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,

            INDEX(action),
            INDEX(table_name)
        )
    """)


# ============================================================
# 🧪 INSERT TEST DATA
# ============================================================
def insert_test_data(cursor):
    cursor.execute("SELECT COUNT(*) FROM users")
    count = cursor.fetchone()[0]

    if count > 0:
        print(f"➡️ {count} users already exist. Skipping test data.")
        return

    print("🧪 Adding demo test users...")

    hashed = bcrypt.hashpw("password123".encode(), bcrypt.gensalt()).decode()

    users = [
        ("admin","admin@campus.com",hashed,"admin","Your pet name?","Max"),
        ("teacher1","teacher@campus.com",hashed,"teacher","Your pet name?","Max"),
        ("student1","student@campus.com",hashed,"student","Your pet name?","Max"),
        ("student2","student2@campus.com",hashed,"student","Birth city?","Delhi"),
    ]

    cursor.executemany("""
        INSERT INTO users (username,email,password_hash,role,security_question,security_answer)
        VALUES (%s,%s,%s,%s,%s,%s)
    """, users)

    print("🧪 Adding sample complaints...")

    complaints = [
        ("WiFi not working", "Very slow in room 205", "hostel", "pending", "high", 3, None),
        ("Library books missing", "CS302 books unavailable", "library", "pending", "medium", 3, 2),
        ("Project submission issue", "Portal not working", "academic", "in_progress", "high", 4, 2),
        ("Cafeteria is dirty", "Tables are not clean", "other", "resolved", "low", 3, None)
    ]

    cursor.executemany("""
        INSERT INTO complaints (title,description,category,status,priority,created_by,assigned_to)
        VALUES (%s,%s,%s,%s,%s,%s,%s)
    """, complaints)


# ============================================================
# 🚀 MAIN SETUP FUNCTION
# ============================================================
def setup_database():
    print("\n🚀 Starting Campus Hub Setup\n" + "="*55)

    try:
        conn = connect_mysql()
        cursor = conn.cursor()

        print("🔗 Connected to MySQL")
        print("📦 Creating database and tables...")

        create_database(cursor)
        create_tables(cursor)

        insert_test_data(cursor)

        conn.commit()

        # SUMMARY
        print("\n📊 Setup Completed Successfully!\n" + "="*55)
        cursor.execute("SHOW TABLES")
        for table in cursor.fetchall():
            cursor.execute(f"SELECT COUNT(*) FROM {table[0]}")
            print(f"  - {table[0]}: {cursor.fetchone()[0]} rows")

        print("\n🔑 Demo Login Accounts:")
        print("  • admin / password123")
        print("  • teacher1 / password123")
        print("  • student1 / password123")
        print("  • student2 / password123")

        cursor.close()
        conn.close()

        return True

    except mysql.connector.Error as e:
        print(f"\n❌ MySQL Error: {e}")
        return False

    except Exception as e:
        print(f"\n❌ Unexpected Error: {e}")
        return False


# ============================================================
# Run directly
# ============================================================
if __name__ == "__main__":
    setup_database()
    input("\nPress Enter to exit...")
