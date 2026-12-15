import psycopg2

def obtine_conexiune():
    try:
        conn = psycopg2.connect(
            host="localhost",
            database="curierat_db",  # Pune numele bazei de date create de tine în pgAdmin
            user="postgres",
            password="1234",    # Pune parola ta de la PostgreSQL
            port="5432"
        )
        return conn
    except Exception as e:
        print(f"Eroare la conectarea cu baza de date: {e}")
        raise