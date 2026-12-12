# CIRCUVIA AI

AI-powered community circular resource management ecosystem: waste segregation,
surplus food rescue, water monitoring, resource recovery, community exchange,
green points and environmental impact tracking.

| Part | Stack |
|---|---|
| Backend | FastAPI + SQLAlchemy + MySQL (Python 3.12), `backend/` |
| Frontend | React 19 + Vite, `frontend/` |
| Waste classification | MobileNetV3 (PyTorch) in a separate ML virtualenv, `ml/` |

```
backend/    FastAPI app (app/), create_tables.py, requirements.txt, .env, uploads/
frontend/   React + Vite single-page app
ml/         Waste classification model and its own virtualenv
datasets/   Training and audit data for the waste model
```

## Prerequisites

- Python 3.12
- Node.js 20+ and npm
- MySQL 8 or newer running locally (verified against MySQL 26.7)

## 1. Reinstall the backend

Create a virtualenv inside `backend/` and install the pinned dependencies.

Windows:

```bash
cd backend
py -3.12 -m venv .venv
source .venv/Scripts/activate      # PowerShell: .venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

macOS / Linux:

```bash
cd backend
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

`requirements.txt` pins the full dependency set (fastapi, uvicorn, SQLAlchemy,
PyMySQL, pydantic, python-jose, pwdlib, argon2-cffi, python-dotenv,
email-validator, python-multipart and their transitive packages), so a fresh
install reproduces the working environment exactly. Verify with:

```bash
python -c "import app.main; print('ok')"
python -m pip check
```

## 2. Configure `backend/.env`

Create `backend/.env`. It is gitignored and must never be committed.

```ini
DB_HOST=localhost
DB_PORT=3306
DB_USER=root
DB_PASSWORD=your-mysql-password
DB_NAME=circuviadb

SECRET_KEY=replace-with-a-long-random-string
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=60
```

Generate a signing key:

```bash
python -c "import secrets; print(secrets.token_urlsafe(64))"
```

- The file must live at `backend/.env` — it is loaded relative to the `backend/`
  directory, not your current working directory.
- `SECRET_KEY` is **required**: the app raises `RuntimeError` at startup without
  it.
- Everything else has a fallback (`localhost`, `3306`, `root`, empty password,
  `circuviadb`, `HS256`, `60` minutes), but values in `.env` always win.

## 3. Create the database and tables

Start MySQL, then create the schema once (the app does not create the database
itself):

```bash
mysql -u root -p -e "CREATE DATABASE IF NOT EXISTS circuviadb CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;"
```

Then, from `backend/` with the virtualenv active:

```bash
python create_tables.py
```

It prints the list of tables it created:

```
users, communities, waste_classifications, food_listings, food_reservations,
water_readings, resource_facilities, resource_listings, exchange_transactions,
green_point_transactions, environmental_impacts, waste_recoveries
```

`create_tables.py` calls `Base.metadata.create_all()`, which only creates tables
that are missing — it never alters existing ones. There is no migration tool in
this repo yet, so schema changes require a manual `ALTER TABLE` (or dropping and
recreating the affected table).

`backend/uploads/waste/` is created automatically on the first image upload; it
does not need to be created by hand.

## 4. Run the API

From `backend/` with the virtualenv active:

```bash
python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

- API root: <http://127.0.0.1:8000>
- Health check: <http://127.0.0.1:8000/health>
- Interactive docs (Swagger UI): <http://127.0.0.1:8000/docs>

CORS is restricted to `http://localhost:5173` and `http://127.0.0.1:5173`, so
keep the frontend on port 5173 — on another port every request fails CORS
preflight.

### Waste classification model (optional, needed only for image uploads)

The upload endpoint shells out to a separate ML environment:

```
backend/app/routers/waste.py  ->  ml/.venv/Scripts/python.exe ml/waste_classification/predict.py <image>
```

To enable it:

```bash
cd ml
py -3.12 -m venv .venv
.venv/Scripts/pip install torch torchvision pillow
```

The model is expected at `ml/trained_models/waste_mobilenetv3_grouped.pth`. If
`ml/.venv` is missing the upload endpoint returns HTTP 500
`"ML Python environment not found"`; every other module keeps working. The
interpreter path in `waste.py` is Windows-specific (`Scripts/python.exe`) — on
Linux/macOS change `ML_PYTHON` to `.venv/bin/python`.

#### Camera photos and prediction quality

`predict.py` is built for phone-camera input, not only dataset images:

- EXIF rotation is applied, and slightly truncated camera JPEGs are decoded
  instead of rejected.
- Near-square photos are classified from the training geometry plus its mirror.
  Clearly non-square photos (most phone shots) also average in an
  aspect-preserving centre crop, so the item is not stretched out of shape.
- The top three categories are returned with their probabilities.
  `needs_review` is set when the best score is below 60 %, when the top two are
  within 15 points of each other, or when the photo itself is poor.
- Image quality is checked (focus, exposure, resolution) and the response
  carries human-readable `warnings`, so a blurry or dark shot is not presented
  as a confident answer.

