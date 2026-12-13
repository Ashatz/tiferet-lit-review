"""Modal forms for create/edit flows."""

# *** imports

# ** core
from typing import Any, Callable, List, Optional

# ** infra
import streamlit as st
from tiferet import TiferetAPIError, TiferetError

# ** app
from .formatters import medium_key, medium_label, parse_locator_input
from .workspace import feature, go, open_form, set_notice

# *** functions

# ** function: _authors_from_field
def _authors_from_field(raw: str) -> List[str]:
    '''Split an authors field on commas / ampersands.'''

    parts = []
    for chunk in (raw or '').replace('&', ',').split(','):
        name = chunk.strip()
        if name:
            parts.append(name)
    return parts


# ** function: render_forms
def render_forms(view, sources: List[Any], themes: List[Any], citations: List[Any]) -> None:
    '''
    Render pending form dialogs triggered via ``open_form``.

    :param view: Active ViewContext.
    :param sources: Current sources list.
    :param themes: Current themes list.
    :param citations: Current citations list.
    '''

    # Streamlit dialogs need a stable decorator; use session-flagged expanders
    # when no native dialog request is pending via query-like keys.
    kind = st.session_state.get('_lr_form_kind')
    record_id = st.session_state.get('_lr_form_id', '')

    # Promote a one-shot open_form request into stable dialog state.
    pending = st.session_state.get('lit_review_open_form')
    if pending:
        st.session_state['_lr_form_kind'] = pending.get('kind')
        st.session_state['_lr_form_id'] = pending.get('id', '')
        st.session_state['lit_review_open_form'] = None
        kind = st.session_state['_lr_form_kind']
        record_id = st.session_state['_lr_form_id']

    if not kind:
        return

    title = {
        'source': 'Add source',
        'citation': 'Capture passage',
        'edit-citation': 'Edit citation',
        'theme': 'Create theme',
        'synthesis': 'Edit synthesis',
        'link': 'Link evidence',
        'search': 'Search workspace',
    }.get(kind, 'Form')

    @st.dialog(title)
    def _dialog():
        try:
            if kind == 'source':
                _form_source(view)
            elif kind == 'citation':
                _form_citation(view, sources, default_source=record_id)
            elif kind == 'edit-citation':
                citation = next((c for c in citations if c.id == record_id), None)
                if citation:
                    _form_edit_citation(view, citation, sources)
            elif kind == 'theme':
                _form_theme(view)
            elif kind == 'synthesis':
                theme = next((t for t in themes if t.id == record_id), None)
                if theme:
                    _form_synthesis(view, theme)
            elif kind == 'link':
                _form_link(view, themes, citations, sources, record_id)
            elif kind == 'search':
                _form_search(view)
        except (TiferetError, TiferetAPIError) as error:
            st.error(getattr(error, 'message', str(error)))

        if st.button('Cancel', key=f'cancel_{kind}'):
            _close_form()
            st.rerun()

    _dialog()


# ** function: _close_form
def _close_form() -> None:
    '''Clear active form dialog state.'''

    st.session_state['_lr_form_kind'] = None
    st.session_state['_lr_form_id'] = ''


# ** function: request_form
def request_form(kind: str, record_id: str = '') -> None:
    '''Open a form dialog on the next render.'''

    st.session_state['_lr_form_kind'] = kind
    st.session_state['_lr_form_id'] = record_id
    st.rerun()


# ** function: _form_source
def _form_source(view) -> None:
    '''Add source form.'''

    with st.form('add_source_form'):
        title = st.text_input('Source title')
        authors = st.text_input('Authors as printed')
        col1, col2 = st.columns(2)
        with col1:
            year = st.text_input('Year', placeholder='2024')
        with col2:
            medium = st.selectbox('Medium', ['Book', 'PDF', 'Presentation', 'Web'])
        url = st.text_input('Source URL (optional)', placeholder='https://…')
        note = st.text_area('Overview note (optional)', height=100)
        submitted = st.form_submit_button('Add source', type='primary')
        if submitted:
            author_list = _authors_from_field(authors)
            if not title.strip() or not author_list or not year.strip():
                st.error('Title, authors, and year are required.')
                return
            created = feature(
                view,
                'source.add',
                medium=medium_key(medium),
                authors=author_list,
                year=int(year),
                title=title.strip(),
                url=url.strip() or None,
                overview_note=note.strip() or None,
            )
            _close_form()
            set_notice('Source added.')
            go('Sources', created.id)


# ** function: _form_citation
def _form_citation(view, sources, default_source: str = '') -> None:
    '''Capture passage form.'''

    if not sources:
        st.info('Add a source before capturing a passage.')
        return
    options = {f'{s.title} ({medium_label(s.medium)})': s for s in sources}
    labels = list(options.keys())
    default_index = 0
    if default_source:
        for i, source in enumerate(sources):
            if source.id == default_source:
                default_index = i
                break
    with st.form('capture_citation_form'):
        choice = st.selectbox('Source', labels, index=default_index)
        source = options[choice]
        title = st.text_input('Passage title (optional)')
        locator_label = {
            'web': 'Section or heading',
            'presentation': 'Slide or slide range',
        }.get(source.medium, 'Page or page range')
        locator = st.text_input(locator_label, placeholder='e.g. pp. 12–14')
        text = st.text_area('Excerpt or paraphrase', height=140)
        context = st.text_area('Passage context (optional)', height=90)
        submitted = st.form_submit_button('Capture passage', type='primary')
        if submitted:
            if not text.strip() or not locator.strip():
                st.error('Excerpt and locator are required.')
                return
            created = feature(
                view,
                'citation.add',
                source_id=source.id,
                excerpt=text.strip(),
                locator=parse_locator_input(locator, source.medium),
                title=title.strip() or None,
                context_note=context.strip() or None,
            )
            _close_form()
            set_notice('Passage captured. You can now link it to a theme.')
            go('Citations', created.id)


