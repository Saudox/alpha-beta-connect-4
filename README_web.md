# Connect Four web GUI

The web version keeps the existing Python game engine. Flask exposes the game API and serves the compiled Angular app; the Angular dev server proxies `/api` to Flask.

## Development

Create a virtual environment and install Flask:

```powershell
python -m venv .venv
$py = if (Test-Path .venv\Scripts\python.exe) { '.venv\Scripts\python.exe' } else { '.venv\bin\python.exe' }
& $py -m pip install -r requirements.txt
& $py webapp.py
```

In a second terminal:

```powershell
cd frontend
npm install
npm start
```

Open `http://localhost:4200`. The AI's search tree is still printed to the Flask terminal on every AI move.

## Production-style local run

```powershell
python -m venv .venv
$py = if (Test-Path .venv\Scripts\python.exe) { '.venv\Scripts\python.exe' } else { '.venv\bin\python.exe' }
& $py -m pip install -r requirements.txt
cd frontend
npm install
npm run build
cd ..
& $py webapp.py
```

Open `http://127.0.0.1:5000`. The Flask app serves `frontend/dist/connect4/browser` after the Angular build.
