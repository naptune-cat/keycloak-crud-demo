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
# Used by the book-app container to communicate with Keycloak.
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
    "book-app"
)

CLIENT_SECRET = os.getenv(
    "CLIENT_SECRET",
    "book-secret"
)

APP_URL = os.getenv(
    "APP_URL",
    "http://localhost:8002"
)

OTHER_APP_URL = os.getenv(
    "OTHER_APP_URL",
    "http://localhost:8001"
)

OTHER_APP_NAME = os.getenv(
    "OTHER_APP_NAME",
    "Student Registry"
)



# Database

Base = declarative_base()

engine = create_engine(
    "sqlite:///./books.db",
    connect_args={"check_same_thread": False}
)

SessionLocal = sessionmaker(bind=engine)


class Book(Base):
    __tablename__ = "books"

    id = Column(
        Integer,
        primary_key=True,
        index=True
    )

    title = Column(
        String,
        nullable=False
    )

    author = Column(
        String,
        nullable=False
    )

    isbn = Column(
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
    title="Book Catalog"
)

app.add_middleware(
    SessionMiddleware,
    secret_key="book-app-session-secret"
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

    return RedirectResponse("/books")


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

    return RedirectResponse("/books")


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


# Book CRUD routes

@app.get("/books")
async def list_books(
    request: Request,
    db=Depends(get_db)
):

    if not current_user(request):
        return RedirectResponse("/login")

    books = (
        db.query(Book)
        .order_by(Book.id)
        .all()
    )

    return templates.TemplateResponse(
        "books.html",
        ctx(
            request,
            books=books
        )
    )


@app.get("/books/new")
async def new_book_form(
    request: Request
):

    if not current_user(request):
        return RedirectResponse("/login")

    return templates.TemplateResponse(
        "book_form.html",
        ctx(
            request,
            book=None
        )
    )


@app.post("/books/new")
async def create_book(
    request: Request,
    title: str = Form(...),
    author: str = Form(...),
    isbn: str = Form(...),
    db=Depends(get_db),
):

    if not current_user(request):
        return RedirectResponse("/login")

    db.add(
        Book(
            title=title,
            author=author,
            isbn=isbn
        )
    )

    db.commit()

    return RedirectResponse(
        "/books",
        status_code=303
    )


@app.get("/books/{book_id}/edit")
async def edit_book_form(
    book_id: int,
    request: Request,
    db=Depends(get_db)
):

    if not current_user(request):
        return RedirectResponse("/login")

    book = db.get(
        Book,
        book_id
    )

    return templates.TemplateResponse(
        "book_form.html",
        ctx(
            request,
            book=book
        )
    )


@app.post("/books/{book_id}/edit")
async def update_book(
    book_id: int,
    request: Request,
    title: str = Form(...),
    author: str = Form(...),
    isbn: str = Form(...),
    db=Depends(get_db),
):

    if not current_user(request):
        return RedirectResponse("/login")

    book = db.get(
        Book,
        book_id
    )

    book.title = title
    book.author = author
    book.isbn = isbn

    db.commit()

    return RedirectResponse(
        "/books",
        status_code=303
    )


@app.post("/books/{book_id}/delete")
async def delete_book(
    book_id: int,
    request: Request,
    db=Depends(get_db)
):

    if not current_user(request):
        return RedirectResponse("/login")

    book = db.get(
        Book,
        book_id
    )

    if book:
        db.delete(book)
        db.commit()

    return RedirectResponse(
        "/books"
    )