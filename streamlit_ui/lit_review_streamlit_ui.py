#!/usr/bin/env python
"""Lit Review Streamlit UI Entrypoint"""

# *** imports

# ** core
# Patch tiferet-streamlit's declared floor before that package is imported.
from streamlit_ui.compat import relax_tiferet_streamlit_pin

relax_tiferet_streamlit_pin()

# ** app
from streamlit_ui.blueprints import APP_CONFIG_FILE, build_streamlit_ui

# *** exec

# Build and run the Streamlit multipage application.
build_streamlit_ui(app_config=APP_CONFIG_FILE)
