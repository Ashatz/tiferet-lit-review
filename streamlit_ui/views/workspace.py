"""Single-page workspace shell matching the Figma Make app."""

# *** imports

# ** infra
import streamlit as st
from tiferet_streamlit import ViewContext

# ** app
from ..forms import render_forms, request_form
from ..formatters import (
    filter_text,
    format_locator_display,
    source_subtitle,
    theme_tone,
    tone_colors,
    when,
)
from .. import tokens as t
from ..ui import elements_header, inject_workspace_css
from ..workspace import (
    archived_mode,
    feature,
    get_page,
    get_project_id,
    go,
    list_mode,
    list_projects,
    pop_notice,
    selected_id,
    set_notice,
    set_project_id,
)

# *** views

# ** view: workspace_view
class WorkspaceView(ViewContext):
    '''Figma-aligned research workspace with custom rail navigation.'''

    # * method: render
    def render(self):
        '''Render shell chrome and the active page body.'''

        inject_workspace_css()
        project_id = get_project_id(self)
        projects = list_projects(self)

        # Load workspace catalogs once per render.
        sources = feature(self, 'source.list') or []
        themes = feature(self, 'theme.list') or []
        citations = feature(self, 'citation.list') or []
        source_by_id = {source.id: source for source in sources}

        page = get_page()
        notice = pop_notice()

        # Layout: rail + main.
        rail, main = st.columns([0.22, 0.78], gap='large')
        with rail:
            self._render_rail(projects, project_id, page)
        with main:
            self._render_topbar(page)
            if notice:
                st.success(notice)
            st.markdown('<div class="lr-content">', unsafe_allow_html=True)
            if page == 'Dashboard':
                self._dashboard(sources, themes, citations, source_by_id)
            elif page == 'Themes':
                self._themes(themes, citations, source_by_id)
            elif page == 'Citations':
                self._citations(citations, sources, themes, source_by_id)
            elif page == 'Sources':
                self._sources(sources, citations)
            st.markdown(
                '<div class="lr-footer">Tiferet Literature Review · '
                f'{next((p.name for p in projects if p.id == project_id), project_id)}'
                '</div></div>',
                unsafe_allow_html=True,
            )

        render_forms(self, sources, themes, citations)

    # * method: _render_rail
    def _render_rail(self, projects, project_id, page):
        '''Left navigation rail.'''

        st.markdown(
            '<div class="lr-brand">'
            '<div class="lr-brand-mark">T</div>'
            '<div><div class="lr-brand-title">Tiferet</div>'
            '<div class="lr-brand-sub">Research workspace</div></div></div>',
            unsafe_allow_html=True,
        )
        if projects:
            names = {project.name: project.id for project in projects}
            labels = list(names.keys())
            current_name = next(
                (project.name for project in projects if project.id == project_id),
                labels[0],
            )
            choice = st.selectbox(
                'Project',
                labels,
                index=labels.index(current_name),
                label_visibility='collapsed',
                key='project_switcher',
            )
            if names[choice] != project_id:
                set_project_id(names[choice])
                st.rerun()

        st.markdown('<div class="lr-nav-group">Workspace</div>', unsafe_allow_html=True)
        for label in ('Dashboard', 'Themes', 'Citations'):
            if st.button(
                label,
                key=f'nav_{label}',
                type='primary' if page == label else 'secondary',
                use_container_width=True,
            ):
                go(label)
        st.markdown('<div class="lr-nav-group">Library</div>', unsafe_allow_html=True)
        if st.button(
            'Sources',
            key='nav_Sources',
            type='primary' if page == 'Sources' else 'secondary',
            use_container_width=True,
        ):
            go('Sources')

    # * method: _render_topbar
    def _render_topbar(self, page):
        '''Breadcrumb header + search affordance.'''

        left, right = st.columns([0.7, 0.3])
        with left:
            st.markdown(
                f'<div style="color:{t.COLOR_MUTED};font-size:0.875rem;">'
                f'Workspace <span style="margin:0 0.35rem;">›</span> '
                f'<strong style="color:{t.COLOR_INK};">{page}</strong></div>',
                unsafe_allow_html=True,
            )
        with right:
            if st.button('Search workspace', use_container_width=True, key='top_search'):
                request_form('search')

    # * method: _dashboard
    def _dashboard(self, sources, themes, citations, source_by_id):
        '''Dashboard page body.'''

        unlinked = feature(self, 'citation.list', theme_count_eq=0) or []
        needs_synthesis = [
            theme for theme in themes
            if not (theme.synthesized_description or '').strip()
            and int(getattr(theme, 'linkage_count', 0) or 0) > 0
        ]
        activities = feature(self, 'activity.list') or []

        st.markdown(
            f'''
<div class="lr-hero">
  <div class="lr-eyebrow">— Literature review</div>
  <h1>Research dashboard</h1>
  <p class="lr-muted" style="max-width:26rem;margin-top:0.75rem;">
    Capture evidence, connect it to themes, and pick up where you left off.
  </p>
</div>
            ''',
            unsafe_allow_html=True,
        )
        c1, c2 = st.columns([0.35, 0.65])
        with c1:
            if st.button('+ Capture passage', type='primary', key='dash_capture'):
                request_form('citation')
        with c2:
            if st.button('Add source', key='dash_source'):
                request_form('source')

        m1, m2, m3 = st.columns(3)
        for col, label, count, target, color in (
            (m1, 'Themes', len(themes), 'Themes', 0),
            (m2, 'Captured citations', len(citations), 'Citations', 2),
            (m3, 'Sources', len(sources), 'Sources', 1),
        ):
            well, ink = tone_colors(color)
            with col:
                st.markdown(
                    f'<div class="lr-metric"><div class="lr-muted">{label}</div>'
                    f'<div class="n" style="color:{ink};">{count}</div></div>',
                    unsafe_allow_html=True,
                )
                if st.button(f'Open {target}', key=f'metric_{target}', use_container_width=True):
                    go(target)

        left, right = st.columns([1.75, 1])
        with left:
            st.markdown('<div class="lr-panel">', unsafe_allow_html=True)
            h1, h2 = st.columns([0.7, 0.3])
            with h1:
                st.markdown('### Themes')
                st.caption('The ideas taking shape across your sources.')
            with h2:
                if st.button('View all →', key='dash_themes_all'):
                    go('Themes')
            for theme in themes[:3]:
                self._theme_row(theme, source_by_id, citations)
            if st.button('+ New theme', key='dash_new_theme'):
                request_form('theme')
            st.markdown('</div>', unsafe_allow_html=True)

        with right:
            open_count = len(unlinked) + len(needs_synthesis)
            st.markdown('<div class="lr-panel">', unsafe_allow_html=True)
            st.markdown(
                f'### Needs attention '
                f'<span class="lr-badge">{open_count} open</span>',
                unsafe_allow_html=True,
            )
            if open_count == 0:
                st.caption('You’re all caught up.')
            else:
                if unlinked:
                    if st.button(
                        f'Unlinked citations ({len(unlinked)})',
                        key='attn_unlinked',
                        use_container_width=True,
                    ):
                        go('Citations', mode='unlinked')
                if needs_synthesis:
                    if st.button(
                        f'Themes without synthesis ({len(needs_synthesis)})',
                        key='attn_syn',
                        use_container_width=True,
                    ):
                        go('Themes', mode='unsynthesized')
            st.markdown('</div>', unsafe_allow_html=True)

            st.markdown('<div class="lr-panel" style="margin-top:1rem;">', unsafe_allow_html=True)
            st.markdown('### Recent activity')
            for activity in activities[:5]:
                label = getattr(activity, 'action', 'activity')
                subject = getattr(activity, 'subject_id', '')
                stamp = when(getattr(activity, 'occurred_at', 0))
                st.markdown(
                    f'<div style="display:flex;justify-content:space-between;gap:0.5rem;'
                    f'padding:0.4rem 0;border-top:1px solid {t.COLOR_LINE};">'
                    f'<div><strong>{subject}</strong><div class="lr-muted">{label}</div></div>'
                    f'<div class="lr-muted">{stamp}</div></div>',
                    unsafe_allow_html=True,
                )
            if not activities:
                st.caption('No activity yet.')
            st.markdown('</div>', unsafe_allow_html=True)

    # * method: _theme_row
    def _theme_row(self, theme, source_by_id, citations):
        '''Clickable theme list row.'''

        well, ink = tone_colors(theme_tone(theme.id))
        synthesis = (theme.synthesized_description or '').strip() or 'No synthesis yet.'
        cite_count = int(getattr(theme, 'linkage_count', 0) or 0)
        # Approximate unique sources from show when cheap; use linkage_count alone in list.
        meta = f'{cite_count} citations'
        # Streamlit collapses newlines in button labels; use an em dash separator.
        if st.button(
            f'{theme.name} — {synthesis} — {meta}',
            key=f'theme_row_{theme.id}',
            use_container_width=True,
        ):
            go('Themes', theme.id)

    # * method: _themes
    def _themes(self, themes, citations, source_by_id):
        '''Themes list or detail.'''

        selected = selected_id()
        if selected:
            self._theme_detail(selected, citations, source_by_id)
            return

        elements_header(
            key='themes_header',
            breadcrumb='Workspace > Themes',
            title='Themes',
            subtitle='Develop ideas across your sources',
        )
        top = st.columns([0.7, 0.3])
        with top[1]:
            if st.button('+ New theme', type='primary', key='themes_new'):
                request_form('theme')

        mode = list_mode()
        needs = [
            theme for theme in themes
            if not (theme.synthesized_description or '').strip()
            and int(getattr(theme, 'linkage_count', 0) or 0) > 0
        ]
        fcol, mcol, ccol = st.columns([0.45, 0.4, 0.15])
        with fcol:
            query = st.text_input('Filter themes…', key='themes_filter', label_visibility='collapsed', placeholder='Filter themes…')
        with mcol:
            b1, b2 = st.columns(2)
            with b1:
                if st.button('All', type='primary' if mode == 'all' else 'secondary', key='themes_all'):
                    go('Themes', mode='all')
            with b2:
                if st.button(
                    f'Without synthesis ({len(needs)})',
                    type='primary' if mode == 'unsynthesized' else 'secondary',
                    key='themes_unsyn',
                ):
                    go('Themes', mode='unsynthesized')
        need_ids = {theme.id for theme in needs}
        filtered = []
        for theme in themes:
            if mode == 'unsynthesized' and theme.id not in need_ids:
                continue
            if not filter_text(query, [theme.name, theme.synthesized_description or '']):
                continue
            filtered.append(theme)
        with ccol:
            st.caption(f'{len(filtered)} results')

        st.markdown('<div class="lr-panel">', unsafe_allow_html=True)
        for theme in filtered:
            self._theme_row(theme, source_by_id, citations)
        if not filtered:
            st.caption('No matching records.')
        st.markdown('</div>', unsafe_allow_html=True)

    # * method: _theme_detail
    def _theme_detail(self, theme_id, citations, source_by_id):
        '''Theme detail with synthesis and evidence.'''

        if st.button('← All themes', key='back_themes'):
            go('Themes')
        theme = feature(self, 'theme.show', id=theme_id, include_retired=True)
        cite_count = int(getattr(theme, 'linkage_count', 0) or 0)
        elements_header(
            key='theme_detail_header',
            breadcrumb='Workspace > Themes',
            title=theme.name,
            subtitle=f'{cite_count} active citations',
        )
        c1, c2 = st.columns([0.7, 0.3])
        with c2:
            if st.button('Link citation', type='primary', key='theme_link'):
                request_form('link', theme_id)

        st.markdown('<div class="lr-panel">', unsafe_allow_html=True)
        h1, h2 = st.columns([0.7, 0.3])
        with h1:
            st.markdown('### Synthesis')
        with h2:
            if st.button('Edit synthesis', key='edit_syn'):
                request_form('synthesis', theme_id)
        body = (theme.synthesized_description or '').strip() or (
            'No synthesis yet. Write a summary of what the active evidence says about this theme.'
        )
        st.write(body)
        st.markdown('</div>', unsafe_allow_html=True)

        archived = archived_mode()
        a1, a2 = st.columns(2)
        active_links = getattr(theme, 'citations', None) or []
        retired_links = getattr(theme, 'retired_citations', None) or []
        with a1:
            if st.button(
                f'Active evidence ({len(active_links)})',
                type='primary' if not archived else 'secondary',
                key='ev_active',
            ):
                go('Themes', theme_id, archived=False)
        with a2:
            if st.button(
                f'Retired evidence ({len(retired_links)})',
                type='primary' if archived else 'secondary',
                key='ev_retired',
            ):
                go('Themes', theme_id, archived=True)

        rows = retired_links if archived else active_links
        if not rows:
            st.caption(
                'No retired evidence.'
                if archived
                else 'No active evidence yet. Link a captured passage to get started.'
            )
        for linked in rows:
            citation = linked
            source = source_by_id.get(getattr(citation, 'source_id', ''), None)
            loc = format_locator_display(
                getattr(citation, 'locator', ''),
                getattr(source, 'medium', 'book') if source else 'book',
            )
            st.markdown('<div class="lr-panel" style="margin-top:0.75rem;">', unsafe_allow_html=True)
            st.markdown(
                f'**{getattr(source, "title", citation.source_id)} · {loc}**'
            )
            st.write(getattr(citation, 'excerpt', ''))
            b1, b2 = st.columns(2)
            with b1:
                if st.button('View citation', key=f'view_c_{citation.id}'):
                    go('Citations', citation.id)
            with b2:
                label = 'Reinstate' if archived else 'Retire evidence'
                if st.button(label, key=f'toggle_link_{citation.id}_{archived}'):
                    feature(
                        self,
                        'theme.reinstate' if archived else 'theme.retire',
                        citation_id=citation.id,
                        theme_id=theme_id,
                    )
                    set_notice(
                        'Evidence reinstated.'
                        if archived
                        else 'Evidence retired. It remains available under Retired evidence.'
                    )
                    go('Themes', theme_id, archived=archived)
            st.markdown('</div>', unsafe_allow_html=True)

    # * method: _citations
    def _citations(self, citations, sources, themes, source_by_id):
        '''Citations list or detail.'''

        selected = selected_id()
        if selected:
            self._citation_detail(selected, sources, themes, source_by_id)
            return

        elements_header(
            key='citations_header',
            breadcrumb='Workspace > Citations',
            title='Citations',
            subtitle='Find passages and connect them to themes.',
        )
        top = st.columns([0.7, 0.3])
        with top[1]:
            if st.button('+ Capture passage', type='primary', key='cites_new'):
                request_form('citation')

        mode = list_mode()
        unlinked = feature(self, 'citation.list', theme_count_eq=0) or []
        unlinked_ids = {citation.id for citation in unlinked}
        rows = unlinked if mode == 'unlinked' else citations

        fcol, mcol, ccol = st.columns([0.45, 0.4, 0.15])
        with fcol:
            query = st.text_input(
                'Filter citations…',
                key='cites_filter',
                label_visibility='collapsed',
                placeholder='Filter citations…',
            )
        with mcol:
            b1, b2 = st.columns(2)
            with b1:
                if st.button('All', type='primary' if mode == 'all' else 'secondary', key='cites_all'):
                    go('Citations', mode='all')
            with b2:
                if st.button(
                    f'Unlinked ({len(unlinked)})',
                    type='primary' if mode == 'unlinked' else 'secondary',
                    key='cites_unlinked',
                ):
                    go('Citations', mode='unlinked')

        filtered = []
        for citation in rows:
            source = source_by_id.get(citation.source_id)
            title = getattr(source, 'title', '') if source else ''
            if not filter_text(query, [title, citation.excerpt or '', citation.locator or '', citation.title or '']):
                continue
            filtered.append(citation)
        with ccol:
            st.caption(f'{len(filtered)} results')

        st.markdown('<div class="lr-panel">', unsafe_allow_html=True)
        for citation in filtered:
            source = source_by_id.get(citation.source_id)
            loc = format_locator_display(
                citation.locator,
                getattr(source, 'medium', 'book') if source else 'book',
            )
            title = citation.title or f'{getattr(source, "title", "Passage")} · {loc}'
            subtitle = citation.excerpt if citation.title else citation.excerpt
            badge = 'Unlinked' if citation.id in unlinked_ids else ''
            # Streamlit collapses newlines in button labels.
            label = f'{title} — {subtitle}'
            if badge:
                label += f' [{badge}]'
            if st.button(label, key=f'cite_row_{citation.id}', use_container_width=True):
                go('Citations', citation.id)
        if not filtered:
            st.caption('No matching records.')
        st.markdown('</div>', unsafe_allow_html=True)

    # * method: _citation_detail
    def _citation_detail(self, citation_id, sources, themes, source_by_id):
        '''Citation detail.'''

        if st.button('← All citations', key='back_cites'):
            go('Citations')
        citation = feature(self, 'citation.show', id=citation_id)
        source = source_by_id.get(citation.source_id)
        loc = format_locator_display(
            citation.locator,
            getattr(source, 'medium', 'book') if source else 'book',
        )
        elements_header(
            key='cite_detail_header',
            breadcrumb='Workspace > Citations',
            title=citation.title or 'Citation detail',
            subtitle='A passage captured from your reading.',
        )
        c1, c2 = st.columns([0.7, 0.3])
        with c2:
            if st.button('Link to theme', type='primary', key='cite_link'):
                request_form('link', citation_id)

        st.markdown('<div class="lr-panel">', unsafe_allow_html=True)
        h1, h2 = st.columns([0.75, 0.25])
        with h1:
            if source and st.button(
                f'{source.title} · {loc}',
                key='cite_source_link',
            ):
                go('Sources', source.id)
            else:
                st.markdown(f'**{getattr(source, "title", citation.source_id)} · {loc}**')
        with h2:
            if st.button('Edit citation', key='edit_cite'):
                request_form('edit-citation', citation_id)
        st.write(citation.excerpt)
        if citation.context_note:
            st.markdown('**Passage context**')
            st.write(citation.context_note)
        st.markdown('</div>', unsafe_allow_html=True)

        st.markdown('<div class="lr-panel" style="margin-top:1rem;">', unsafe_allow_html=True)
        st.markdown('### Linked themes')
        # Derive linked themes by scanning theme.show would be heavy; use theme.list + filter via unlinked complement.
        linked_any = False
        for theme in themes:
            shown = feature(self, 'theme.show', id=theme.id, include_retired=True)
            for linked in getattr(shown, 'citations', []) or []:
                if linked.id == citation_id:
                    linked_any = True
                    if st.button(theme.name, key=f'linked_theme_{theme.id}'):
                        go('Themes', theme.id)
            for linked in getattr(shown, 'retired_citations', []) or []:
                if linked.id == citation_id:
                    linked_any = True
                    if st.button(
                        f'{theme.name} · Retired',
                        key=f'retired_theme_{theme.id}',
                    ):
                        go('Themes', theme.id, archived=True)
        if not linked_any:
            st.caption('This citation hasn’t been linked to a theme.')
        st.markdown('</div>', unsafe_allow_html=True)

    # * method: _sources
    def _sources(self, sources, citations):
        '''Sources list or detail.'''

        selected = selected_id()
        if selected:
            self._source_detail(selected, sources, citations)
            return

        elements_header(
            key='sources_header',
            breadcrumb='Workspace > Sources',
            title='Sources',
            subtitle='Manage the works behind your evidence.',
        )
        top = st.columns([0.7, 0.3])
        with top[1]:
            if st.button('+ Add source', type='primary', key='sources_new'):
                request_form('source')

        fcol, ccol = st.columns([0.85, 0.15])
        with fcol:
            query = st.text_input(
                'Filter sources…',
                key='sources_filter',
                label_visibility='collapsed',
                placeholder='Filter sources…',
            )
        filtered = [
            source for source in sources
            if filter_text(
                query,
                [
                    source.title,
                    source_subtitle(source),
                    source.overview_note or '',
                ],
            )
        ]
        with ccol:
            st.caption(f'{len(filtered)} results')

        st.markdown('<div class="lr-panel">', unsafe_allow_html=True)
        for source in filtered:
            if st.button(
                f'{source.title} — {source_subtitle(source)}',
                key=f'source_row_{source.id}',
                use_container_width=True,
            ):
                go('Sources', source.id)
        if not filtered:
            st.caption('No matching records.')
        st.markdown('</div>', unsafe_allow_html=True)

    # * method: _source_detail
    def _source_detail(self, source_id, sources, citations):
        '''Source detail.'''

        if st.button('← All sources', key='back_sources'):
            go('Sources')
        source = next((item for item in sources if item.id == source_id), None)
        if source is None:
            # Fall back to list reload if needed.
            source = next(
                (item for item in (feature(self, 'source.list') or []) if item.id == source_id),
                None,
            )
        if source is None:
            st.error('Source not found.')
            return
        elements_header(
            key='source_detail_header',
            breadcrumb='Workspace > Sources',
            title=source.title,
            subtitle=source_subtitle(source),
        )
        c1, c2 = st.columns([0.7, 0.3])
        with c2:
            if st.button('+ Capture passage', type='primary', key='source_capture'):
                request_form('citation', source.id)

        st.markdown('<div class="lr-panel">', unsafe_allow_html=True)
        st.markdown('### Overview note')
        st.write((source.overview_note or '').strip() or 'No overview note was added.')
        if source.source_url:
            st.markdown(f'[Open source URL]({source.source_url})')
        st.markdown('</div>', unsafe_allow_html=True)

        st.markdown('### Captured passages')
        related = [citation for citation in citations if citation.source_id == source.id]
        if not related:
            st.caption('No passages captured from this source yet.')
        for citation in related:
            loc = format_locator_display(citation.locator, source.medium)
            st.markdown('<div class="lr-panel" style="margin-top:0.75rem;">', unsafe_allow_html=True)
            st.markdown(f'**{source.title} · {loc}**')
            st.write(citation.excerpt)
            if st.button('View citation', key=f'src_cite_{citation.id}'):
                go('Citations', citation.id)
            st.markdown('</div>', unsafe_allow_html=True)
