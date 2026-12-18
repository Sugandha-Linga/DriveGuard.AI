
import sqlite3

connection = sqlite3.connect("driveguard.db")

cursor = connection.cursor()

cursor.execute("""
    SELECT name
    FROM sqlite_master
    WHERE type = 'table'
""")

tables = cursor.fetchall()

print("\nDRIVEGUARD AI DATABASE TABLES")
print("--------------------------------")

for table in tables:
    print(table[0])

connection.close()
