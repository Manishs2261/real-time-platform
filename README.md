# Real-Time Platform

A Django REST Framework backend for user accounts (JWT authentication) and meeting management.

## Prerequisites

- **Python 3.11+** (built with Python `3.11.9`)
- **pip** (comes with Python)
- **Git** (optional, if cloning from the repository)

---

## 1. Transfer or Clone the Project

### Option A: Clone from Git (Recommended)
```bash
git clone https://github.com/Manishs2261/real-time-platform.git
cd real-time-platform
```

### Option B: Copy the Folder Manually
Copy the project folder to the other system. You can exclude the `venv/` directory—virtual environments are tied to the original machine's Python path and should be recreated on the new system.

> **Note:** On your current machine, you can also generate a `requirements.txt` before pushing/copying:
> ```powershell
> .\venv\Scripts\pip.exe freeze > requirements.txt
> ```

---

## 2. Create and Activate a Virtual Environment

### Windows (PowerShell)
```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
```
*(If PowerShell blocks script execution, run `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` first, or use Command Prompt with `venv\Scripts\activate.bat`.)*

### macOS / Linux
```bash
python3 -m venv venv
source venv/bin/activate
```

---

## 3. Install Dependencies

If you generated `requirements.txt`:
```bash
pip install -r requirements.txt
```

Otherwise, install the required packages directly:
```bash
pip install Django==5.2.20 djangorestframework==3.18.3 djangorestframework_simplejwt==5.5.1 drf-spectacular==0.30.0
```

---

## 4. Database Setup

The project uses SQLite (`db.sqlite3`).

- **To start with a fresh database** (recommended on a new machine): delete `db.sqlite3` if present, then run migrations:
  ```bash
  python manage.py migrate
  ```
- **To keep existing data:** leave the copied `db.sqlite3` in place and run `python manage.py migrate` to ensure all migrations are applied.

*(Optional)* Create an admin superuser (uses `email` as the login identifier):
```bash
python manage.py createsuperuser
```

---

## 5. Run the Development Server

Start the server locally:
```bash
python manage.py runserver
```

By default, the server runs at `http://127.0.0.1:8000/`.

### Accessing from Other Devices on the Same Network
1. Open `config/settings.py` and add your host/IP to `ALLOWED_HOSTS`, for example:
   ```python
   ALLOWED_HOSTS = ["localhost", "127.0.0.1", "0.0.0.0", "*"]
   ```
2. Run the server bound to all interfaces:
   ```bash
   python manage.py runserver 0.0.0.0:8000
   ```

---

## 6. Available Endpoints

| Path | Description | Auth Required |
| --- | --- | --- |
| `/admin/` | Django Admin panel | Admin user |
| `/docs/` | Swagger UI API documentation | No |
| `/redoc/` | ReDoc API documentation | No |
| `/api/account/register/` | Register a new user (`email`, password, etc.) | No |
| `/api/account/token/` | Obtain JWT access & refresh tokens | No |
| `/api/account/token/refresh/` | Refresh JWT access token | No |
| `/api/account/profile/` | View authenticated user profile | Bearer JWT |
| `/api/meetings/create/` | Create a new meeting | Bearer JWT |
| `/api/meetings/list/` | List meetings hosted by the current user | Bearer JWT |

---

## Production Notes

Before deploying to a public/production server, update `config/settings.py`:
- Set `DEBUG = False`
- Replace `SECRET_KEY` with a secure secret loaded from an environment variable
- Configure `ALLOWED_HOSTS` with your actual domain or server IP


pip freeze > requirements.txt
pip install -r requirements.txt


चालू करना (background में)	docker compose up -d
बंद करना	docker compose down
चल रहा है या नहीं देखना	docker ps