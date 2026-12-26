"""Lit Review Flask API Blueprints"""

# *** imports

# ** core
from typing import Any, Callable, Tuple

# ** infra
from flask import Flask, jsonify, request
from flask_cors import CORS
from tiferet import TiferetAPIError
from tiferet.blueprints import core
from tiferet.blueprints.app import build_cache as build_app_cache
from tiferet.contexts.cache import CacheContext
from tiferet_flask.assets.cors import parse_cors_options
from tiferet_flask.assets.swagger import SWAGGER_BLUEPRINT_NAME
from tiferet_flask.blueprints.flask import (
    build_blueprint,
    get_route_handler,
    get_routers,
    get_routers_handler,
    get_status_code_handler,
)
from tiferet_flask.contexts.flask import FlaskApiContext
from tiferet_openapi import create_openapi_request_context

# ** app
from app.blueprints import (
    compose_lit_review_session_context,
    create_lit_review_execute_feature_handler,
)

# *** constants

# ** constant: interface_id
INTERFACE_ID = 'lit_review_flask_api'

# ** constant: app_config_file
APP_CONFIG_FILE = 'flask_api/assets/app.yml'

# *** functions

# ** function: handle_tiferet_api_error
def handle_tiferet_api_error(api_error: TiferetAPIError) -> Any:
    '''
    Map a raised TiferetAPIError into a structured JSON error response.

    Includes catalogued error context so Monday failure details reach the
    caller. The stock Flask helper returns only the error name and message.

    :param api_error: The catalogued API error already raised to Flask.
    :type api_error: TiferetAPIError
    :return: A JSON response body and HTTP status code pair.
    :rtype: Any
    '''

    # Build the structured error payload from the raised API error.
    payload = {
        'error': api_error.name,
        'message': api_error.message or '',
    }

    # Attach remaining catalog kwargs as context, omitting response duplicates.
    context = {
        key: value
        for key, value in (getattr(api_error, 'kwargs', None) or {}).items()
        if key not in {'error_code', 'name', 'message', 'status_code'}
        and value is not None
    }
    if context:
        payload['context'] = context

    # Return the JSON body with the attached status code, defaulting to 500.
    return jsonify(payload), getattr(api_error, 'status_code', 500)


# ** function: create_view_func
def create_view_func(context: FlaskApiContext) -> Callable:
    '''
    Build the Flask view that dispatches through the lit-review Flask context.

    :param context: The wired Flask API session context.
    :type context: FlaskApiContext
    :return: A Flask view function returning ``(json, status_code)``.
    :rtype: Callable
    '''

    # Return the closure bound to the session context.
    def view_func(**kwargs) -> Tuple[Any, int]:

        # Merge JSON body, query string, and route parameters into request data.
        data = dict(request.json) if request.is_json else {}
        data.update(dict(request.args))
        data.update(kwargs)

        # Dispatch through the OpenAPI/Flask session hub.
        response, status_code = context.run(
            feature_id=request.endpoint,
            headers=dict(request.headers),
            data=data,
        )

        # Return a JSON response with the route status code.
        return jsonify(response), status_code

    # Return the view closure.
    return view_func


# ** function: build_flask_session_context
def build_flask_session_context(app_config: str = APP_CONFIG_FILE) -> FlaskApiContext:
    '''
    Build a Flask API session that executes via LitReviewFeatureContext.

    Mirrors ``tiferet_flask.blueprints.flask.build_flask_session_context`` but
    reuses the lit-review execute-handler and session composition so store-backed
    features bind a project the same way the CLI does.

    :param app_config: The Flask API app configuration file path.
    :type app_config: str
    :return: The wired Flask API session context.
    :rtype: FlaskApiContext
    '''

    # Build the bootstrap cache and resolve the Flask API session.
    cache = build_app_cache()
    app_session = core.get_app_session(
        INTERFACE_ID,
        cache,
        app_config=app_config,
    )

    # Build the app container and catalog feature-level resolver.
    app_container = core.build_app_service_container(cache, app_session)
    resolver = core.build_service_resolver(app_container)

    # Override the stock executor so store-backed features use LitReviewFeatureContext.
    execute_feature_handler = create_lit_review_execute_feature_handler(
        resolver.get_dependency,
        cache,
        resolver,
    )

    # Compose FlaskApiContext with OpenAPI handlers and the lit-review executor.
    return compose_lit_review_session_context(
        FlaskApiContext,
        app_session,
        cache,
        app_container,
        resolver,
        create_request_handler=create_openapi_request_context,
        response_handler=core.response_handler,
        execute_feature_handler=execute_feature_handler,
        get_route_handler=get_route_handler(resolver.get_dependency),
        get_status_code_handler=get_status_code_handler(resolver.get_dependency),
        get_routers_handler=get_routers_handler(resolver.get_dependency),
    )


# ** function: build_flask_api
def build_flask_api(app_config: str = APP_CONFIG_FILE,
        swagger: bool = True) -> Tuple[Flask, FlaskApiContext]:
    '''
    Build the Flask application and its lit-review session context.

    :param app_config: The Flask API app configuration file path.
    :type app_config: str
    :param swagger: Whether to register the Swagger UI blueprint.
    :type swagger: bool
    :return: The Flask app and the session context it dispatches through.
    :rtype: Tuple[Flask, FlaskApiContext]
    '''

    # Compose the lit-review Flask session context first so the view can close over it.
    context = build_flask_session_context(app_config=app_config)

    # Create the Flask application with CORS parsed from session constants.
    flask_app = Flask(__name__)
    CORS(flask_app, **parse_cors_options(context.domain.constants or {}))

    # Surface catalogued API errors as structured JSON.
    flask_app.register_error_handler(TiferetAPIError, handle_tiferet_api_error)

    # Register OpenAPI routers as Flask blueprints bound to the lit-review view.
    view_func = create_view_func(context)
    for router in get_routers(context):
        flask_app.register_blueprint(build_blueprint(router, view_func=view_func))

    # Optionally register Swagger UI once.
    if swagger:
        swagger_bp = context.create_swagger_blueprint(
            title='Literature Review Flask API',
            version='0.1.0',
            description='HTTP surface for the tiferet-lit-review application.',
        )
        if SWAGGER_BLUEPRINT_NAME not in flask_app.blueprints:
            flask_app.register_blueprint(swagger_bp)

    # Return both so callers can run the app and keep the context reference.
    return flask_app, context
