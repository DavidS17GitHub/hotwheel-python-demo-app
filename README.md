# Hot Wheels Collection Manager

A FastAPI web application to manage your Hot Wheels collection with PostgreSQL and Azure Blob Storage.

## Features

- **Full CRUD** — Add, edit, view, and delete Hot Wheels from your collection
- **Search & Filter** — Search by name, series, or color; filter by Treasure Hunt status
- **Stats Dashboard** — Quick overview of total cars, Treasure Hunts, Super Treasure Hunts, and total collection value
- **Image Upload** — Store car photos in Azure Blob Storage
- **Dark Theme** — Styled with Bootstrap 5 dark mode and custom CSS

## Prerequisites

- Python 3.10 to 3.13 (the pinned packages predate newer versions)
- PostgreSQL, either local or Azure Database for PostgreSQL
- Azure Storage account (optional, for image uploads)
- Azure CLI (optional, to create the Azure resources below)

## Setup

### Ubuntu / Debian: install system packages first

Ubuntu does not include `venv` support by default:

```bash
sudo apt update
sudo apt install -y python3-venv python3-pip git curl
```

### 1. Clone the repository

```bash
git clone https://github.com/DavidS17GitHub/hotwheel-python-demo-app.git
cd hotwheel-python-demo-app
```

### 2. Create a virtual environment

Linux/macOS:

```bash
python3 -m venv venv
source venv/bin/activate
```

Windows:

```bash
python -m venv venv
venv\Scripts\activate
```

If you see `ensurepip is not available`, install the system packages above, then run `rm -rf venv` and create the environment again.

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Create the database (and storage)

Choose **one** of the two options.

#### Option A: Local PostgreSQL

On Ubuntu, install PostgreSQL, set a password and create the database:

```bash
sudo apt install -y postgresql
sudo -u postgres psql -c "ALTER USER postgres PASSWORD '<password>';"
sudo -u postgres createdb hotwheels
```

A local database is only for a single instance; use Option B when running several.

On Windows or macOS, make sure the PostgreSQL service is running, then run this in `psql` or pgAdmin:

```sql
CREATE DATABASE hotwheels;
```

#### Option B: Azure

These resources can incur charges. Replace the `<...>` values; server and storage account names must be globally unique (storage names allow only lowercase letters and numbers).

On Ubuntu, install the Azure CLI with `curl -sL https://aka.ms/InstallAzureCLIDeb | sudo bash`. On a server without a browser, sign in with `az login --use-device-code` instead of `az login`. To find your public IP, run `curl -4 ifconfig.me`.

```bash
az login
az group create --name rg-hotwheels --location eastus

# PostgreSQL flexible server, reachable from your public IP. If your subscription is not allowed to provision in this region, try another
az postgres flexible-server create --resource-group rg-hotwheels --name <server-name> --location eastus2 --admin-user hwadmin --admin-password "<password>" --tier Burstable --sku-name Standard_B1ms --public-access <your-public-ip>
az postgres flexible-server db create --resource-group rg-hotwheels --server-name <server-name> --name hotwheels

# Storage account
az storage account create --resource-group rg-hotwheels --name <storageaccount> --sku Standard_LRS
az storage account show-connection-string --resource-group rg-hotwheels --name <storageaccount> --query connectionString --output tsv
```

When you are done with the demo, delete everything with `az group delete --name rg-hotwheels`.

### 5. Configure environment variables

Copy the example file:

```bash
# Windows
copy .env.example .env
# macOS/Linux
cp .env.example .env
```

Edit `.env` (on Ubuntu: `nano .env`):

| Variable | Value |
|----------|-------|
| `DB_HOST` | `localhost`, or `<server-name>.postgres.database.azure.com` |
| `DB_PORT` | `5432` |
| `DB_NAME` | `hotwheels` |
| `DB_USER` | `postgres` locally, or `hwadmin` on Azure |
| `DB_PASSWORD` | Your database password |
| `AZURE_STORAGE_CONNECTION_STRING` | Output of the last command in Option B, or empty |
| `AZURE_STORAGE_CONTAINER_NAME` | `hotwheels-images` |