Upload responses therefore include `top_predictions`, `needs_review`, `warnings`
and `quality` next to the original fields. The waste page shows a "Check before
recycling" badge, the warnings and the runner-up categories, which can be
clicked to fill in the confirmation dropdown.

Measured on the 1612-image validation split with `python evaluate_tta.py` (run
from `ml/waste_classification/`): single view 81.14 %, pipeline views 81.08 % —
neutral on clean images, as expected, because the extra crop view only applies
to non-square photos.

#### Retraining for camera data

`train_grouped.py` now augments like a camera: random resized crops,
perspective, ±20° rotation, brightness/contrast/saturation jitter, blur and
random erasing. It can also fine-tune the backbone, which is the change that
actually lifts accuracy on real photos:

```bash
cd ml/waste_classification
../.venv/Scripts/python.exe train_grouped.py --epochs 12 --unfreeze 4 --output ../trained_models/waste_mobilenetv3_grouped_v2.pth
```

`--output` keeps the working model intact until the new one is better;
`--unfreeze 0` reproduces the original frozen-backbone run.

## 5. Run the frontend

```bash
cd frontend
npm install
npm run dev
```

Vite serves the app at <http://localhost:5173>. The API base URL is hardcoded to
`http://127.0.0.1:8000` in `frontend/src/services/api.js`.

Other scripts:

| Command | Purpose |
|---|---|
| `npm run build` | Production build into `frontend/dist/` |
| `npm run preview` | Serve the production build |
| `npm run lint` | ESLint over the source |

## 6. Run in VS Code

Open the folder `E:\CIRCUVIA_AI` (not `backend/`) so the whole workspace is one
root. The `.vscode/` folder already contains working configurations — nothing
has to be set up by hand.

**Interpreter:** `.vscode/settings.json` points Python at
`backend/.venv/Scripts/python.exe`. If VS Code asks, choose *Select Interpreter →
Enter path* and pick that file.

**Run / Debug (F5):**

| Configuration | What it starts |
|---|---|
| `Backend: FastAPI (uvicorn)` | `uvicorn app.main:app --reload` on 127.0.0.1:8000, with breakpoints |
| `Frontend: Vite (npm run dev)` | Vite on localhost:5173 |
| `Full stack (backend + frontend)` | Both at once (pick this one for normal work) |
| `Tests: pytest` | The suite, with the debugger attached |

**Tasks (Ctrl+Shift+P → *Tasks: Run Task*):**

- `Backend: install requirements` — `pip install -r requirements.txt`
- `Frontend: npm install`
- `Database: create tables` — runs `create_tables.py`
- `Tests: pytest` — also the default Build/Test task (Ctrl+Shift+B)
- `Frontend: build`

**Testing panel:** the beaker icon lists all 70 tests; they run against the
throwaway `circuviadb_test` schema, so the dev database is untouched.

Do the one-time steps in sections 1–3 (venv, `backend/.env`, `CREATE DATABASE`)
before pressing F5 for the first time.

## 7. First run

Both servers must be running, then open <http://localhost:5173> and create an
account. Roles control what the UI lets you do:

- `household` / `ngo` — reserve surplus food, list and exchange resources
- `business` — publish surplus food listings and confirm food collection
- `business` / `recycler` — register recovery facilities and verify waste
  recoveries

Sign in, then work through the sidebar: Overview, AI Waste Segregation, Surplus
Food Rescue, WaterLoop AI, Resource Recovery, Community Exchange, Green Points
and Environmental Impact.

## Tests

The backend suite lives in `tests/` and covers authentication, the Green Points
totals, waste recovery (creation, the duplicate 409 guard and verification),
surplus-food reservations and collection, and WaterLoop's rule-based analysis.

```bash
cd backend && source .venv/Scripts/activate
cd .. && pytest tests/ -v
```

Tests build a throwaway MySQL schema (`circuviadb_test`) from the models before
the run and drop it afterwards, so `circuviadb` is never read or modified. Each
test is rolled back individually. `pytest` and `httpx` (required by FastAPI's
`TestClient`) are pinned in `backend/requirements.txt`.

## Useful endpoints

| Method | Path | Purpose |
|---|---|---|
| `POST` | `/api/auth/register`, `/api/auth/login` | Create an account, get a JWT |
| `GET` | `/api/auth/me` | Current profile (validates the session) |
| `POST` | `/api/waste/upload` | Classify a waste image (multipart field `image`) |
| `GET` | `/api/waste/history` | Your classifications |
| `POST` | `/api/food/listings` | Publish surplus food (business only) |
| `POST` | `/api/food/reservations/` | Reserve food (household / NGO) |
| `POST` | `/api/water/readings` | Record a water reading |
| `GET` | `/api/water/readings/{id}/analysis` | Rule-based monitoring analysis |
| `POST` | `/api/resources/match` | Match waste to recovery facilities |
| `POST` | `/api/exchange/listings` | Create an offer or request |
| `GET` | `/api/green-points/balance` | Current reward balance |
| `GET` | `/api/environmental-impact/summary` | Impact totals |

All endpoints except `/`, `/health` and the auth routes require an
`Authorization: Bearer <token>` header.
