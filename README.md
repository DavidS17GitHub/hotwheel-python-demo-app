# Hot Wheels Collection Manager

A FastAPI web application to manage your Hot Wheels collection with PostgreSQL and Azure Blob Storage.

## Features

- **Full CRUD** — Add, edit, view, and delete Hot Wheels from your collection
- **Search & Filter** — Search by name, series, or color; filter by Treasure Hunt status
- **Stats Dashboard** — Quick overview of total cars, Treasure Hunts, Super Treasure Hunts, and total collection value
- **Image Upload** — Store car photos in Azure Blob Storage
- **Dark Theme** — Styled with Bootstrap 5 dark mode and custom CSS

## Prerequisites

- Python 3.10+
- PostgreSQL
- Azure Storage account (optional, for image uploads)

## Setup

### 1. Clone the repository

```bash
git clone https://github.com/DavidS17GitHub/hotwheel-python-demo-app.git
cd hotwheel-python-demo-app
```

### 2. Create a virtual environment

```bash
python -m venv venv
# Windows
venv\Scripts\activate
# macOS/Linux
source venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure environment variables

Copy the `.env` file and update it with your credentials:

```bash
cp .env.example .env   # if you have an example file, otherwise create .env manually
```

Edit `.env` with your settings:

```env
# PostgreSQL
DB_HOST=localhost
DB_PORT=5432
DB_NAME=hotwheels
DB_USER=postgres
DB_PASSWORD=your_password_here

# Azure Blob Storage (optional)
AZURE_STORAGE_CONNECTION_STRING=DefaultEndpointsProtocol=https;AccountName=youraccount;AccountKey=yourkey;EndpointSuffix=core.windows.net
AZURE_STORAGE_CONTAINER_NAME=hotwheels-images

# App Settings
SECRET_KEY=your-secret-key-change-in-production
```

### 5. Create the PostgreSQL database

```sql
CREATE DATABASE hotwheels;
```

Tables are created automatically on startup by SQLAlchemy.

### 6. Run the application

```bash
uvicorn main:app --reload
```

The app will be available at **http://localhost:8000**.

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/` | Web UI (Hot Wheels collection page) |
| `GET` | `/health` | Health check |
| `GET` | `/api/hotwheels` | List all cars (supports `?search=` and `?treasure_hunt=`) |
| `GET` | `/api/hotwheels/{id}` | Get a single car |
| `POST` | `/api/hotwheels` | Create a new car (multipart form) |
| `PUT` | `/api/hotwheels/{id}` | Update a car (multipart form) |
| `DELETE` | `/api/hotwheels/{id}` | Delete a car |

## Project Structure

```
├── app/
│   ├── routers/
│   │   └── hotwheels.py      # API routes
│   ├── static/
│   │   ├── app.js            # Frontend JavaScript
│   │   └── style.css         # Custom styles
│   ├── templates/
│   │   └── index.html        # Main page template
│   ├── azure_storage.py      # Azure Blob Storage helpers
│   ├── config.py             # App configuration (pydantic-settings)
│   ├── database.py           # SQLAlchemy engine & session
│   ├── models.py             # SQLAlchemy models
│   └── schemas.py            # Pydantic schemas
├── main.py                   # FastAPI app entry point
├── requirements.txt          # Python dependencies
└── README.md
```

## Tech Stack

- **Backend:** FastAPI, SQLAlchemy, PostgreSQL
- **Frontend:** Jinja2, Bootstrap 5, vanilla JavaScript
- **Storage:** Azure Blob Storage
- **Config:** pydantic-settings with `.env` file
