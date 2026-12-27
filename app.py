"""Root Streamlit launcher for EcoSync AI (M3).

Run locally on Windows with:
    streamlit run app.py
"""

from ecosync.dashboard.app import run_app

if __name__ == "__main__":
    run_app()
