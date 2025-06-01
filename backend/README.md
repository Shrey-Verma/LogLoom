# AGI House Backend

This is the backend service for AGI House, built with FastAPI and Python 3.11.

## Prerequisites

- Python 3.11
- Poetry for dependency management

## Setup

1. Install Python 3.11
   ```bash
   # On macOS with Homebrew
   brew install python@3.11
   
   # On Ubuntu/Debian
   sudo apt update
   sudo apt install python3.11
   ```

2. Install Poetry
   ```bash
   curl -sSL https://install.python-poetry.org | python3 -
   ```

3. Clone the repository and navigate to the backend directory
   ```bash
   cd backend
   ```

4. Install dependencies
   ```bash
   poetry install
   ```

## Development

1. Start the development server
   ```bash
   sudo poetry run python -m uvicorn api.fast_api:app --host 0.0.0.0 --port 5000
   ```

   The API will be available at `http://localhost:5000`
   
   1.1. If you want to use DEBUG mode to be able to debug your code and add breakpoints:
   ```bash
   sudo poetry run python -m debugpy --listen 0.0.0.0:8888 --wait-for-client -m uvicorn api.fast_api:app --host 0.0.0.0 --port 5000 --reload --timeout-graceful-shutdown 3
   ```

2. Access the API documentation
   - Swagger UI: `http://localhost:5000/docs`
   - ReDoc: `http://localhost:5000/redoc`

## Project Structure
