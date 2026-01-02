import mysql.connector

def getConnection():
    return mysql.connector.connect(
        host="localhost",
        user="root",
        password="HeMaLaThA@12",
        database="notes_system"
    )