# ** function: _form_edit_citation
def _form_edit_citation(view, citation, sources) -> None:
    '''Edit citation form.'''

    source = next((s for s in sources if s.id == citation.source_id), None)
    medium = getattr(source, 'medium', 'book') if source else 'book'
    with st.form('edit_citation_form'):
        st.caption(f'Source: {getattr(source, "title", citation.source_id)}')
        title = st.text_input('Passage title (optional)', value=citation.title or '')
        locator = st.text_input(
            'Locator',
            value=citation.locator or '',
        )
        text = st.text_area('Excerpt or paraphrase', value=citation.excerpt or '', height=140)
        context = st.text_area(
            'Passage context (optional)',
            value=citation.context_note or '',
            height=90,
        )
        submitted = st.form_submit_button('Save citation', type='primary')
        if submitted:
            feature(
                view,
                'citation.update',
                id=citation.id,
                excerpt=text.strip(),
                locator=parse_locator_input(locator, medium),
                title=title.strip() or None,
                context_note=context.strip() or None,
            )
            _close_form()
            set_notice('Citation updated. Its theme links are unchanged.')
            go('Citations', citation.id)


# ** function: _form_theme
def _form_theme(view) -> None:
    '''Create theme form.'''

    with st.form('create_theme_form'):
        name = st.text_input('Theme name')
        synthesis = st.text_area('Synthesis (optional)', height=140)
        submitted = st.form_submit_button('Create theme', type='primary')
        if submitted:
            if not name.strip():
                st.error('Theme name is required.')
                return
            created = feature(view, 'theme.add', name=name.strip())
            if synthesis.strip():
                feature(
                    view,
                    'theme.update',
                    id=created.id,
                    synthesized_description=synthesis.strip(),
                )
            _close_form()
            set_notice('Theme created.')
            go('Themes', created.id)


# ** function: _form_synthesis
def _form_synthesis(view, theme) -> None:
    '''Edit synthesis form.'''

    with st.form('edit_synthesis_form'):
        synthesis = st.text_area(
            'Synthesis',
            value=theme.synthesized_description or '',
            height=160,
        )
        submitted = st.form_submit_button('Save synthesis', type='primary')
        if submitted:
            feature(
                view,
                'theme.update',
                id=theme.id,
                synthesized_description=synthesis,
            )
            _close_form()
            set_notice('Synthesis updated.')
            go('Themes', theme.id)


# ** function: _form_link
def _form_link(view, themes, citations, sources, record_id: str) -> None:
    '''Link evidence form (theme↔citation).'''

    st.caption('Linking evidence won’t rewrite the theme’s synthesis.')
    page = st.session_state.get('lit_review_page', 'Themes')
    source_by_id = {s.id: s for s in sources}

    if page == 'Themes':
        theme_id = record_id
        linked = set()
        # Load show to know existing links would be ideal; filter by attempting list.
        available = citations
        options = {
            f'{source_by_id.get(c.source_id).title if c.source_id in source_by_id else c.source_id} · {c.locator}': c.id
            for c in available
        }
        with st.form('link_from_theme'):
            if not options:
                st.info('No citations available to link.')
                return
            choice = st.selectbox('Citation', list(options.keys()))
            submitted = st.form_submit_button('Link evidence', type='primary')
            if submitted:
                feature(
                    view,
                    'theme.link',
                    theme_id=theme_id,
                    citation_id=options[choice],
                )
                _close_form()
                set_notice('Evidence linked. The theme synthesis is unchanged.')
                go('Themes', theme_id)
    else:
        citation_id = record_id
        options = {t.name: t.id for t in themes}
        with st.form('link_from_citation'):
            if not options:
                st.info('No themes available to link.')
                return
            choice = st.selectbox('Theme', list(options.keys()))
            submitted = st.form_submit_button('Link evidence', type='primary')
            if submitted:
                feature(
                    view,
                    'theme.link',
                    theme_id=options[choice],
                    citation_id=citation_id,
                )
                _close_form()
                set_notice('Evidence linked. The theme synthesis is unchanged.')
                go('Citations', citation_id)


# ** function: _form_search
def _form_search(view) -> None:
    '''Workspace search dialog using search.query.'''

    query = st.text_input('Find themes, sources, or passages', key='workspace_search_q')
    # Explicit button forces a Streamlit rerun after typing (Enter alone is unreliable in dialogs).
    st.button('Search', type='primary', key='workspace_search_go')
    needle = (query or '').strip()
    if not needle:
        st.caption('Enter a term, then Search.')
        return
    result = feature(view, 'search.query', q=needle)
    hits = []
    for hit in getattr(result, 'themes', []) or []:
        hits.append(('Themes', hit))
    for hit in getattr(result, 'sources', []) or []:
        hits.append(('Sources', hit))
    for hit in getattr(result, 'citations', []) or []:
        hits.append(('Citations', hit))
    if not hits:
        st.info('No matches found.')
        return
    for page, hit in hits:
        label = f'{hit.title}'
        if page == 'Citations':
            label = f'{hit.title} — {getattr(hit, "snippet", "")}'
        if st.button(f'{page}: {label}', key=f'search_hit_{page}_{hit.id}'):
            _close_form()
            go(page, hit.id)
