# -*- coding: utf-8 -*-
import os
from fastapi import FastAPI, Form
from fastapi.responses import HTMLResponse, RedirectResponse
from sqlalchemy import create_engine, Column, Integer, String
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker

# ----------------------------------------------------------------------
# Database setup (SQLite, creates file and table automatically)
# ----------------------------------------------------------------------
DATABASE_URL = "sqlite:///survey.db"
engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
Base = declarative_base()


class Survey(Base):
    __tablename__ = "survey"
    id = Column(Integer, primary_key=True, index=True)
    email = Column(String, nullable=False, index=True)
    feedback = Column(String, nullable=True)


Base.metadata.create_all(bind=engine)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# ----------------------------------------------------------------------
# FastAPI app
# ----------------------------------------------------------------------
app = FastAPI()


def get_all_entries():
    """Return list of all Survey rows."""
    db = SessionLocal()
    entries = db.query(Survey).order_by(Survey.id.desc()).all()
    db.close()
    return entries


@app.get("/", response_class=HTMLResponse)
def read_root():
    entries = get_all_entries()
    total = len(entries)

    # ------------------------------------------------------------------
    # Inline CSS for a clean, modern and responsive layout
    # ------------------------------------------------------------------
    style = """
    <style>
    body {font-family: Arial, Helvetica, sans-serif; margin:0; padding:0; background:#f4f4f4;}
    .container {max-width:800px; margin:auto; padding:20px;}
    h1 {text-align:center; color:#333;}
    form {background:#fff; padding:20px; border-radius:5px; box-shadow:0 2px 5px rgba(0,0,0,0.1);}
    input[type=text], textarea {width:100%; padding:10px; margin:8px 0; border:1px solid #ccc; border-radius:4px;}
    input[type=submit] {background:#28a745; color:#fff; border:none; padding:12px 20px; cursor:pointer; border-radius:4px;}
    input[type=submit]:hover {background:#218838;}
    table {width:100%; border-collapse:collapse; margin-top:20px;}
    th, td {padding:12px; border-bottom:1px solid #ddd; text-align:left;}
    th {background:#f8f8f8;}
    @media (max-width:600px) {
        .container {padding:10px;}
        input[type=submit] {width:100%;}
    }
    </style>
    """

    # ------------------------------------------------------------------
    # HTML page
    # ------------------------------------------------------------------
    html = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <meta charset="UTF-8">
        <title>TubeBot Survey</title>
        {style}
    </head>
    <body>
        <div class="container">
            <h1>TubeBot YouTube Automation Survey</h1>
            <form action="/submit" method="post">
                <label for="email">Gmail address:</label>
                <input type="text" id="email" name="email" placeholder="yourname@gmail.com" required>
                <label for="feedback">Your feedback (optional):</label>
                <textarea id="feedback" name="feedback" rows="4" placeholder="What do you think about TubeBot?"></textarea>
                <input type="submit" value="Submit">
            </form>

            <h2>Collected entries ({total})</h2>
            <table>
                <tr><th>ID</th><th>Email</th><th>Feedback</th></tr>
    """

    for entry in entries:
        feedback_display = entry.feedback if entry.feedback else ""
        html += f"<tr><td>{entry.id}</td><td>{entry.email}</td><td>{feedback_display}</td></tr>"

    html += """
            </table>
        </div>
    </body>
    </html>
    """
    return HTMLResponse(content=html)


@app.post("/submit")
def submit(email: str = Form(...), feedback: str = Form("")):
    # Simple validation: keep only Gmail addresses
    if not email.lower().endswith("@gmail.com"):
        # If not a Gmail address, ignore the submission (could also show error)
        return RedirectResponse(url="/", status_code=303)

    db = SessionLocal()
    new_entry = Survey(email=email, feedback=feedback)
    db.add(new_entry)
    db.commit()
    db.close()
    return RedirectResponse(url="/", status_code=303)


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=int(os.environ.get("PORT", 10000)))