import os

from fastapi import FastAPI, Request, Form, Depends
from fastapi.responses import RedirectResponse
from fastapi.templating import Jinja2Templates
from starlette.middleware.sessions import SessionMiddleware
from authlib.integrations.starlette_client import OAuth
from sqlalchemy import create_engine, Column, Integer, String
from sqlalchemy.orm import sessionmaker, declarative_base


# Config

# Internal Docker URL.
# Used by the student-app container to communicate with Keycloak.
KEYCLOAK_URL = os.getenv(
    "KEYCLOAK_URL",
    "http://keycloak:8080"
)

# Public URL.
# Used by the user's browser to access Keycloak.
KEYCLOAK_PUBLIC_URL = os.getenv(
    "KEYCLOAK_PUBLIC_URL",
    "http://localhost:8080"
)

REALM = os.getenv(
    "KEYCLOAK_REALM",
    "team-training"
)

CLIENT_ID = os.getenv(
    "CLIENT_ID",
    "student-app"
)

CLIENT_SECRET = os.getenv(
    "CLIENT_SECRET",
    "student-secret"
)

APP_URL = os.getenv(
    "APP_URL",
    "http://localhost:8001"
)

OTHER_APP_URL = os.getenv(
    "OTHER_APP_URL",
    "http://localhost:8002"
)

OTHER_APP_NAME = os.getenv(
    "OTHER_APP_NAME",
    "Book Catalog"
)


# Database

Base = declarative_base()

engine = create_engine(
    "sqlite:///./students.db",
    connect_args={"check_same_thread": False}
)

SessionLocal = sessionmaker(bind=engine)


class Student(Base):
    __tablename__ = "students"

    id = Column(
        Integer,
        primary_key=True,
        index=True
    )

    name = Column(
        String,
        nullable=False
    )

    email = Column(
        String,
        nullable=False
    )

    course = Column(
        String,
        nullable=False
    )


Base.metadata.create_all(bind=engine)


def get_db():
    db = SessionLocal()

    try:
        yield db
    finally:
        db.close()


# App + Keycloak OIDC client

app = FastAPI(
    title="Student Registry"
)

app.add_middleware(
    SessionMiddleware,
    secret_key="student-app-session-secret"
)

templates = Jinja2Templates(
    directory="templates"
)

oauth = OAuth()

oauth.register(
    name="keycloak",

    client_id=CLIENT_ID,
    client_secret=CLIENT_SECRET,

    # Browser-facing endpoint for login
    authorize_url=(
        f"{KEYCLOAK_PUBLIC_URL}/realms/{REALM}"
        "/protocol/openid-connect/auth"
    ),

    # Internal Docker endpoint for token exchange
    access_token_url=(
        f"{KEYCLOAK_URL}/realms/{REALM}"
        "/protocol/openid-connect/token"
    ),

    # Internal Docker endpoint for user information
    userinfo_endpoint=(
        f"{KEYCLOAK_URL}/realms/{REALM}"
        "/protocol/openid-connect/userinfo"
    ),

    # Internal Docker endpoint containing Keycloak's public signing keys.
    # Authlib uses this to verify the ID token.
    jwks_uri=(
        f"{KEYCLOAK_URL}/realms/{REALM}"
        "/protocol/openid-connect/certs"
    ),

    client_kwargs={
        "scope": "openid profile email"
    },
)


def current_user(request: Request):
    return request.session.get("user")


# Auth routes

@app.get("/")
async def home(request: Request):

    if not current_user(request):
        return RedirectResponse("/login")

    return RedirectResponse("/students")


@app.get("/login")
async def login(request: Request):

    redirect_uri = f"{APP_URL}/auth/callback"

    return await oauth.keycloak.authorize_redirect(
        request,
        redirect_uri
    )


@app.get("/auth/callback")
async def auth_callback(request: Request):

    try:
        token = await oauth.keycloak.authorize_access_token(
            request
        )
    except Exception:
        return RedirectResponse("/login")

    if not isinstance(token, dict):
        return RedirectResponse("/login")

    user = token.get("userinfo")

    request.session["user"] = (
        dict(user)
        if isinstance(user, dict)
        else {}
    )

    request.session["id_token"] = token.get(
        "id_token"
    )

    return RedirectResponse("/students")


@app.get("/logout")
async def logout(request: Request):

    id_token = request.session.get(
        "id_token"
    )

    request.session.clear()

    # Browser-facing Keycloak URL.
    logout_url = (
        f"{KEYCLOAK_PUBLIC_URL}/realms/{REALM}"
        "/protocol/openid-connect/logout"
        f"?post_logout_redirect_uri={APP_URL}"
        f"&client_id={CLIENT_ID}"
    )

    if id_token:
        logout_url += (
            f"&id_token_hint={id_token}"
        )

    return RedirectResponse(logout_url)


# Template context

def ctx(
    request: Request,
    **extra
):
    base = {
        "request": request,
        "user": current_user(request),
        "other_app_url": OTHER_APP_URL,
        "other_app_name": OTHER_APP_NAME,
    }

    base.update(extra)

    return base


# Student CRUD routes

@app.get("/students")
async def list_students(
    request: Request,
    db=Depends(get_db)
):

    if not current_user(request):
        return RedirectResponse("/login")

    students = (
        db.query(Student)
        .order_by(Student.id)
        .all()
    )

    return templates.TemplateResponse(
        "students.html",
        ctx(
            request,
            students=students
        )
    )


@app.get("/students/new")
async def new_student_form(
    request: Request
):

    if not current_user(request):
        return RedirectResponse("/login")

    return templates.TemplateResponse(
        "student_form.html",
        ctx(
            request,
            student=None
        )
    )


@app.post("/students/new")
async def create_student(
    request: Request,
    name: str = Form(...),
    email: str = Form(...),
    course: str = Form(...),
    db=Depends(get_db),
):

    if not current_user(request):
        return RedirectResponse("/login")

    db.add(
        Student(
            name=name,
            email=email,
            course=course
        )
    )

    db.commit()

    return RedirectResponse(
        "/students",
        status_code=303
    )


@app.get("/students/{student_id}/edit")
async def edit_student_form(
    student_id: int,
    request: Request,
    db=Depends(get_db)
):

    if not current_user(request):
        return RedirectResponse("/login")

    student = db.get(
        Student,
        student_id
    )

    return templates.TemplateResponse(
        "student_form.html",
        ctx(
            request,
            student=student
        )
    )


@app.post("/students/{student_id}/edit")
async def update_student(
    student_id: int,
    request: Request,
    name: str = Form(...),
    email: str = Form(...),
    course: str = Form(...),
    db=Depends(get_db),
):

    if not current_user(request):
        return RedirectResponse("/login")

    student = db.get(
        Student,
        student_id
    )

    student.name = name
    student.email = email
    student.course = course

    db.commit()

    return RedirectResponse(
        "/students",
        status_code=303
    )


@app.post("/students/{student_id}/delete")
async def delete_student(
    student_id: int,
    request: Request,
    db=Depends(get_db)
):

    if not current_user(request):
        return RedirectResponse("/login")

    student = db.get(
        Student,
        student_id
    )

    if student:
        db.delete(student)
        db.commit()

    return RedirectResponse(
        "/students"
    )