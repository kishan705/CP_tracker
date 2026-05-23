import os
import psycopg2
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel

app = FastAPI()

# The server will inject your Neon Database URL here securely
DATABASE_URL = os.getenv("DATABASE_URL")

def get_db_connection():
    return psycopg2.connect(DATABASE_URL)

def init_db():
    if not DATABASE_URL:
        return 
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS questions (
            id SERIAL PRIMARY KEY,
            name TEXT NOT NULL,
            link TEXT NOT NULL,
            is_solved INTEGER DEFAULT 0
        )
    """)
    conn.commit()
    conn.close()

init_db()

class QuestionInput(BaseModel):
    name: str
    link: str

@app.get("/")
def get_home():
    return FileResponse("index.html")

@app.get("/questions")
def get_questions():
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT id, name, link, is_solved FROM questions ORDER BY id ASC")
    rows = cursor.fetchall()
    conn.close()
    
    return [
        {"id": r[0], "name": r[1], "link": r[2], "isSolved": bool(r[3])} 
        for r in rows
    ]

@app.post("/questions")
def add_question(data: QuestionInput):
    if not data.name or not data.link:
        raise HTTPException(status_code=400, detail="Name and link required")
        
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("INSERT INTO questions (name, link) VALUES (%s, %s)", (data.name, data.link))
    conn.commit()
    conn.close()
    return {"status": "success"}

@app.put("/questions/{q_id}")
def toggle_solved(q_id: int):
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute("SELECT is_solved FROM questions WHERE id = %s", (q_id,))
    row = cursor.fetchone()
    if not row:
        conn.close()
        raise HTTPException(status_code=404, detail="Question not found")
        
    new_status = 1 if row[0] == 0 else 0
    cursor.execute("UPDATE questions SET is_solved = %s WHERE id = %s", (new_status, q_id))
    conn.commit()
    conn.close()
    return {"status": "updated"}