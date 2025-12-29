## Thoughtmate

This project is built using **FastAPI** (Python 3.10) and is ready to run either **locally** or inside a **Docker container**.

---

### 🧩 Requirements

* **Python 3.10** (preferred)
* **pip** (Python package manager)
* *(Optional)* **Docker & Docker Compose** — for containerized deployment

---

## 🧠 Run Locally

1. **Clone the repository**

   ```bash
   git clone <your-repo-url>
   cd <project-folder>
   ```

2. **Create and activate a virtual environment (recommended)**

   ```bash
   python -m venv venv
   source venv/bin/activate   # macOS/Linux
   venv\Scripts\activate      # Windows
   ```

3. **Install dependencies**

   ```bash
   pip install -r requirements.txt
   ```

4. **Run the development server**

   ```bash
   python scripts/run_dev.py
   ```

5. **Access the app**

   * Open your browser at 👉 [http://localhost:8000](http://localhost:8000)
   * API docs: [http://localhost:8000/docs](http://localhost:8000/docs)

---

## 🐳 Run with Docker

1. **Build the image**

   ```bash
   docker build -t fastapi-app .
   ```

2. **Run the container**

   ```bash
   docker run -p 8000:8000 fastapi-app
   ```

3. **Access the app**

   * Visit 👉 [http://localhost:8000](http://localhost:8000)

---

## ⚙️ Notes

* The Docker image installs dependencies **globally** and runs the app via:

  ```bash
  python ./scripts/run_dev.py
  ```
* Make sure your app binds to `0.0.0.0` inside the container so it’s reachable from your host:

  ```python
  uvicorn.run("main:app", host="0.0.0.0", port=8000)
  ```
* Logs are printed directly to the console for easy debugging.




## To Start PgVector
```
docker run -d `
--name pgvector `
-e POSTGRES_USER=postgres `
-e POSTGRES_PASSWORD=postgres `
-e POSTGRES_DB=thought_mate `
-p 5433:5432 `
pgvector/pgvector:0.8.1-pg18-trixie
```