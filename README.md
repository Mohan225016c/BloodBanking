# Blood Banking Management System

React/Vite frontend with a modular Flask REST API and MySQL persistence. The backend enforces role permissions, keeps blood stock at batch/component level, and separates request approval from qualified clinical verification and physical release.

## Run the frontend

```powershell
cd D:\BLOODBANKING\frontend
npm install
npm run dev
```

The Vite app is available at `http://localhost:5173`. Its API base defaults to `http://localhost:5000/api`; set `VITE_API_URL` if the Flask service uses another URL.

## Backend setup (Windows PowerShell)

Python 3.11 or later and MySQL 8+ are recommended. If Python is not installed, install Python 3.12 from python.org or with `winget install Python.Python.3.12`.

```powershell
cd D:\BLOODBANKING
py -3.12 -m venv backend\.venv
backend\.venv\Scripts\Activate.ps1
python -m pip install -r backend\requirements.txt
Copy-Item backend\.env.example backend\.env
```

Edit `backend\.env` locally with your MySQL credentials and long random values for `SECRET_KEY` and `JWT_SECRET_KEY`; do not commit `.env`. The backend loads this file relative to `backend\config.py`, regardless of the directory used to start Flask. Create the database once in MySQL:

```sql
CREATE DATABASE blood_bank_db CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
```

Apply the checked-in schema migrations (including nullable profile fields):

```powershell
flask --app backend.app db upgrade --directory backend\migrations
```

For later model changes, run `flask --app backend.app db migrate --directory backend\migrations -m "Describe change"` followed by `flask --app backend.app db upgrade --directory backend\migrations`.

The optional development seed is disabled unless explicitly enabled and a private seed password is provided. It requires the database migration to have already run:

```powershell
$env:ALLOW_DEV_SEED = "1"
$env:DEV_ADMIN_EMAIL = "admin@bloodbank.local"
$env:DEV_SEED_PASSWORD = Read-Host "Enter a private seed password (16-72 UTF-8 bytes)"
python -m backend.seed
Remove-Item Env:DEV_SEED_PASSWORD
Remove-Item Env:ALLOW_DEV_SEED
python -m backend.app
```

The API listens on `http://localhost:5000`. The development seed is blocked in production, requires explicit opt-in, and never prints passwords. All seeded inventory is fictional, quarantined, and not issueable.

### Editable profiles and nearby locations

The profile page is available from each authenticated dashboard. Profile updates use `GET` and `PUT /api/auth/profile`; account email and role are intentionally immutable through this form. Profile pictures are uploaded with `POST /api/auth/profile/photo` (multipart field `photo`), decoded and re-encoded server-side, limited to 5 MB, and stored under `backend\uploads\profiles` by default. Configure `PROFILE_UPLOAD_FOLDER` to use persistent storage outside the application tree in production, and serve that directory only through the controlled photo-serving route.

The public Nearby Blood Banks page uses Leaflet with OpenStreetMap tiles, Nominatim city geocoding, and Overpass place listings. `GET /api/locations/nearby` accepts `latitude`, `longitude`, and `radius` (5, 10, 25, or 50 km); `GET /api/locations/search` accepts `city`, optional `pincode`, and `radius`; `GET /api/locations/<id>?osm_type=node|way|relation` returns an OSM place detail. Provider data is transient and is not added to MySQL. OSM listings are unverified and do not report blood stock. Configure a descriptive `OSM_USER_AGENT` with an operator contact, respect the providers' usage policies, and expect provider rate limits or temporary outages.

Geolocation is requested only after the user selects **Use my location**. The coordinates are sent to the Flask API and the external Overpass service for that search; they are not saved to the account database. As with other GET requests, browser, server, hosting, or proxy logs may retain request URLs. The manual search starts with Hyderabad, Telangana, India, but users can replace it.

Run the profile migration against the existing database to add nullable profile fields without replacing existing rows:

```powershell
flask --app backend.app db upgrade --directory backend\migrations
```

Restart Flask after applying migrations. Set `OSM_USER_AGENT` to a real contact value in the local `backend\.env` before using the public geocoding service.

## Backend layout

```text
backend/
  app.py, config.py, extensions.py
  models/        SQLAlchemy models and relationships
  routes/        auth, donor, recipient, hospital, inventory, donation,
                 request, appointment, notification, and admin blueprints
  services/      authentication, inventory, request, and notification workflows
  utils/         RBAC, request validation, response and audit helpers
  migrations/    Flask-Migrate/Alembic revisions
  tests/         pytest API and business-rule tests
  seed.py
```

