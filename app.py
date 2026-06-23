# -*- coding: utf-8 -*-
import os
from datetime import datetime
from typing import List

from fastapi import FastAPI, Form, Request, Depends
from fastapi.responses import HTMLResponse, RedirectResponse
from sqlalchemy import (Column, DateTime, Float, Integer, String, create_engine,
                        func)
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import Session, sessionmaker

# ----------------------------------------------------------------------
# Database setup
# ----------------------------------------------------------------------
DATABASE_URL = "sqlite:///./data.db"
engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


class Item(Base):
    __tablename__ = "items"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    description = Column(String, nullable=False)
    price = Column(Float, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)


def init_db():
    Base.metadata.create_all(bind=engine)


# ----------------------------------------------------------------------
# FastAPI app
# ----------------------------------------------------------------------
app = FastAPI()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@app.on_event("startup")
def on_startup():
    init_db()


# ----------------------------------------------------------------------
# Helper to render the main page
# ----------------------------------------------------------------------
def render_main_page(request: Request, db: Session, message: str = "") -> HTMLResponse:
    items: List[Item] = db.query(Item).order_by(Item.id.desc()).all()
    total_items = len(items)
    total_price = db.query(func.sum(Item.price)).scalar() or 0.0

    # Inline CSS (responsive, clean)
    style = """
    <style>
    body {font-family:Arial,Helvetica,sans-serif;margin:0;padding:0;background:#f8f9fa;color:#212529;}
    .container {max-width:960px;margin:auto;padding:20px;}
    h1 {color:#0069d9;}
    form {margin-bottom:20px;background:#fff;padding:15px;border-radius:5px;box-shadow:0 0 5px rgba(0,0,0,0.1);}
    input, textarea {width:100%;padding:8px;margin:5px 0;border:1px solid #ced4da;border-radius:4px;}
    button {background:#28a745;color:#fff;border:none;padding:10px 15px;border-radius:4px;cursor:pointer;}
    button:hover {background:#218838;}
    table {width:100%;border-collapse:collapse;background:#fff;}
    th, td {padding:10px;border:1px solid #dee2e6;text-align:left;}
    th {background:#e9ecef;}
    .actions form {display:inline;}
    .msg {padding:10px;background:#d4edda;color:#155724;border:1px solid #c3e6cb;border-radius:4px;margin-bottom:15px;}
    @media (max-width:600px) {
        table, thead, tbody, th, td, tr {display:block;}
        th {position:absolute;top:-9999px;left:-9999px;}
        td {border:none;position:relative;padding-left:50%;}
        td:before {content:attr(data-label);position:absolute;left:10px;font-weight:bold;}
    }
    </style>
    """

    # Message block
    msg_html = f'<div class="msg">{message}</div>' if message else ""

    # Build rows
    rows_html = ""
    for item in items:
        rows_html += f"""
        <tr>
            <td data-label="ID">{item.id}</td>
            <td data-label="Name">{item.name}</td>
            <td data-label="Price">{item.price:.2f}</td>
            <td data-label="Created">{item.created_at.strftime('%Y-%m-%d %H:%M')}</td>
            <td data-label="Actions" class="actions">
                <a href="/edit/{item.id}">Edit</a>
                <form method="post" action="/delete" style="display:inline;">
                    <input type="hidden" name="id" value="{item.id}">
                    <button type="submit" onclick="return confirm('Delete this item?');">Delete</button>
                </form>
            </td>
        </tr>
        """

    html_content = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <title>Simple CRUD Web App</title>
        {style}
    </head>
    <body>
        <div class="container">
            <h1>Simple CRUD Web App</h1>
            {msg_html}
            <form method="post" action="/add">
                <h2>Add New Item</h2>
                <input type="text" name="name" placeholder="Name" required>
                <textarea name="description" placeholder="Description" rows="3" required></textarea>
                <input type="number" step="0.01" name="price" placeholder="Price" required>
                <button type="submit">Add Item</button>
            </form>

            <h2>Items List</h2>
            <p>Total items: {total_items} | Total price: {total_price:.2f}</p>
            <table>
                <thead>
                    <tr>
                        <th>ID</th><th>Name</th><th>Price</th><th>Created</th><th>Actions</th>
                    </tr>
                </thead>
                <tbody>
                    {rows_html if rows_html else '<tr><td colspan="5">No items yet.</td></tr>'}
                </tbody>
            </table>
        </div>
    </body>
    </html>
    """
    return HTMLResponse(content=html_content)


# ----------------------------------------------------------------------
# Routes
# ----------------------------------------------------------------------
@app.get("/", response_class=HTMLResponse)
def read_root(request: Request, db: Session = Depends(get_db)):
    return render_main_page(request, db)


@app.post("/add")
def add_item(
    name: str = Form(...),
    description: str = Form(...),
    price: float = Form(...),
    db: Session = Depends(get_db),
):
    new_item = Item(name=name, description=description, price=price)
    db.add(new_item)
    db.commit()
    return RedirectResponse(url="/", status_code=303)


@app.post("/delete")
def delete_item(id: int = Form(...), db: Session = Depends(get_db)):
    item = db.query(Item).filter(Item.id == id).first()
    if item:
        db.delete(item)
        db.commit()
    return RedirectResponse(url="/", status_code=303)


@app.get("/edit/{item_id}", response_class=HTMLResponse)
def edit_item_form(item_id: int, request: Request, db: Session = Depends(get_db)):
    item = db.query(Item).filter(Item.id == item_id).first()
    if not item:
        return RedirectResponse(url="/", status_code=303)

    style = """
    <style>
    body {font-family:Arial,Helvetica,sans-serif;margin:0;padding:0;background:#f8f9fa;color:#212529;}
    .container {max-width:600px;margin:auto;padding:20px;}
    h1 {color:#0069d9;}
    form {background:#fff;padding:15px;border-radius:5px;box-shadow:0 0 5px rgba(0,0,0,0.1);}
    input, textarea {width:100%;padding:8px;margin:5px 0;border:1px solid #ced4da;border-radius:4px;}
    button {background:#28a745;color:#fff;border:none;padding:10px 15px;border-radius:4px;cursor:pointer;}
    button:hover {background:#218838;}
    </style>
    """

    html_content = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <title>Edit Item</title>
        {style}
    </head>
    <body>
        <div class="container">
            <h1>Edit Item #{item.id}</h1>
            <form method="post" action="/update">
                <input type="hidden" name="id" value="{item.id}">
                <input type="text" name="name" value="{item.name}" required>
                <textarea name="description" rows="3" required>{item.description}</textarea>
                <input type="number" step="0.01" name="price" value="{item.price}" required>
                <button type="submit">Update Item</button>
            </form>
            <p><a href="/">Back to list</a></p>
        </div>
    </body>
    </html>
    """
    return HTMLResponse(content=html_content)


@app.post("/update")
def update_item(
    id: int = Form(...),
    name: str = Form(...),
    description: str = Form(...),
    price: float = Form(...),
    db: Session = Depends(get_db),
):
    item = db.query(Item).filter(Item.id == id).first()
    if item:
        item.name = name
        item.description = description
        item.price = price
        db.commit()
    return RedirectResponse(url="/", status_code=303)


# ----------------------------------------------------------------------
# Run with uvicorn (Render will use this entrypoint)
# ----------------------------------------------------------------------
if __name__ == "__main__":
    import os, uvicorn

    uvicorn.run(app, host="0.0.0.0", port=int(os.environ.get("PORT", 10000)))