"""Project-scoped feature helpers for the Streamlit UI."""

# *** imports

# ** core
from typing import Any, Dict, List, Optional

# ** infra
import streamlit as st

# *** constants

# ** constant: session keys
PROJECT_ID_KEY = 'lit_review_project_id'
PAGE_KEY = 'lit_review_page'
SELECTED_KEY = 'lit_review_selected_id'
LIST_MODE_KEY = 'lit_review_list_mode'
ARCHIVED_KEY = 'lit_review_archived'
NOTICE_KEY = 'lit_review_notice'
OPEN_FORM_KEY = 'lit_review_open_form'

# *** functions

# ** function: get_project_id
def get_project_id(view, default: str = 'default') -> str:
    '''
    Resolve the active project id from session state, creating a default.

    :param view: The active ViewContext (for project.list dispatch).
    :type view: ViewContext
    :param default: Fallback project id when none is selected.
    :type default: str
    :return: The active project id.
    :rtype: str
    '''

    # Prefer an already-chosen project in Streamlit session state.
    current = st.session_state.get(PROJECT_ID_KEY)
    if current:
        return current

    # Load catalog projects and pick the first, else the default id.
    projects = view.dispatch('project.list') or []
    project_id = projects[0].id if projects else default
    st.session_state[PROJECT_ID_KEY] = project_id
    return project_id


# ** function: set_project_id
def set_project_id(project_id: str) -> None:
    '''Persist the active project and clear selection state.'''

    st.session_state[PROJECT_ID_KEY] = project_id
    st.session_state[SELECTED_KEY] = ''
    st.session_state[LIST_MODE_KEY] = 'all'
    st.session_state[ARCHIVED_KEY] = False


# ** function: list_projects
def list_projects(view) -> List[Any]:
    '''Return catalog projects.'''

    return view.dispatch('project.list') or []


# ** function: feature
def feature(view, feature_id: str, **data) -> Any:
    '''
    Dispatch a store-backed feature with the active project_id.

    :param view: The active ViewContext.
    :type view: ViewContext
    :param feature_id: Feature identifier (e.g. ``source.list``).
    :type feature_id: str
    :param data: Feature data keywords.
    :type data: dict
    :return: The feature result.
    :rtype: Any
    '''

    # Inject project_id unless the caller already set one.
    data.setdefault('project_id', get_project_id(view))
    return view.dispatch(feature_id, **data)


# ** function: get_page
def get_page() -> str:
    '''Return the active workspace page name.'''

    return st.session_state.get(PAGE_KEY, 'Dashboard')


# ** function: go
def go(
        page: str,
        selected: str = '',
        mode: str = 'all',
        archived: bool = False,
    ) -> None:
    '''Navigate within the single-page workspace shell.'''

    st.session_state[PAGE_KEY] = page
    st.session_state[SELECTED_KEY] = selected
    st.session_state[LIST_MODE_KEY] = mode
    st.session_state[ARCHIVED_KEY] = archived
    st.rerun()


# ** function: selected_id
def selected_id() -> str:
    '''Return the selected record id for the current page.'''

    return st.session_state.get(SELECTED_KEY, '') or ''


# ** function: list_mode
def list_mode() -> str:
    '''Return the active list filter mode.'''

    return st.session_state.get(LIST_MODE_KEY, 'all')


# ** function: archived_mode
def archived_mode() -> bool:
    '''Return whether theme evidence shows retired linkages.'''

    return bool(st.session_state.get(ARCHIVED_KEY, False))


# ** function: set_notice
def set_notice(message: str) -> None:
    '''Store a transient status message.'''

    st.session_state[NOTICE_KEY] = message


# ** function: pop_notice
def pop_notice() -> str:
    '''Consume and return any pending notice.'''

    message = st.session_state.get(NOTICE_KEY, '') or ''
    st.session_state[NOTICE_KEY] = ''
    return message


# ** function: open_form
def open_form(kind: str, record_id: str = '') -> None:
    '''Request a form dialog on the next render.'''

    st.session_state[OPEN_FORM_KEY] = {'kind': kind, 'id': record_id}


# ** function: pop_form
def pop_form() -> Optional[Dict[str, str]]:
    '''Consume a pending form request.'''

    action = st.session_state.get(OPEN_FORM_KEY)
    st.session_state[OPEN_FORM_KEY] = None
    return action