## API conventions

JSON success responses use:

```json
{"success": true, "message": "Operation completed successfully", "data": {}}
```

Errors use:

```json
{"success": false, "message": "Request validation failed.", "errors": {}}
```

Authenticated routes expect `Authorization: Bearer <access_token>`. Public registration cannot create administrators. Roles are looked up from the database, not trusted from token claims or request bodies.

### Authentication

| Method | Endpoint | Auth | Body / result |
|---|---|---|---|
| POST | `/api/auth/register` | Public; 5/min | `full_name`, `email`, `phone`, `password`, optional `confirm_password`, `role` (`donor`, `recipient`, `hospital`); donors must provide `blood_group`; hospital registration also needs `hospital_name`, `registration_number`, `contact_person`, `address`, `city` |
| POST | `/api/auth/login` | Public; 5/min | `email`, `password`; returns top-level `access_token` and `user` for the React client |
| POST | `/api/auth/logout` | Authenticated | Revokes the current JWT |
| GET / PUT | `/api/auth/profile` | Authenticated | Read profile; update common contact/address fields and (for donors) blood group; email and role are immutable |
| POST | `/api/auth/profile/photo` | Authenticated | Multipart `photo` upload; JPG/JPEG, PNG, or WEBP up to 5 MB |
| GET | `/api/auth/profile/photo/<filename>` | Public image URL | Serves a randomly named, validated and re-encoded profile image |
| PUT | `/api/auth/change-password` | Authenticated | `current_password`, `new_password` |

### Donors, recipients and hospitals

| Method | Endpoint | Auth / behavior |
|---|---|---|
| GET | `/api/donors?blood_group=O%2B&city=Central` | Admin, recipient, hospital; non-admin results omit contact details |
| GET / PUT | `/api/donors/<id>` | Owner or admin; donor body includes `blood_group`, optional `age`, `gender`, `address`, `city` |
| POST | `/api/donors` | Donor creates own profile; admin may include `user_id` for a donor account |
| DELETE | `/api/donors/<id>` | Admin; deactivates account to preserve history |
| GET / POST | `/api/recipients` | Admin lists; recipient creates own profile with optional `address`, `city`; admin may include `user_id` |
| GET / PUT / DELETE | `/api/recipients/<id>` | Owner or admin for read/update; admin for delete (history is retained) |
| GET / POST | `/api/hospitals` | Admin only; new hospitals start `pending` |
| GET | `/api/hospitals/verified` | Public; returns only verified hospital IDs, names, and cities for request forms |
| GET / PUT / DELETE | `/api/hospitals/<id>` | Owner/admin read-update; only admin can change `verification_status`; admin deletes only hospitals with no request history |

Hospital verification body: `{"verification_status":"verified"}`. Only verified hospitals can submit requests.

### Inventory and donations

| Method | Endpoint | Auth / behavior |
|---|---|---|
| GET | `/api/blood?blood_group=O%2B&component=Packed%20Red%20Blood%20Cells` | Public; only screened, available, unexpired batches |
| GET | `/api/blood/availability` | Public; grouped by exact blood group **and component** |
| GET | `/api/blood/<id>` | Public only for issueable batches; admin can inspect any batch |
| POST | `/api/blood` | Admin; receives a batch into quarantine; requires `batch_id`, `blood_group`, `component_type`, `units`, `collection_date`, `expiry_date` |
| PUT | `/api/blood/<id>` | Qualified clinical admin; `screening_status` and/or `storage_status` |
| POST | `/api/blood/<id>/discard` | Qualified clinical admin; `units`, `reason`; writes an inventory transaction |
| DELETE | `/api/blood/<id>` | Returns 409: inventory batches are retained as audit records |
| GET | `/api/blood/low-stock?threshold=5` | Admin; component-specific stock summary |
| GET | `/api/blood/expired` | Admin |
| GET | `/api/donations` | Admin or the owning donor |
| POST | `/api/donations` | Qualified clinical admin; records a donation as pending screening |
| PUT | `/api/donations/<id>` | Qualified clinical admin; screening/approval; approval also requires staff-verified `expiry_date` and creates a batch transactionally |
| DELETE | `/api/donations/<id>` | Qualified clinical admin; blocked while its batch has remaining units |

Supported groups: `A+`, `A-`, `B+`, `B-`, `AB+`, `AB-`, `O+`, `O-`. Components: `Whole Blood`, `Packed Red Blood Cells`, `Platelets`, `Plasma`. Stock is never combined across groups or components. Expiry is supplied by qualified staff from the validated batch label; the server does not guess component shelf-life. Screening is not equivalent to clinical compatibility or crossmatching.

