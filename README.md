# shiftelle
Shiftelle is a web-based shift management application built with Flask and Peewee ORM on top of SQLite, styled with Bootstrap 5.3 and custom CSS created according to the prepared design. It combines role-based access control, full shift CRUD, overlap prevention, and daily coverage tracking, and is structured for deployment on Render with Gunicorn.

## Business problem
SMEs such as cafés, shops and restaurants face fluctuating demand and an unstable labour supply. Manual shift planning on paper, spreadsheets or messaging apps leads to double-booking, invalid entries, no single source of truth and no control of hours.

## Solution
Shiftelle is a lightweight shift scheduling prototype: the manager registers employees, creates shifts in a form and sees the week in one view. Every shift is validated (required fields, valid times, no overlaps) and saved to a file.

## Running the Application

### Live Demo (Render)
The application is deployed on Render at [https://shiftelle.onrender.com/](https://shiftelle.onrender.com/).  
> **Note:** If the app has been idle and is spinning up, please wait up to **5 minutes** for the first response.

### Running Locally (On a Regular Computer)
If you want to run Shiftelle locally on your own machine for development or testing:

1. Clone the repository and open the project folder:
   ```bash
   git clone [https://github.com/YuriiBachurin/shiftelle.git](https://github.com/YuriiBachurin/shiftelle.git)
   cd shiftelle

2. Create and activate a virtual environment:
    ```bash
    python -m venv .venv
    # Windows (PowerShell)
    .venv\Scripts\Activate.ps1
    # macOS / Linux
    source .venv/bin/activate
3. Install the dependencies:
     ```bash
     pip install -r requirements.txt
4. Start the local server:
    ```bash
    python app.py
