"""Unit tests for workspace session helpers (no Streamlit runtime)."""

# *** imports

# ** app
from streamlit_ui import workspace as ws

# *** tests

# ** test: test_session_key_constants
def test_session_key_constants():
    '''Session keys stay stable for the shell contract.'''

    assert ws.PROJECT_ID_KEY == 'lit_review_project_id'
    assert ws.PAGE_KEY == 'lit_review_page'
    assert ws.LIST_MODE_KEY == 'lit_review_list_mode'
