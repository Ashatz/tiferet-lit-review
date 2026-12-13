#!/usr/bin/env python
"""Lit Review Streamlit UI Entrypoint"""

# *** imports

# ** core
# Patch tiferet-streamlit before that package is imported.
from streamlit_ui.compat import apply_compat_patches

apply_compat_patches()

# ** app
from streamlit_ui.blueprints import APP_CONFIG_FILE, build_streamlit_ui

# *** exec

# Build and run the Streamlit multipage application.
build_streamlit_ui(app_config=APP_CONFIG_FILE)
