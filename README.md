# Keycloak CRUD Demo

A Dockerized demonstration project containing two FastAPI CRUD applications integrated with Keycloak using OpenID Connect (OIDC).

## Project Overview

The project consists of:

- Student Registry application
- Book Catalog application
- Keycloak Identity Provider
- SQLite databases
- Docker Compose

Both applications use the same Keycloak realm for centralized authentication and Single Sign-On (SSO).

## Architecture

```
                         ┌──────────────────────┐
                         │       Keycloak       │
                         │    team-training     │
                         │      :8080           │
                         └──────────┬───────────┘
                                    │
                     ┌──────────────┴───────────────┐
                     │                              │
                     ▼                              ▼
           ┌──────────────────┐           ┌──────────────────┐
           │   Student App    │           │    Book App      │
           │     FastAPI      │           │     FastAPI      │
           │      :8001       │           │      :8002       │
           └──────────────────┘           └──────────────────┘
```

Both applications communicate with Keycloak for authentication.

The applications also contain navigation links to each other.

## Technology Stack

- Python
- FastAPI
- Authlib
- SQLAlchemy
- SQLite
- Keycloak 25
- OpenID Connect
- OAuth 2.0
- Docker
- Docker Compose
- Jinja2

## Project Structure

```
keycloak-crud-demo/
│
├── student-app/
│   ├── main.py
│   ├── Dockerfile
│   ├── requirements.txt
│   └── templates/
│
├── book-app/
│   ├── main.py
│   ├── Dockerfile
│   ├── requirements.txt
│   └── templates/
│
├── keycloak/
│   └── README.md
│
├── .env.example
├── .gitignore
├── docker-compose.yml
└── README.md
```

## Prerequisites

Install the following:

- Docker Desktop
- Git

Verify Docker:

```bash
docker --version
```

Verify Docker Compose:

```bash
docker compose version
```

## Setup

### 1. Clone the Repository

```bash
git clone <repository-url>
cd keycloak-crud-demo
```

### 2. Create the .env File

The `.env` file contains local credentials and must not be committed to GitHub.

Copy the example file.

**Windows PowerShell**

```powershell
Copy-Item .env.example .env
```

**Linux/macOS**

```bash
cp .env.example .env
```

Open `.env` and configure the values:

```
KEYCLOAK_ADMIN=admin
KEYCLOAK_ADMIN_PASSWORD=your-local-admin-password

STUDENT_CLIENT_SECRET=your-student-client-secret
BOOK_CLIENT_SECRET=your-book-client-secret
```

Keep the `.env` file local.

### 3. Start the Docker Containers

```bash
docker compose up --build
```

The following services will be available:

| Service | URL |
|---|---|
| Keycloak | http://localhost:8080 |
| Student Registry | http://localhost:8001 |
| Book Catalog | http://localhost:8002 |

## Keycloak Configuration

Keycloak is configured through the Keycloak Admin Console.

The realm export file and actual credentials are not committed to GitHub.

Open:

```
http://localhost:8080
```

Select **Administration Console** and log in using the administrator credentials configured in `.env`.

### Create the Realm

From the Keycloak Admin Console:

1. Open the realm selector.
2. Select **Create realm**.
3. Set the realm name to:

```
team-training
```

4. Create the realm.

### Create the Student App Client

Go to:

```
Clients → Create client
```

Set:

| Setting | Value |
|---|---|
| Client type | OpenID Connect |
| Client ID | student-app |
| Client authentication | ON |
| Standard flow | ON |

Save the client.

#### Student App Redirect Configuration

Configure the following:

| Setting | Value |
|---|---|
| Valid redirect URIs | `http://localhost:8001/*` |
| Valid post logout redirect URIs | `http://localhost:8001` |
| Web origins | `http://localhost:8001` |

Save the configuration.

#### Student App Client Secret

Go to:

```
Clients → student-app → Credentials
```

Copy the generated client secret.

Add it to your local `.env`:

```
STUDENT_CLIENT_SECRET=<client-secret-from-keycloak>
```

Do not commit the `.env` file.

### Create the Book App Client

Go to:

```
Clients → Create client
```

Set:

| Setting | Value |
|---|---|
| Client type | OpenID Connect |
| Client ID | book-app |
| Client authentication | ON |
| Standard flow | ON |

