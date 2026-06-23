# -*- coding: utf-8 -*-
import os
import datetime
from fastapi import FastAPI, Form, Request, Depends, HTTPException, status
from fastapi.responses import HTMLResponse, RedirectResponse, JSONResponse
from fastapi.security import HTTPBasic, HTTPBasicCredentials
from sqlalchemy import (create_engine, Column, Integer, String, Float,
                        DateTime, ForeignKey)
from sqlalchemy.orm import sessionmaker, declarative_base, relationship

# ----------------------------------------------------------------------
# Database setup
# ----------------------------------------------------------------------
DATABASE_URL = "sqlite:///./hair_salon.db"
engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


class Client(Base):
    __tablename__ = "clients"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    phone = Column(String, nullable=False)
    email = Column(String, nullable=False)
    registration_date = Column(DateTime, default=datetime.datetime.utcnow)


class Service(Base):
    __tablename__ = "services"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    description = Column(String, nullable=False)
    price = Column(Float, nullable=False)
    duration_minutes = Column(Integer, nullable=False)


class Appointment(Base):
    __tablename__ = "appointments"
    id = Column(Integer, primary_key=True, index=True)
    client_id = Column(Integer, ForeignKey("clients.id"))
    service_id = Column(Integer, ForeignKey("services.id"))
    staff_id = Column(Integer, ForeignKey("staff.id"), nullable=True)
    datetime = Column(DateTime, nullable=False)
    status = Column(String, default="pending")  # pending, confirmed, cancelled
    notes = Column(String, nullable=True)

    client = relationship("Client")
    service = relationship("Service")
    staff = relationship("Staff", back_populates="appointments")


class Staff(Base):
    __tablename__ = "staff"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    role = Column(String, nullable=False)
    email = Column(String, nullable=False)
    password_hash = Column(String, nullable=False)

    appointments = relationship("Appointment", back_populates="staff")


class GalleryImage(Base):
    __tablename__ = "gallery_images"
    id = Column(Integer, primary_key=True, index=True)
    service_id = Column(Integer, ForeignKey("services.id"), nullable=True)
    url = Column(String, nullable=False)
    description = Column(String, nullable=True)
    upload_date = Column(DateTime, default=datetime.datetime.utcnow)


def init_db():
    """Create tables and populate default services if empty."""
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    if db.query(Service).count() == 0:
        default_services = [
            Service(name="Hair Cut", description="Standard haircut", price=25.0, duration_minutes=30),
            Service(name="Color", description="Full hair coloring", price=80.0, duration_minutes=90),
            Service(name="Styling", description="Special occasion styling", price=45.0, duration_minutes=45),
        ]
        db.add_all(default_services)
        db.commit()
    db.close()


# ----------------------------------------------------------------------
# FastAPI app
# ----------------------------------------------------------------------
app = FastAPI()
security = HTTPBasic()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def get_current_admin(credentials: HTTPBasicCredentials = Depends(security)):
    """Simple HTTP‑Basic auth using environment variables."""
    admin_user = os.environ.get("ADMIN_USER", "admin")
    admin_pass = os.environ.get("ADMIN_PASS", "admin")
    if credentials.username != admin_user or credentials.password != admin_pass:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid credentials",
            headers={"WWW-Authenticate": "Basic"},
        )
    return credentials.username


@app.on_event("startup")
def startup_event():
    init_db()