Without a connection string the app still works, but selected images are not saved.

The container is created automatically on the first upload and stays **private**. The app gives the browser read-only SAS links that expire after 1 hour (reload the page to get new ones). This requires a connection string containing an account key.

### 6. Run the application

```bash
uvicorn main:app --reload
```

Open **http://localhost:8000** (interactive API docs are at `/docs`). Tables are created automatically on startup.

**On an Azure VM**, listen on all network interfaces so the app can be reached from outside:

```bash
uvicorn main:app --host 0.0.0.0 --port 8000
```

Then allow port 8000 (run this wherever you are signed in to the Azure CLI) and open `http://<vm-public-ip>:8000`:

```bash
az vm open-port --resource-group <vm-resource-group> --name <vm-name> --port 8000
```

This opens the port to the whole internet, and the app has no authentication, so close it after the demo. The app stops when you close the SSH session.

## Private storage (private endpoint)

If the storage account has public network access disabled:

1. Without a private DNS zone, map the account name to the endpoint IP on every VM. Keep the normal connection string: using the IP in it fails certificate validation.
   ```bash
   echo "<private-endpoint-ip> <storageaccount>.blob.core.windows.net" | sudo tee -a /etc/hosts
   ```
2. Add `IMAGE_PROXY=true` to `.env`. Browsers cannot reach the account, so the app fetches the images and serves them from `/api/hotwheels/{id}/image`.
3. Restart the app.

## Troubleshooting

| Problem | Check |
|---------|-------|
| Startup fails with `OperationalError` | PostgreSQL is running, the database exists, and the `.env` values are correct. On Azure, your current IP must be allowed by the server firewall. |
| "Image upload to Azure Storage failed" (502) | The connection string is correct; the server log shows the Azure error. |

This is a demo: it has no authentication, so don't expose it publicly as is.

## Running multiple instances

The app keeps no user state in the process, so you can run it behind a load balancer.

- **Same settings everywhere:** all instances must use the same database and storage account, and the database firewall must allow each of them.
- **Listen on all interfaces** on VMs: `uvicorn main:app --host 0.0.0.0 --port 8000`
- **Health probe:** HTTP `GET /health` (port 8000 with the command above). It returns 503 when the instance cannot reach the database.
- **Seeing the balancing:** the navbar shows which instance served the latest list request, and every response has an `X-Instance-Name` header. A browser tends to reuse its connection, so repeated calls such as `curl http://<load-balancer-ip>:<port>/health` show the spread better.
- **App Service:** turn off session affinity (ARR affinity), otherwise your browser stays on one instance.
- **Database connections:** each app process opens at most `DB_POOL_SIZE` + `DB_MAX_OVERFLOW` (default 5). Keep that, multiplied by the number of processes, within your database's connection limit.

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/` | Web UI (Hot Wheels collection page) |
| `GET` | `/health` | Health probe (503 if the database is unreachable) |
| `GET` | `/api/hotwheels` | List all cars (supports `?search=` and `?treasure_hunt=`; `true` includes Super Treasure Hunts) |
| `GET` | `/api/hotwheels/{id}` | Get a single car |
| `POST` | `/api/hotwheels` | Create a new car (multipart form) |
| `PUT` | `/api/hotwheels/{id}` | Replace a car's details (multipart form; omitted fields are cleared, image is kept) |
| `DELETE` | `/api/hotwheels/{id}` | Delete a car and its image |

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
├── .env.example              # Template for your .env
├── main.py                   # FastAPI app entry point
├── requirements.txt          # Python dependencies
└── README.md
```

## Tech Stack

- **Backend:** FastAPI, SQLAlchemy, PostgreSQL
- **Frontend:** Jinja2, Bootstrap 5, vanilla JavaScript
- **Storage:** Azure Blob Storage
- **Config:** pydantic-settings with `.env` file
