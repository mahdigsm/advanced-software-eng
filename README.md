# Student Service Project

A simple Service-Oriented Architecture (SOA) demo built with Python, FastAPI, Uvicorn, and Requests, running on `localhost`.

## Project Structure

- `student_service.py` – FastAPI service exposing three `GET` endpoints (`/name`, `/major`, `/university`).
- `main.py` – Client script that calls the service endpoints using `requests` and prints the results.
- `requirements.txt` – Project dependencies.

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

## Expected Output

```text
Name: Mahdi Ghasemi
Major: Software Engineering
University: Islamic Azad University
```
