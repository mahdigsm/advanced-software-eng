# Student Service Project (SQLite + FastAPI)

A simple Service-Oriented Architecture (SOA) demo built with Python, FastAPI, Uvicorn, Requests, and SQLite, running on `localhost`.

## Project Structure

- `student_service.py` – FastAPI service connected to an SQLite database (`students.db`).
- `main.py` – Client script that sends HTTP requests to create and read student records.
- `requirements.txt` – Project dependencies.

## API Endpoints

- `POST /students` – Add a new student (`name`, `major`, `university`).
- `GET /students` – List all students.
- `GET /students/{student_id}` – Get a student by ID.
- `DELETE /students/{student_id}` – Delete a student by ID.

## Setup & Run

1. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

2. **Start the service:**
   ```bash
   python -m uvicorn student_service:app --reload
   ```
   The API will be available at `http://127.0.0.1:8000` (interactive docs at `http://127.0.0.1:8000/docs`).

3. **Run the client (in a separate terminal):**
   ```bash
   python main.py
   ```
