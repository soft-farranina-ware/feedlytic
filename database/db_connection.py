import mysql.connector
import streamlit as st


def get_connection():
    """Create and return a MySQL database connection."""
    try:
        conn = mysql.connector.connect(
            host="localhost",
            port=3307,
            user="root",
            password="",
            database="feedlytic_db",
            autocommit=True,
            connection_timeout=5
        )
        return conn
    except mysql.connector.Error as e:
        st.error(f"❌ Database connection failed. Please ensure XAMPP MySQL is running.\n\nError: {e}")
        return None


def init_database():
    """Initialize the database schema — create tables if they don't exist."""
    try:
        # Connect without specifying database first to create it
        conn = mysql.connector.connect(
            host="localhost",
            port=3307,
            user="root",
            password="",
            connection_timeout=5
        )
        cursor = conn.cursor()
        cursor.execute("CREATE DATABASE IF NOT EXISTS feedlytic_db CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;")
        cursor.execute("USE feedlytic_db;")

        # 1. Business table  (businessID = readable VARCHAR, e.g. "BIZ-001")
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS Business (
                businessID   VARCHAR(20) PRIMARY KEY,
                businessName VARCHAR(255) NOT NULL,
                industryType VARCHAR(100),
                businessLocation VARCHAR(255)
            );
        """)

        # 2. User table  (userID = readable VARCHAR, e.g. "OWN-001" / "EMP-001")
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS User (
                userID      VARCHAR(20) PRIMARY KEY,
                businessID  VARCHAR(20),
                email       VARCHAR(255) UNIQUE NOT NULL,
                name        VARCHAR(255) NOT NULL,
                password    VARCHAR(255) NOT NULL,
                role        ENUM('Owner', 'Employee') NOT NULL DEFAULT 'Employee',
                FOREIGN KEY (businessID) REFERENCES Business(businessID) ON DELETE SET NULL
            );
        """)

        # 3. FeedbackFile table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS FeedbackFile (
                fileID     INT AUTO_INCREMENT PRIMARY KEY,
                userID     VARCHAR(20) NOT NULL,
                fileName   VARCHAR(255) NOT NULL,
                uploadDate DATETIME DEFAULT CURRENT_TIMESTAMP,
                status     VARCHAR(50) DEFAULT 'processed',
                FOREIGN KEY (userID) REFERENCES User(userID) ON DELETE CASCADE
            );
        """)

        # 4. AnalysisResult table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS AnalysisResult (
                resultID    INT AUTO_INCREMENT PRIMARY KEY,
                fileID      INT NOT NULL,
                rawText     TEXT,
                cleanedText TEXT,
                sentiment   VARCHAR(20),
                aspect      VARCHAR(50),
                FOREIGN KEY (fileID) REFERENCES FeedbackFile(fileID) ON DELETE CASCADE
            );
        """)

        # 5. Report table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS Report (
                reportID      INT AUTO_INCREMENT PRIMARY KEY,
                userID        VARCHAR(20) NOT NULL,
                generatedDate DATETIME DEFAULT CURRENT_TIMESTAMP,
                reportType    VARCHAR(100),
                isRead        TINYINT(1) NOT NULL DEFAULT 0,
                FOREIGN KEY (userID) REFERENCES User(userID) ON DELETE CASCADE
            );
        """)

        conn.commit()
        conn.close()
        return True
    except mysql.connector.Error as e:
        st.error(f"❌ Database initialization failed: {e}")
        return False


# ─────────────────────────────────────────────────────────────────────────────
# ID generators
# ─────────────────────────────────────────────────────────────────────────────

def generate_business_id() -> str:
    """
    Generate the next BIZ-XXX id by finding the highest existing number.
    Returns e.g. "BIZ-001", "BIZ-002", …
    Uses MAX instead of COUNT so deletions never cause a duplicate ID.
    """
    result = execute_query(
        "SELECT IFNULL(MAX(CAST(SUBSTRING(businessID, 5) AS UNSIGNED)), 0) AS max_num FROM Business",
        fetch=True
    )
    max_num = int(result[0]["max_num"]) if result else 0
    return f"BIZ-{max_num + 1:03d}"


def generate_user_id(role: str) -> str:
    """
    Generate the next role-specific user ID.
    Owner    → OWN-001, OWN-002, …
    Employee → EMP-001, EMP-002, …
    Uses MAX instead of COUNT so deletions never cause a duplicate ID.
    """
    prefix = "OWN" if role == "Owner" else "EMP"
    result = execute_query(
        "SELECT IFNULL(MAX(CAST(SUBSTRING(userID, 5) AS UNSIGNED)), 0) AS max_num "
        "FROM User WHERE role = %s",
        (role,),
        fetch=True
    )
    max_num = int(result[0]["max_num"]) if result else 0
    return f"{prefix}-{max_num + 1:03d}"


def execute_query(query, params=None, fetch=False):
    """Execute a query and optionally return results."""
    conn = get_connection()
    if not conn:
        return None
    try:
        cursor = conn.cursor(dictionary=True)
        cursor.execute(query, params or ())
        if fetch:
            result = cursor.fetchall()
            conn.close()
            return result
        conn.commit()
        last_id = cursor.lastrowid
        conn.close()
        return last_id
    except mysql.connector.Error as e:
        st.error(f"❌ Query error: {e}")
        if conn:
            conn.close()
        return None
