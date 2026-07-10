"""
streamlit_app.py

Thin Streamlit entry point. Run with:

    streamlit run streamlit_app.py

This file exists solely so that the project root is on sys.path,
allowing all modules under app/ and src/ to use absolute imports
(e.g. ``from app.pages import ...``, ``from src.controller import ...``).
"""

from app.main import main

main()