# ----------------------------------------------------------------------
# HTML rendering helpers
# ----------------------------------------------------------------------
def render_home_page(db):
    services = db.query(Service).all()
    service_cards = ""
    for s in services:
        service_cards += f"""
        <div class="col-md-4 mb-4">
            <div class="card h-100">
                <div class="card-body">
                    <h5 class="card-title">{s.name}</h5>
                    <p class="card-text">{s.description}</p>
                    <p class="card-text"><strong>${s.price:.2f}</strong></p>
                </div>
            </div>
        </div>
        """

    html_content = f"""
    <!doctype html>
    <html lang="en">
    <head>
        <meta charset="utf-8">
        <title>Hair Salon</title>
        <meta name="viewport" content="width=device-width, initial-scale=1">
        <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.2/dist/css/bootstrap.min.css" rel="stylesheet">
        <style>
            body {{ background-color: #f5f7fa; }}
            .header {{ background-color: #4A90E2; color: white; padding: 1rem; }}
            .footer {{ background-color: #333; color: #ddd; padding: 1rem; text-align: center; }}
        </style>
    </head>
    <body>
        <header class="header d-flex justify-content-between align-items-center">
            <h1 class="h3 m-0">Hair Salon</h1>
            <nav>
                <a href="/" class="text-white me-3">Home</a>
                <a href="/history" class="text-white me-3">Our Story</a>
                <a href="#services" class="text-white me-3">Services</a>
                <a href="#book" class="text-white">Book</a>
            </nav>
        </header>

        <main class="container my-4">
            <section class="mb-5">
                <h2 class="mb-3">Welcome to our Salon</h2>
                <p>We offer professional hair care services in a friendly environment.</p>
                <button class="btn btn-primary" data-bs-toggle="modal" data-bs-target="#bookModal">Reserve Appointment</button>
            </section>

            <section id="services" class="row">
                {service_cards}
            </section>
        </main>

        <!-- Booking Modal -->
        <div class="modal fade" id="bookModal" tabindex="-1" aria-labelledby="bookModalLabel" aria-hidden="true">
          <div class="modal-dialog">
            <div class="modal-content">
              <form method="post" action="/book">
                <div class="modal-header">
                  <h5 class="modal-title" id="bookModalLabel">Book an Appointment</h5>
                  <button type="button" class="btn-close" data-bs-dismiss="modal" aria-label="Close"></button>
                </div>
                <div class="modal-body">
                  <div class="mb-3">
                    <label for="service_id" class="form-label">Service</label>
                    <select class="form-select" name="service_id" required>
                      <option value="">Select a service</option>
                      {"".join([f'<option value="{s.id}">{s.name} (${s.price:.2f})</option>' for s in services])}
                    </select>
                  </div>
                  <div class="mb-3">
                    <label class="form-label">Date</label>
                    <input type="date" class="form-control" name="date" required>
                  </div>
                  <div class="mb-3">
                    <label class="form-label">Time</label>
                    <input type="time" class="form-control" name="time" required>
                  </div>
                  <div class="mb-3">
                    <label class="form-label">Name</label>
                    <input type="text" class="form-control" name="name" placeholder="Your name" required>
                  </div>
                  <div class="mb-3">
                    <label class="form-label">Phone</label>
                    <input type="text" class="form-control" name="phone" placeholder="Phone number" required>
                  </div>
                  <div class="mb-3">
                    <label class="form-label">Email</label>
                    <input type="email" class="form-control" name="email" placeholder="email@example.com" required>
                  </div>
                </div>
                <div class="modal-footer">
                  <button type="button" class="btn btn-secondary" data-bs-dismiss="modal">Close</button>
                  <button type="submit" class="btn btn-primary">Confirm</button>
                </div>
              </form>
            </div>
          </div>
        </div>

        <footer class="footer">
            <p>&copy; 2024 Hair Salon. All rights reserved.</p>
        </footer>

        <script src="https://cdn.jsdelivr.net/npm/bootstrap@5.3.2/dist/js/bootstrap.bundle.min.js"></script>
    </body>
    </html>
    """
    return HTMLResponse(content=html_content)


