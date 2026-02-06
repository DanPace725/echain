# Civic Incident OS (echain)

Evidence-to-Action platform.

## Project Structure

- `backend/`: FastAPI application (Python)
- `frontend/`: React application (Vite + TypeScript)

## Setup

### Backend

1.  Navigate to `backend`:
    ```bash
    cd backend
    ```
2.  Create and activate virtual environment:
    ```bash
    python -m venv venv
    .\venv\Scripts\Activate.ps1
    ```
3.  Install dependencies:
    ```bash
    pip install -r requirements.txt
    ```
4.  Run server:
    ```bash
    uvicorn main:app --reload
    ```

### Frontend

1.  Navigate to `frontend`:
    ```bash
    cd frontend
    ```
2.  Install dependencies (if not already installed):
    ```bash
    npm install
    ```
3.  Run dev server:
    ```bash
    npm run dev
    ```
