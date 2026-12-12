#!/usr/bin/env python
"""Lit Review Flask API Entrypoint"""

# *** imports

# ** core
import os

# ** app
from flask_api.blueprints import APP_CONFIG_FILE, build_flask_api

# *** exec

# Build the Flask application with Swagger UI enabled.
flask_app, context = build_flask_api(app_config=APP_CONFIG_FILE, swagger=True)

# Run the Flask development server when executed directly.
if __name__ == '__main__':
    host = os.environ.get('FLASK_HOST', '0.0.0.0')
    port = int(os.environ.get('FLASK_PORT', '8888'))
    debug = os.environ.get('FLASK_DEBUG', '0') == '1'
    flask_app.run(host=host, port=port, debug=debug)