def render_admin_page(db):
    appointments = db.query(Appointment).order_by(Appointment.datetime.desc()).all()
    rows = ""
    for a in appointments:
        rows += f"""
        <tr>
            <td>{a.id}</td>
            <td>{a.client.name}</td>
            <td>{a.service.name}</td>
            <td>{a.datetime.strftime('%Y-%m-%d %H:%M')}</td>
            <td>{a.status}</td>
            <td>
                <form method="post" action="/admin/update" class="d-inline">
                    <input type="hidden" name="appointment_id" value="{a.id}">
                    <select name="status" class="form-select form-select-sm d-inline w-auto">
                        <option value="pending" {"selected" if a.status=="pending" else ""}>pending</option>
                        <option value="confirmed" {"selected" if a.status=="confirmed" else ""}>confirmed</option>
                        <option value="cancelled" {"selected" if a.status=="cancelled" else ""}>cancelled</option>
                    </select>
                    <button type="submit" class="btn btn-sm btn-primary ms-1">Update</button>
                </form>
            </td>
        </tr>
        """

    html_content = f"""
    <!doctype html>
    <html lang="en">
    <head>
        <meta charset="utf-8">
        <title>Admin - Hair Salon</title>
        <meta name="viewport" content="width=device-width, initial-scale=1">
        <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.2/dist/css/bootstrap.min.css" rel="stylesheet">
        <style>
            body {{ background-color: #f5f7fa; }}
            .sidebar {{ min-width: 200px; background-color: #4A90E2; color: white; height: 100vh; }}
            .sidebar a {{ color: white; text-decoration: none; display: block; padding: 0.75rem; }}
            .sidebar a:hover {{ background-color: #357ABD; }}
        </style>
    </head>
    <body>
        <div class="d-flex">
            <div class="sidebar p-3">
                <h4>Admin Panel</h4>
                <a href="/admin">Appointments</a>
                <a href="/admin/services">Services</a>
                <a href="/admin/gallery">Gallery</a>
                <a href="/admin/users">Users</a>
            </div>
            <div class="flex-grow-1 p-4">
                <h2>Appointments</h2>
                <table class="table table-striped">
                    <thead>
                        <tr>
                            <th>ID</th>
                            <th>Client</th>
                            <th>Service</th>
                            <th>Date & Time</th>
                            <th>Status</th>
                            <th>Action</th>
                        </tr>
                    </thead>
                    <tbody>
                        {rows}
                    </tbody>
                </table>
            </div>
        </div>
        <script src="https://cdn.jsdelivr.net/npm/bootstrap@5.3.2/dist/js/bootstrap.bundle.min.js"></script>
    </body>
    </html>
    """
    return HTMLResponse(content=html_content)


def render_history_page():
    """Page that tells the story of the salon."""
    html_content = """
    <!doctype html>
    <html lang="en">
    <head>
        <meta charset="utf-8">
        <title>Our Story - Hair Salon</title>
        <meta name="viewport" content="width=device-width, initial-scale=1">
        <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.2/dist/css/bootstrap.min.css" rel="stylesheet">
        <style>
            body { background-color: #f5f7fa; }
            .header { background-color: #4A90E2; color: white; padding: 1rem; }
            .footer { background-color: #333; color: #ddd; padding: 1rem; text-align: center; }
            .story { max-width: 800px; margin: auto; padding: 2rem 0; }
        </style>
    </head>
    <body>
        <header class="header d-flex justify-content-between align-items-center">
            <h1 class="h3 m-0">Hair Salon</h1>
            <nav>
                <a href="/" class="text-white me-3">Home</a>
                <a href="/history" class="text-white me-3">Our Story</a>
                <a href="/admin" class="text-white">Admin</a>
            </nav>
        </header>

        <main class="container story">
            <h2 class="mb-4">Our Story</h2>
            <p>
                Founded in 2010, our salon began as a small family‑run shop in the heart of the city.
                With a passion for style and a dedication to quality, we quickly became known for
                our personalized service and cutting‑edge techniques.
            </p>
            <p>
                Over the years, we have expanded our team to include talented stylists, colorists,
                and reception staff, each sharing a love for helping clients look and feel their
                best. Our mission remains the same: to provide a welcoming environment where every
                client receives expert care and leaves with confidence.
            </p>
            <p>
                Today, we continue to innovate, offering the latest trends in hair care while
                preserving the warm, community‑focused spirit that started it all.
            </p>
        </main>

        <footer class="footer">
            <p>&copy; 2024 Hair Salon. All rights reserved.</p>
        </footer>

        <script src="https://cdn.jsdelivr.net/npm/bootstrap@5.3.2/dist/js/bootstrap.bundle.min.js"></script>
    </body>
    </html>
    """
    return HTMLResponse(content=html_content)