Save the client.

#### Book App Redirect Configuration

Configure the following:

| Setting | Value |
|---|---|
| Valid redirect URIs | `http://localhost:8002/*` |
| Valid post logout redirect URIs | `http://localhost:8002` |
| Web origins | `http://localhost:8002` |

Save the configuration.

#### Book App Client Secret

Go to:

```
Clients → book-app → Credentials
```

Copy the generated client secret.

Add it to your local `.env`:

```
BOOK_CLIENT_SECRET=<client-secret-from-keycloak>
```

Do not commit the `.env` file.

### Create a Test User

Go to:

```
Users → Add user
```

Create a user with the following details:

| Field | Value |
|---|---|
| Username | testuser |
| Email | testuser@example.com |
| First name | Test |
| Last name | User |

Save the user.

Then open:

```
Credentials → Set password
```

Set a password of your choice.

Make sure:

- Temporary: **OFF**

## Test the Student Application

Open:

```
http://localhost:8001
```

The application redirects the user to Keycloak for authentication.

Log in using the test user.

After successful authentication, Keycloak redirects the user back to the Student Registry application.

The Student Registry CRUD interface should then be available.

## Test the Book Application

Open:

```
http://localhost:8002
```

Log in using the same Keycloak user.

The Book Catalog CRUD interface should then be available.

Because both applications use the same Keycloak realm, the project demonstrates centralized authentication and SSO behavior.

## Authentication Flow

The applications use the OpenID Connect Authorization Code Flow.

```
User
 │
 │ 1. Open application
 ▼
FastAPI Application
 │
 │ 2. Redirect to Keycloak
 ▼
Keycloak
 │
 │ 3. User authenticates
 │
 │ 4. Authorization code
 ▼
FastAPI Callback
 │
 │ 5. Exchange code for tokens
 ▼
Keycloak Token Endpoint
 │
 │ 6. Access Token + ID Token
 ▼
FastAPI Application
 │
 │ 7. Verify ID Token
 │    using JWKS
 │
 │ 8. Create application session
 ▼
Protected CRUD Pages
```

## Keycloak and Docker Networking

Two Keycloak URLs are used because the browser and Docker containers operate in different network contexts.

**Browser-Facing URL**

```
http://localhost:8080
```

The user's browser uses this URL to access Keycloak.

**Internal Docker URL**

```
http://keycloak:8080
```

The FastAPI containers use this URL to communicate with the Keycloak container.

`keycloak` is the Docker Compose service name.

Inside a Docker container, `localhost` refers to that container itself, so the FastAPI applications use `keycloak:8080` to reach the Keycloak container.

## Environment Variables

| Variable | Purpose |
|---|---|
| `KEYCLOAK_URL` | Internal Docker Keycloak URL |
| `KEYCLOAK_PUBLIC_URL` | Browser-facing Keycloak URL |
| `KEYCLOAK_REALM` | Keycloak realm |
| `CLIENT_ID` | OIDC client identifier |
| `CLIENT_SECRET` | OIDC client secret |
| `APP_URL` | Application callback base URL |
| `OTHER_APP_URL` | URL of the other application |

## Security

The following files contain local configuration or credentials and must not be committed:

```
.env
keycloak/realm-export.json
*.db
```

The repository contains `.env.example` as a template.

Never commit:

- Keycloak administrator passwords
- Client secrets
- User passwords
- Production credentials
- Local database files

## Troubleshooting

**Check Running Containers**

```bash
docker compose ps
```

**View Keycloak Logs**

```bash
docker compose logs keycloak
```

**View Student App Logs**

```bash
docker compose logs student-app
```

**View Book App Logs**

```bash
docker compose logs book-app
```

**Stop the Containers**

```bash
docker compose down
```

**Rebuild the Applications**

```bash
docker compose up --build
```

**Resetting Keycloak**

To remove Docker volumes and reset persistent Keycloak data:

```bash
docker compose down -v
```

Use this only when a complete local reset is required.

## Summary

This project demonstrates:

- Keycloak realm configuration
- OIDC client registration
- Centralized authentication
- Authorization Code Flow
- ID tokens and access tokens
- JWKS-based token verification
- FastAPI session management
- Protected CRUD operations
- Docker networking
- Multiple applications using a shared identity provider
- SSO between applications