### Requests and appointments

| Method | Endpoint | Auth / behavior |
|---|---|---|
| POST / GET | `/api/requests` | Verified hospital or recipient submits; owner sees own records; admin sees all. Request body: `hospital_id`, `blood_group`, `component_type`, `required_units`, `patient_reference`, optional `recipient_id` (admin only), `priority`, `reason` |
| GET / PUT / DELETE | `/api/requests/<id>` | Owner/admin; only pending or under-review requests may be edited |
| PUT | `/api/requests/<id>/status` | Admin; `status` is `under_review`, `approved`, or `rejected`; approval does not deduct stock |
| POST | `/api/requests/<id>/release` | Qualified clinical admin; requires true `compatibility_confirmed`, `crossmatch_confirmed`, and `physical_release_confirmed`; performs a row-locked, transactional batch deduction and cannot fulfill twice |
| POST / GET | `/api/appointments` | Donor books/views own appointment; admin manages all |
| GET / PUT / DELETE | `/api/appointments/<id>` | Owner/admin; status updates by donors are limited to cancellation |

Patient names and sensitive medical details must not be sent in `patient_reference` or `reason`. Compatibility is not inferred by the application; qualified personnel must verify compatibility and crossmatch outside this software before release. Admin approval and physical release are separate.

### Notifications and administration

| Method | Endpoint | Auth |
|---|---|---|
| GET | `/api/notifications` | Authenticated owner |
| PUT | `/api/notifications/<id>/read` | Authenticated owner |
| DELETE | `/api/notifications/<id>` | Authenticated owner |
| POST | `/api/admin/alerts/refresh` | Admin; creates low-stock and approaching-expiry alerts |
| GET | `/api/admin/dashboard` | Admin; counts, activity, component-specific stock, recent requests and appointments |
| GET | `/api/admin/blood-group-statistics` | Admin; group + component breakdown |
| GET | `/api/admin/donation-statistics` | Admin; monthly counts |
| GET | `/api/admin/request-statistics` | Admin |
| GET | `/api/admin/inventory-statistics` | Admin; group + component breakdown |
| GET | `/api/admin/reports?start_date=2026-01-01&end_date=2026-01-31` | Admin; date-filtered summary |
| GET | `/api/dashboard/donor` | Donor; personal dashboard |
| GET | `/api/dashboard/recipient` | Recipient; personal dashboard |
| GET | `/api/dashboard/hospital` | Hospital; own request totals and verification status |
| GET | `/api/health` | Public health check |
| GET | `/api/locations/nearby?latitude=17.385&longitude=78.487&radius=10` | Public; transient OpenStreetMap results; radius 5/10/25/50 km |
| GET | `/api/locations/search?city=Hyderabad&pincode=500001&radius=10` | Public; geocodes a manual city search |
| GET | `/api/locations/<id>?osm_type=node` | Public; fetches an OSM place detail |

## Axios example

```js
const api = axios.create({ baseURL: 'http://localhost:5000/api' })
const registration = await api.post('/auth/register', {
  full_name, email, phone, password, confirm_password: password, role: 'donor',
})
const login = await api.post('/auth/login', { email, password })
localStorage.setItem('access_token', login.data.access_token)
api.defaults.headers.common.Authorization = `Bearer ${login.data.access_token}`
const inventory = await api.get('/blood/availability', {
  params: { blood_group: 'O+', component: 'Packed Red Blood Cells' },
})
```

The frontend already uses this base URL and sends bearer tokens for authenticated requests. For local CORS, `FRONTEND_ORIGINS` defaults to Vite's `localhost:5173` and `127.0.0.1:5173`.

Common HTTP responses are `200` success, `201` created, `400` invalid operation, `401` missing/invalid/revoked token, `403` forbidden, `404` not found, `409` conflict or stock contention, `422` validation error, and `429` rate limit. Unexpected server errors return JSON `500` responses without exposing stack traces or credentials.

## Tests

```powershell
cd D:\BLOODBANKING
backend\.venv\Scripts\python.exe -m pytest backend\tests -q
```

The pytest suite uses an isolated in-memory SQLite database and tests registration/password hashing, token revocation, donor privacy, hospital verification, quarantine/screening, transactional release/no-double-deduction, component-specific matching, appointments, and donation screening. Production uses MySQL via `DB_HOST`, `DB_PORT`, `DB_USER`, `DB_PASSWORD`, `DB_NAME` or `DATABASE_URL`.