# ----------------------------------------------------------------------
# Routes
# ----------------------------------------------------------------------
@app.get("/", response_class=HTMLResponse)
def read_root(request: Request, db: SessionLocal = Depends(get_db)):
    return render_home_page(db)


@app.get("/history", response_class=HTMLResponse)
def history_page():
    return render_history_page()


@app.post("/book")
def book_appointment(
    service_id: int = Form(...),
    date: str = Form(...),
    time: str = Form(...),
    name: str = Form(...),
    phone: str = Form(...),
    email: str = Form(...),
    db: SessionLocal = Depends(get_db),
):
    # Find or create client
    client = db.query(Client).filter(Client.email == email).first()
    if not client:
        client = Client(name=name, phone=phone, email=email)
        db.add(client)
        db.commit()
        db.refresh(client)

    # Combine date and time
    dt_str = f"{date} {time}"
    appointment_dt = datetime.datetime.strptime(dt_str, "%Y-%m-%d %H:%M")

    # Create appointment
    appointment = Appointment(
        client_id=client.id,
        service_id=service_id,
        datetime=appointment_dt,
        status="pending",
    )
    db.add(appointment)
    db.commit()

    # TODO: integrate email sending using environment variables (MAIL_*)
    return RedirectResponse(url="/", status_code=303)


@app.get("/admin", response_class=HTMLResponse)
def admin_dashboard(
    credentials: HTTPBasicCredentials = Depends(security),
    db: SessionLocal = Depends(get_db),
):
    get_current_admin(credentials)  # raises 401 if invalid
    return render_admin_page(db)


@app.post("/admin/update")
def update_appointment_status(
    appointment_id: int = Form(...),
    status: str = Form(...),
    credentials: HTTPBasicCredentials = Depends(security),
    db: SessionLocal = Depends(get_db),
):
    get_current_admin(credentials)
    appointment = db.query(Appointment).filter(Appointment.id == appointment_id).first()
    if appointment:
        appointment.status = status
        db.commit()
    return RedirectResponse(url="/admin", status_code=303)


# ----------------------------------------------------------------------
# Simple API endpoints (optional)
# ----------------------------------------------------------------------
@app.get("/services", response_class=JSONResponse)
def list_services(db: SessionLocal = Depends(get_db)):
    services = db.query(Service).all()
    return [
        {
            "id": s.id,
            "name": s.name,
            "description": s.description,
            "price": s.price,
            "duration_minutes": s.duration_minutes,
        }
        for s in services
    ]


@app.get("/availability")
def check_availability(service_id: int, date: str, db: SessionLocal = Depends(get_db)):
    """Return free time slots for a given service on a specific date."""
    service = db.query(Service).filter(Service.id == service_id).first()
    if not service:
        raise HTTPException(status_code=404, detail="Service not found")

    # Salon working hours: 09:00 – 18:00
    start = datetime.datetime.strptime(date, "%Y-%m-%d").replace(hour=9, minute=0)
    end = datetime.datetime.strptime(date, "%Y-%m-%d").replace(hour=18, minute=0)
    slot = datetime.timedelta(minutes=service.duration_minutes)

    occupied = (
        db.query(Appointment)
        .filter(Appointment.service_id == service_id)
        .filter(Appointment.datetime >= start, Appointment.datetime < end)
        .all()
    )
    occupied_times = {a.datetime for a in occupied}
    free_slots = []
    current = start
    while current + slot <= end:
        if current not in occupied_times:
            free_slots.append(current.strftime("%H:%M"))
        current += slot
    return {"free_slots": free_slots}


# ----------------------------------------------------------------------
# Run
# ----------------------------------------------------------------------
if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        app,
        host="0.0.0.0",
        port=int(os.environ.get("PORT", 10000)),
    )