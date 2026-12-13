#!/usr/bin/env python
"""Seed a Figma-aligned demo project into ``.lit_review`` (idempotent)."""

# *** imports

# ** core
from __future__ import annotations

# ** app
from app.blueprints import build_app

# *** constants

# ** constant: project_id
PROJECT_ID = 'default'

# ** constant: sources
SOURCES = [
    dict(
        medium='book',
        authors=['Lev Vygotsky'],
        year=1978,
        title='Mind in Society',
        overview_note='Foundational account of mediation and the zone of proximal development.',
    ),
    dict(
        medium='book',
        authors=['Jean Lave', 'Etienne Wenger'],
        year=1991,
        title='Situated Learning',
        overview_note='Learning as legitimate peripheral participation in communities of practice.',
    ),
    dict(
        medium='pdf',
        authors=['John Flavell'],
        year=1979,
        title='Metacognition and Cognitive Monitoring',
        overview_note='Classic framing of metacognitive knowledge and monitoring.',
    ),
    dict(
        medium='book',
        authors=['John Bransford et al.'],
        year=2000,
        title='How People Learn',
        overview_note='National Research Council synthesis on learning, transfer, and design.',
    ),
    dict(
        medium='pdf',
        authors=['David Perkins', 'Gavriel Salomon'],
        year=1992,
        title='Transfer of Learning',
        overview_note='Conditions that support near and far transfer.',
    ),
    dict(
        medium='pdf',
        authors=['Allan Collins et al.'],
        year=1991,
        title='Cognitive Apprenticeship',
        overview_note='Making expert thinking visible through modeling, coaching, and fading.',
    ),
    dict(
        medium='book',
        authors=['Edwin Hutchins'],
        year=1995,
        title='Distributed Cognition',
        overview_note='Cognition distributed across people, tools, and environments.',
    ),
    dict(
        medium='book',
        authors=['Etienne Wenger'],
        year=1998,
        title='Communities of Practice',
        overview_note='How shared practice shapes meaning, identity, and learning.',
    ),
]

# ** constant: themes
THEMES = [
    dict(
        name='Situated and distributed cognition',
        synthesis=(
            'Thinking is shaped by the tools, people, and environments in which it happens.'
        ),
    ),
    dict(
        name='Scaffolding and guided practice',
        synthesis=(
            'Strategic support makes expert reasoning visible and gradually transfers '
            'responsibility.'
        ),
    ),
    dict(
        name='Metacognition in learning',
        synthesis=(
            'Learners develop agency by monitoring, evaluating, and adapting their own '
            'strategies.'
        ),
    ),
    dict(
        name='Learning transfer',
        synthesis='',
    ),
]

# ** constant: citations
# (source_title, locator, excerpt, title?, context?)
CITATIONS = [
    (
        'Distributed Cognition',
        '48-50',
        'Coordination across people and artifacts is part of the cognitive system.',
        None,
        None,
    ),
    (
        'Situated Learning',
        '35-35',
        'Participation in a community changes how a newcomer learns.',
        None,
        None,
    ),
    (
        'Mind in Society',
        '57-57',
        'Social interaction is central to the development of higher mental functions.',
        None,
        None,
    ),
    (
        'Communities of Practice',
        '52-52',
        'Shared practice provides a setting in which meaning is negotiated.',
        None,
        None,
    ),
    (
        'Cognitive Apprenticeship',
        '8-9',
        'Modeling and coaching expose reasoning that beginners cannot otherwise see.',
        None,
        None,
    ),
    (
        'How People Learn',
        '61-61',
        'Useful feedback helps learners revise their understanding.',
        None,
        None,
    ),
    (
        'Mind in Society',
        '86-86',
        'Supported performance can reveal emerging capabilities.',
        None,
        None,
    ),
    (
        'Metacognition and Cognitive Monitoring',
        '906-906',
        'Monitoring understanding is part of regulating cognition.',
        None,
        None,
    ),
    (
        'How People Learn',
        '67-67',
        'Learners benefit from regularly reflecting on their progress.',
        None,
        None,
    ),
    (
        'Transfer of Learning',
        '4-4',
        'Transfer depends in part on recognizing where prior learning applies.',
        None,
        None,
    ),
    (
        'Situated Learning',
        '53-53',
        'Changing participation can also change a learner’s identity.',
        None,
        None,
    ),
    (
        'Cognitive Apprenticeship',
        '11-11',
        'Comparing approaches encourages learners to articulate their reasoning.',
        None,
        None,
    ),
]

# ** constant: links
# (theme_name, citation_excerpt_prefix)
LINKS = [
    ('Situated and distributed cognition', 'Coordination across people'),
    ('Situated and distributed cognition', 'Participation in a community'),
    ('Situated and distributed cognition', 'Social interaction is central'),
    ('Situated and distributed cognition', 'Shared practice provides'),
    ('Scaffolding and guided practice', 'Modeling and coaching expose'),
    ('Scaffolding and guided practice', 'Useful feedback helps'),
    ('Scaffolding and guided practice', 'Supported performance can'),
    ('Metacognition in learning', 'Monitoring understanding is'),
    ('Metacognition in learning', 'Learners benefit from regularly'),
    ('Learning transfer', 'Transfer depends in part'),
]

# *** functions

# ** function: _run
def _run(app, feature_id: str, **data):
    '''Dispatch a feature with ``data=``.'''

    return app.run(feature_id=feature_id, data=data)


# ** function: ensure_project
def ensure_project(app) -> str:
    '''Create the demo project if missing; return its id.'''

    projects = _run(app, 'project.list') or []
    for project in projects:
        if project.id == PROJECT_ID:
            return PROJECT_ID
    _run(app, 'project.add', id=PROJECT_ID, name='Default')
    return PROJECT_ID


# ** function: seed
def seed() -> dict:
    '''
    Seed demo sources/themes/citations/links when the project is empty.

    :return: Counts of seeded entities (zeros when already populated).
    :rtype: dict
    '''

    app = build_app()
    project_id = ensure_project(app)
    existing = _run(app, 'source.list', project_id=project_id) or []
    if existing:
        return {
            'project_id': project_id,
            'skipped': True,
            'sources': len(existing),
            'themes': len(_run(app, 'theme.list', project_id=project_id) or []),
            'citations': len(_run(app, 'citation.list', project_id=project_id) or []),
        }

    sources_by_title = {}
    for payload in SOURCES:
        source = _run(app, 'source.add', project_id=project_id, **payload)
        sources_by_title[source.title] = source

    themes_by_name = {}
    for payload in THEMES:
        theme = _run(app, 'theme.add', project_id=project_id, name=payload['name'])
        if payload['synthesis']:
            _run(
                app,
                'theme.update',
                project_id=project_id,
                id=theme.id,
                synthesized_description=payload['synthesis'],
            )
        themes_by_name[payload['name']] = theme

    citations_by_excerpt = {}
    for title, locator, excerpt, cite_title, context in CITATIONS:
        source = sources_by_title[title]
        citation = _run(
            app,
            'citation.add',
            project_id=project_id,
            source_id=source.id,
            excerpt=excerpt,
            locator=locator,
            title=cite_title,
            context_note=context,
        )
        citations_by_excerpt[excerpt] = citation

    for theme_name, prefix in LINKS:
        theme = themes_by_name[theme_name]
        citation = next(
            citation
            for excerpt, citation in citations_by_excerpt.items()
            if excerpt.startswith(prefix)
        )
        _run(
            app,
            'theme.link',
            project_id=project_id,
            theme_id=theme.id,
            citation_id=citation.id,
        )

    return {
        'project_id': project_id,
        'skipped': False,
        'sources': len(SOURCES),
        'themes': len(THEMES),
        'citations': len(CITATIONS),
        'links': len(LINKS),
    }


# *** exec

if __name__ == '__main__':
    result = seed()
    print(result)
