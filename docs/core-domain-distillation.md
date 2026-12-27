# Core Domain Distillation — Tiferet Literature Review Knowledge Base

**Status:** Draft · **Domain:** `lit-review` · **Code:** `app/` · **Branch:** `v1.x-proto`
**Companion:** `docs/domain-vision.md`

## 1. Purpose of this document

The vision statement says *what* this knowledge base is for. This document says
*how the domain is meant to work*: the vocabulary, the behaviors, the rules
those behaviors enforce, and the way the pieces relate. It is the reference a
contributor should read before writing the first domain object, and the
reference a reviewer should read before judging whether a change belongs.

**This distillation is still the conceptual reference**, even though capture,
theme synthesis, and APA rendering now exist on `v1.x-proto`. Where a claim
needs grounding, it is grounded in the Tiferet conventions this application is
built with — `DomainObject`, `DomainEvent`, `Aggregate`/`TransferObject`, and
`Service` — and, where already implemented, in `app/domain/`. Section 10 remains
the list of slices this vocabulary is meant to keep honest.

It is written to be legible to a technical-adjacent reader who has not yet read
the framework's own conventions in depth. Where a term is unavoidable, it is
defined once, in Section 3, and then used consistently.

## 2. The core domain, restated precisely

The core domain is **capturing sourced evidence and synthesizing it into
themes that can be arranged into an outline and drafted, correctly cited,
into a paper**.

A piece of reading does not become useful by being stored. An unattached
bibliographic stub is inert. An attached source document is still not a
citation — it is the work you can reopen, download under a stable name, or
compare — but meaning is made only once a specific passage is pulled out as
evidence and connected to an idea that recurs elsewhere in the literature.
That connection is where the intellectual work happens: not at the moment a
source is added, not at the moment a file is attached, and not at the moment
a passage is copied out, but at the moment a passage is told to belong to an
idea that other passages, from other works, also belong to.

The domain has exactly one shape:

> **Capture** a source (and optionally record its URL) → **attach** its document when the file is on hand →
> **cite** a passage from it → **link** the citation to a theme →
> **synthesize** the theme's description (curated or on demand) → **compose**
> an abstract from a selection of themes → **render** the citation in the
> paper's required style → **assemble** an outline of named slots → **open a
> paper** from that outline → **draft** each paper section.

and exactly two axes of variation:

1. **Source medium** — the kind of work being read (PDF, book, presentation,
   journal article, and whatever is added later), which determines what
   bibliographic fields are expected and what a "locator" (the passage's
   precise position) means for that medium.
2. **Citation style** — the named formatting convention (APA, MLA, Chicago, or
   another) a given paper requires, which determines how a bibliographic
   record and a locator render into an in-text citation and a reference-list
   entry.

Everything else — attaching or retrieving a source's named document, recording
a citation's excerpt and locator, linking a citation to a theme,
re-synthesizing a theme's description as its linkages grow, composing an
abstract from a selection of themes, assembling an outline, and opening a
paper whose sections can be drafted — is identical regardless of what kind of source is
being read or what style the paper eventually needs. How a locator maps into
an attached file, and which extension a download name carries, still follow
the source-medium axis. That asymmetry is the single most important fact
about this domain, and Section 8 treats it directly.

## 3. Ubiquitous language

**Source** — a work being read: a PDF, a book, a presentation, a web text, or
another medium added later. Carries a bibliographic record, an optional
researcher overview note about that work as a whole, an optional source URL
naming the online edition or access location the researcher used, and, when
the researcher has the file, a named source document. Overview note, source
URL, and document are each independent and optional; the bibliographic record
is not.

**Overview note** — an optional researcher-authored note about one Source as a
whole: its scope, thesis, relevance, or provenance. It is available for every
source medium. It is not a Citation's passage-specific context note and not an
Abstract, which states an argument across selected themes.

**Source URL** — the optional absolute HTTP(S) location a researcher records
for a Source or its online edition. It is provenance/access metadata, not a
claim that the location is currently reachable or authentic. Capture validates
its syntax locally and never resolves, fetches, redirects, scrapes, or archives
it. The URL can be recorded for any source medium.

**Source document** — the optional body of a source: the bytes of the work
itself, held with that source and no other. It has no identity of its own.
A generic knowledge-base document type, if used underneath a Paper, is
infrastructure — not this noun and not "the outline." It is created by
attaching a file to an existing source, not as a standalone record.

**Document name** — the API / download filename stored on the Source. When a
source document is retrieved, this is the name the file is written under — not
the original upload name on disk. If the caller does not supply one, the
Source derives a default from its bibliographic record
(`{first_author_slug}[_et_al]_{year}_{title_slug}.{ext}`), with `et_al` only
when there is more than one SourceAuthor. Deriving that name is Source
behavior, the same family as `authors_short`.

**Bibliographic record** — the structured metadata about a source (its
SourceAuthors, year, title, container title, publisher, and the other fields a
citation style needs) required to reference it correctly. Captured once, per
source, and reused by every citation and every rendering drawn from that source.

**SourceAuthor** — a value object copied onto a Source: the name as it appears
on that work, and only the name. It has no identity of its own, no publisher
id, and no life-cycle separate from the Source it belongs to. It is not created
on its own; `SourceAggregate.add_author` copies the printed name onto the
source. Persistence may rehydrate the same value object from stored display
names. Parsing a captured name into a family name and initials, and joining
those names for in-text or reference-list form, is behavior of SourceAuthor and
Source — not of a render event.

**Author** — a person who writes. This domain does not model Authors. Treating
a SourceAuthor as an Author (giving it an id, merging two names into one
person, or looking people up) is out of scope and would be a different bounded
context.

**Locator** — the precise position of a passage within a source: a page range
for a PDF or book, a slide range for a presentation, and whatever position
concept a future medium requires (see Section 4). A locator's stored shape and
its rendered label follow the Source's declared locator convention; a numeric
range alone does not imply pages.

**Citation** — an excerpt or paraphrase pulled from a source, together with its locator
and an optional surrounding-context note that make it intelligible on its
own. The atomic unit of evidence in this domain. Its excerpt and context
note are evidence text, not short metadata: the persistence boundary must
preserve their stored text up to a declared capacity and reject oversize input
rather than silently cutting it. A Citation also has a **type**: `default`
stores local `source_id`, `locator`, and evidence excerpt; `link` stores a live
pointer `project_id:citation_id` in excerpt instead of passage text. A link is
not a second excerpt and not a citation–theme Linkage.

A citation is **active** or **inactive**. A new citation is born active.
**Deactivating** a citation (also spoken of as retiring it) says that this
piece of evidence is no longer in the live reading set: it is excluded from
the default citation list, from workspace search, and from theme synthesis
and theme evidence views, but it is not deleted. Show by id still returns
it, marked inactive, so it can be inspected and restored. Deactivation is
reversible (**activation**), because it is an editorial judgment rather than
a correction. Unlike a linkage, a citation carries no retirement timestamp
or reason — only `is_active`, plus `updated_at` stamped on the mutation.
Deactivating a citation does **not** retire its linkages; the joins remain,
and the citation simply drops out of the load-bearing set until it is
activated again. Citation inactivity and linkage retirement are different
facts: one withdraws the evidence unit from default discovery; the other
says that one mapping of that unit to a theme has been displaced.

**Citation title** — an optional, researcher-authored label for a single
citation: a short name for that particular excerpt, not the work it came from.
It is distinct from `Source.title`, the bibliographic title every citation
drawn from that source already shares. Omitting it leaves the citation
title-less; a blank or whitespace-only value is the same as omitting it.
Citation title never enters citation-style rendering (5.7) — that reads
`Source.title` only.

**Theme** — a strand of meaning that gathers citations from one or more
sources. A theme carries a **synthesized description**: a standing, current
statement of what its linked citations collectively say, distinct from any one
citation's wording.

**Linkage** — the structural relationship connecting a citation to a theme.
Forming a linkage is the atomic act of attaching evidence to an idea,
incrementing the theme's linkage count without destructively overwriting any
existing narrative description. A citation may hold linkages to more than one
theme. A linkage may also carry an optional **relevancy weight**: a
researcher-confirmed judgment of thematic novelty for that one mapping, an
integer from 1 to 100. The weight is not on the Citation and not on the Theme.
Absent means unjudged, not a low score and not `0`. A new linkage is born
unweighted.

A linkage is **active** or **retired**. Retiring a linkage says that the
evidence was once load-bearing for this theme and has since been displaced —
typically because better-grounded sources arrived and made the original
redundant. A retired linkage is excluded from synthesis and from the default
evidence view, but it is not deleted: a linkage that was superseded is a
different fact than a linkage that was never formed, and this domain keeps
both. Retirement is reversible (**reinstatement**), because it is an editorial
judgment rather than a correction. Retiring a linkage created *in error* — as
opposed to one that was displaced — is a different act and is not modeled yet.

**Synthesis** — the evaluative act of generating or revising a standing
description against a full related set. For a theme, that set is its **active**
linked citations that are themselves still **active**; for an abstract, that
set is its linked themes. Can be performed manually (curated editorial
synthesis), invoked on demand, or requested at link time via an opt-in flag. Theme synthesis and abstract synthesis are the
same *kind* of act and **different services** — they do not share one
implementation or one prompt. Theme synthesis does not read relevancy weight.
Setting a weight does not synthesize.

**Abstract** — a standing brief of one argument, composed from a chosen set of
themes. It lives in the knowledge base without a Paper. It is not a theme of
themes, not a source's published abstract, and not a **Paper Abstract**. A
source's printed abstract, if captured later, is bibliographic data on the
Source and must not share this noun.

**AbstractTheme** — the unidirectional join from an abstract to a theme.
Forming it includes a theme in that argument and does not rewrite the
abstract's body. A theme may appear in many abstracts; the theme does not own
those abstracts.

**Citation style** — a named formatting convention (e.g. APA, MLA, Chicago)
that determines how a bibliographic record and a locator are rendered.

**Formatted reference** — a bibliographic record rendered, in a given citation
style, into the reference-list entry form for a source.

**In-text citation** — a citation's locator rendered, in a given citation
style, into the short parenthetical or footnote form used inline in prose.

**Assembly** — arranging named slots into an **Outline**, then including
themes in those slots. Assembly is a researcher or agent act: name the
outline, add slots, add or remove themes. It is **not** synthesis — there
is no outline synthesizer and no prompt that invents the order. Assembly
does not draft prose and does not create a Paper.

**Outline** — an ordered set of named slots. It is the arrangement of an
argument, not the manuscript. Opening a paper **copies** those slots into
Paper Sections and then the two diverge. The outline remains as origin
record (`Paper.outline_id`); it is not a live twin and is not kept in sync.
Re-arranging the *whole* argument means assembling a **new** outline, then
opening a **new** paper. Adding a slot, or adding or removing a theme on an
existing slot that has not yet been opened, is still the same arrangement.

**OutlineSlot** — the outline form of a section: a stable `id`, a human
`title`, and an optional list of themes. It is owned by the Outline, has no
drafted `content` or `context`, and is not a Theme. Themes may be omitted at
create and added or removed later. Nested / hierarchical slots are out of
scope for this pass.

**Paper** — the manuscript aggregate. It owns a Paper Abstract, ordered Paper
Sections, and the Paper Citations used in that manuscript. Children are
created through the paper, not as standalone records.

**Paper Abstract** — the brief owned by a Paper. It may be copied from a KB
Abstract and then edited. It is not the KB Abstract noun.

**Paper Section** — a part of a Paper: title, drafted content (human or
agent), a **context** note (why this section exists / why it was drafted this
way), and an ordered list of themes that justify it. A section may have zero
citations (methods, results). Theme membership is a join, not a blob of ids.

**Paper Citation** — a citation *used in this manuscript*, resolved to a KB
Citation / Source. Not a second evidence store.

**Publication** — a later event: venue, date, DOI. Not part of drafting. When
a paper is published, that appearance can become a Source.

**Provenance** — the unbroken path from drafted paper-section content back
through its themes and citations to sources, and from an outline slot the
same way. Retired linkages stay on that path: they no longer feed synthesis,
but they still resolve to a real citation and a real source, so the record of
what once supported a theme survives. An inactive citation likewise stays on
that path: it is still a real row, readable by id, even though default list,
search, and theme evidence no longer surface it.

**Backup** — a catalog record of one saved snapshot of a project's HDF5
research store. Backup is not a research-graph noun: it does not live in the
HDF5 file and it does not participate in sources, citations, themes, or
papers. A **local backup** is the file `.backup/{stem}.{sequence}.h5`. A
**monday backup** is the Store Backups board item whose Name is that
filename, whose Project store is the catalog project name, whose Series and
Path name the local series, and whose Database column holds the uploaded
HDF5 file. State is `Current` or `Superseded`. Sequence is per store stem.

**Save backup** — copy the live project store into the next unused local
sequence. Save does not require monday. It never overwrites an existing
`.backup` file.

**Upload backup** — send a local snapshot to monday: create the board item,
upload the HDF5 file to Database, mark earlier Current rows for that project
Superseded, and record the catalog `backup_version` / `last_backup_at`.
Upload may save first when no local path is supplied.

## 4. What the domain reads / operates on

The domain operates on bibliographic data about a source, on citation text
the researcher (or an agent) has already extracted, and — when attached — on
the named source document that belongs to that source. It does not parse the
file. That is a deliberate boundary (Section 9): PDF text extraction,
presentation-deck parsing, OCR, and the mechanics of getting words out of a
book are infrastructure the domain depends on, not part of it. Asking for "the
body of this source" or "the bytes at this locator" is domain; turning those
bytes into words is infrastructure.

What is captured, per source medium:

- **PDF or book (today):** SourceAuthors (names as printed), year, title, and
  publisher-family fields, plus a page-range locator for each citation drawn
  from it. An optional source URL can name the publisher or online edition. The
  CLI may accept those names as strings; `AddSource` copies each one onto the
  source through `SourceAggregate.add_author`.
- **Web:** the same bibliographic record, plus an optional source URL. Its
  locator is a non-blank textual reference such as a chapter, section, verse,
  heading, fragment, or page-like position — for example, an open online
  textbook's module reference (`5.1`) or a web article's heading anchor. It is
  not forced into a page-range convention.
- **Presentation:** the same Source bibliographic record and optional
  overview note, plus a slide-range locator for each selectively captured
  citation. A presentation is not a manifest or inventory of every slide.
- **Any future medium** (journal article, web page, dataset, and so on) is
  expected to supply the same two things — a bibliographic record and a
  locator convention appropriate to that medium — without changing anything
  about how citations, linkages, or themes work. This is the leverage point of
  the source-medium axis: new mediums are new *field sets and locator shapes*,
  not new domain behavior.

At render time, the domain also takes a **citation style selection** as input,
and at assembly time it takes the **target outline shape** — the sections and
paragraph slots a specific paper defines. Neither input changes what a
citation or a theme *is*; both change how existing citations and themes are
*rendered and arranged*.

## 5. The behaviors

Each behavior below is a bounded step, described as a candidate domain event in
the Tiferet sense — a unit with a clear input and output, dependencies
supplied by injection, and an `execute(**kwargs)` entry point
(`tiferet/events/settings.py`). Capture, cite, theme link/retire/synthesize,
render, source-document attach, abstract, outline, and paper already exist on
`v1.x-proto`. Naming those steps here is what makes Section 10 concrete.

### 5.1 Capturing a source

*Register a work being read, with its bibliographic record.*

Would be modeled as a domain event (candidate name: `AddSource`) constructing a
`Source` domain object and its mutable `Aggregate` counterpart, following
Tiferet's split between read-only domain objects and the aggregates that
mutate them (`tiferet/domain/settings.py`, `tiferet/mappers/settings.py`).
Author names are copied onto that aggregate one at a time; they are not
constructed as independent objects at the event boundary. `AddSource` does not
require a file; a source may be captured as bibliography only, with an optional
researcher overview note about the work as a whole.

**Variable** with respect to the source-medium axis: the expected bibliographic
fields and the locator convention differ by medium. **Agnostic** otherwise: a
source is a source regardless of what will later be cited from it.

### 5.2 Attaching and retrieving a source document

*Hold the work with the source, under a stable download name, and give it
back on demand.*

Candidate events: `AttachSourceDocument` and `GetSourceDocument`.
`AttachSourceDocument` takes an existing `source_id`, a path to the file being
uploaded, and an optional `document_name`. If `document_name` is omitted, the
Source derives the default from its bibliographic record. The name is stored
on the Source (`document_name`); the bytes are stored by infrastructure as an
HDF5 array under the same source group (`tiferet_h5` `create_array` /
`get_array`). Ordinary `get` / `list` stay metadata-only. `GetSourceDocument`
returns the bytes and the document name so a download is written under the API
name, not the original upload name.

Compare-against-document is the same retrieve path used by an agent: resolve
one or two sources to their bodies (and, where a locator is given, ask
infrastructure to address into that body). The domain decides *which* source
and *which* locator; it does not implement PDF or presentation libraries.

**Agnostic** in mechanism: every medium attaches, names, and retrieves the
same way. **Variable** only in the download extension and in how a locator
maps into the attached file — both follow the source-medium axis already
established at capture.

### 5.3 Citing a passage

*Pull an excerpt from a source, at a precise locator, with enough context to
stand alone.*

Candidate event: `AddCitation`. A default citation always refers to exactly one
source and carries one locator, excerpt text, an optional surrounding-context
note, and an optional citation title — a researcher-authored label for that
specific excerpt, never the source's bibliographic title. A `type=link`
citation stores `project_id:citation_id` in excerpt; origin excerpt, locator,
and Source are resolved live at read, render, and synthesis. Local title,
context_note, and theme Linkages stay on the link row. `UpdateCitation` may
replace or explicitly clear that title independently of the excerpt, locator, or
context note; it must not turn a default citation into a link or retarget a
pointer. Evidence text is retained up to its declared 10,000,000-byte UTF-8
capacity; an over-capacity value is rejected visibly rather than truncated.
Copy/move of a link transfers the link row only, not the origin citation or
source.

Candidate events `DeactivateCitation` and `ActivateCitation` give a citation
the same kind of lifecycle a linkage already has. `DeactivateCitation` marks
the citation inactive and stamps `updated_at`. `ActivateCitation` restores
it. Both are idempotent. Neither deletes a row. Deactivation is the
mechanism by which a researcher withdraws a passage from the live reading
set without destroying evidence. Default `citation.list` therefore returns
**active** citations only (`include_inactive` lists the rest, each still
marked `is_active`); workspace search skips inactive citations the same way;
theme synthesis (5.5) and theme show skip inactive citations even when a
linkage to them is still active. Linkages are not auto-retired when a
citation is deactivated. Linking still verifies that the citation exists; it
does not currently refuse an inactive citation.

**Agnostic**: the shape of a citation — source reference, locator, excerpt,
optional context note, optional title, and active/inactive state — is uniform
no matter the source medium.
**Variable** only in that the locator's internal shape and rendered label (a
page range, a slide range, eventually something else) trace back to the
source-medium axis established when the source was captured.

### 5.4 Linking, retiring, and reinstating a citation–theme linkage

*Attach a citation to one or more themes, establishing a durable evidence
relationship — and retire that relationship when the evidence is displaced.*

Candidate event: `LinkCitationToTheme`. Linking is a pure structural operation:
it verifies the citation and theme exist, creates a unique `Linkage` row, and
increments the theme aggregate's `linkage_count`. By default, linking is
non-destructive and zero-cost with respect to text generation: it does not
overwrite an existing human-crafted thesis summary. When immediate synthesis
is desired, an opt-in flag (`--include-synthesis`) can trigger the synthesis
pipeline as part of the link event.

Candidate events `RetireLinkage` and `ReinstateLinkage` give that relationship
a lifecycle. `RetireLinkage` verifies the theme, the citation, and the linkage
between them, then stamps a retirement time and an optional reason through the
aggregate. `ReinstateLinkage` clears it. Both are idempotent. Neither deletes a
row.

Retirement is the mechanism by which a researcher controls what synthesis reads
without destroying evidence. `linkage_count` therefore counts **active**
linkages, with retired ones counted separately; synthesis (5.5) loads the active
set only; and the default evidence view lists active linkages, with retired ones
available on request. The knowledge base is organized around an argument that
evolves, so a theme's evidence set must be able to turn over as better-grounded
sources arrive — but the turnover itself is part of the record.

The same linkage may carry a **relevancy weight**. `SetLinkageRelevancyWeight`
and `ClearLinkageRelevancyWeight` write or clear that judgment on an existing
pair. They do not create a linkage, retire it, or touch the theme description.
A missing pair is `LINKAGE_NOT_FOUND`. A value outside 1–100, including `0` and
`True`, is `RELEVANCY_WEIGHT_OUT_OF_RANGE`. An unchanged set or clear writes
nothing. `theme show` prints the weight beside each active linkage, and beside
retired linkages when they are requested. Absent prints as null, never `0`.
Order stays linkage order. `theme list` does not roll the weight up. Retire and
reinstate keep it. The immediate next step, not yet modeled, is a base-score
filter that can read this field without a schema change.

This mirrors `RemoveOutlineSlotTheme` (5.8), which already treats a structural
join as revisable. The difference is that arrangement can simply drop a theme,
whereas evidence carries provenance and must be retired rather than removed.

**Fully agnostic** with respect to both axes: linking, retiring,
reinstating, and recording a relevancy weight are identical no matter what
medium the citation's source came from or what style the eventual paper will
use.

### 5.5 Synthesizing and updating a theme

*Generate, revise, or manually curate a theme's synthesized description.*

Candidate events: `SynthesizeTheme` (or `ResynthesizeTheme`) and `UpdateTheme`.
- `SynthesizeTheme` loads the citations currently linked to the theme through
  **active** linkages, keeps only those citations that are themselves
  **active**, invokes the injected
  `ThemeSynthesisService.synthesize(theme, citations)`, and updates the theme
  aggregate's `synthesized_description`.
- `UpdateTheme` provides direct editorial control, updating the theme's name or
  manually written narrative synthesis via `set_attribute()`.

Decoupling synthesis from linking ensures batch ingestion is efficient, human
prose is first-class, and automated synthesis can be re-run on demand whenever
a new synthesis model or algorithm lands. Synthesis does not read relevancy
weight. Setting or clearing a weight must not call the synthesizer. The naive
collage stays newest-linkage-first over active linkages whose citations are
still active.

**Fully agnostic**: synthesis reads already-captured citations and produces
text independent of source medium or output citation style.

### 5.6 Composing and synthesizing an abstract

*Name an argument-level brief, include themes in it, and write or generate
its body.*

Candidate events: `AddAbstract`, `UpdateAbstract`, `LinkThemeToAbstract`,
`SynthesizeAbstract`, `GetAbstract` / `ListAbstracts`.

- `AddAbstract` creates an abstract with a name and an empty (or supplied)
  body. Themes are not required at creation.
- `LinkThemeToAbstract` is structural and unidirectional (abstract → theme):
  verify both exist, create a unique `AbstractTheme` row, increment a
  denormalized theme count on the abstract. By default it does not rewrite
  the body. An opt-in flag may trigger synthesis the same way theme-link
  does.
- `UpdateAbstract` writes name and/or body via the aggregate — editorial
  first-class, no themes required.
- `SynthesizeAbstract` loads **all** themes currently joined to the abstract
  and calls an injected `AbstractSynthesisService.synthesize(abstract,
  themes)`. That service is a sibling of `ThemeSynthesisService`, not the
  same object and not the same prompt. Swapping an agent, a naive
  concatenator, or a later LLM is a `di.yml` change.

An abstract is not assembled into an outline by this step. Assembly (5.8)
arranges named slots; opening a paper (5.9) is a later act.

**Fully agnostic** with respect to both axes: composing an abstract does not
depend on source medium or citation style. It reads theme descriptions, not
raw files or rendered references.

### 5.7 Rendering a citation in a style

*Format a source's bibliographic record and a citation's locator into a
specific citation style's in-text and reference-list form.*

Candidate event: `RenderCitation`, taking a citation and a style selection and
producing a formatted reference and an in-text citation.

**This is the step whose behavior is entirely defined by one axis.** The
rendering mechanism — take a bibliographic record and a locator, produce two
strings — is the same for every style. What differs, per style, is the
rulebook: field order, punctuation, abbreviation conventions, and how the
in-text form is shaped. Name parsing and locator display live on SourceAuthor,
Source, and Citation (`app/domain/source.py`, `app/domain/citation.py`); the
render event only resolves those objects and applies the rulebook templates.
For the existing APA surface, page ranges continue to render as page locators,
while a presentation's `slide_range` renders as `Slide 9` or `Slides 9-11`.
Generic template substitution may stay beside that event until a second
subdomain needs the same helper. This is the same "one mechanism, many
rulebooks" pattern the Tiferet Dialect Compiler uses for component types
(`docs/compiler/core-domain-distillation.md` in `tiferet-takwin`, Section 5.4)
— here the rulebook varies by citation style instead of by component type.

### 5.8 Assembling an outline

*Arrange named slots, then include optional themes in those slots. Do not
draft prose.*

Candidate events: `AssembleOutline`, `AddOutlineSlot`,
`AddOutlineSlotTheme`, `RemoveOutlineSlotTheme`, `GetOutline` /
`ShowOutline` / `ListOutlines`.

- `AssembleOutline` names a new empty Outline. Re-running assemble always
  creates a **new** Outline.
- `AddOutlineSlot` appends a named grouping via `OutlineAggregate.add_slot`.
  A title is required; themes are optional at create. Every supplied theme is
  verified first; any miss writes nothing. A missing outline is
  `OUTLINE_NOT_FOUND`.
- `AddOutlineSlotTheme` / `RemoveOutlineSlotTheme` adjust themes on an
  existing slot. Both require `has_slot`; a missing slot is
  `OUTLINE_SLOT_NOT_FOUND`. Re-adding a theme already on that slot, or
  removing a theme that is not there, is idempotent.

Output is an **Outline** — named slots that may include themes and can
preview rendered citations. These events do **not** create a Paper and do
**not** write section content. An LLM may propose an order as a caller; the
domain only stores the slots that were placed. Nested slots are not in this
pass.

**Agnostic** in mechanism: arranging named slots does not depend on source
medium. Preview rendering, if offered, uses Section 5.7.

### 5.9 Opening a paper and drafting sections

*Turn an outline into a Paper, then add content and context to each section.*

Candidate events: `OpenPaperFromOutline`, `UpdatePaperSection`,
`SetPaperAbstract`, `AddPaperCitation`.

- `OpenPaperFromOutline` creates a **Paper** aggregate. Each outline slot
  becomes a **Paper Section** with the slot's themes already joined, empty
  content, and empty context. The outline is not deleted — it is origin
  history — and it is not itself a section. After this event the paper is
  the working copy. Drafting a section does **not** write back to the
  outline; changing the outline does **not** mutate an already-opened paper.
- `UpdatePaperSection` writes content and/or the context note (why this
  section exists / why it was drafted this way). Content may be human or
  agent-produced. The domain stores both; it does not own voice.
- `SetPaperAbstract` sets the Paper-owned brief, optionally copied from a KB
  Abstract.
- `AddPaperCitation` records that a KB citation is used in this manuscript.

Children are created through `PaperAggregate` (`add_section`, `set_abstract`,
`add_citation`), same lifecycle rule as `add_author`. Persistence may map a
Paper onto a generic knowledge-base document type — that mapping is
infrastructure and must not appear in the ubiquitous language.

A later **research content** domain may feed results sections that have no
citations. Do not invent that noun here. **Publication** (venue, DOI) is a
later event; when a paper is published, that appearance can become a Source.

**Agnostic** in mechanism. Style selection affects how Paper Citations render,
not what a section *is*.

### 5.10 Saving and uploading a backup

*Snapshot a project's HDF5 store locally, then optionally upload that
snapshot to the monday Store Backups board.*

Events: `SaveBackup`, `UploadBackup`, beside the existing `ListBackups` /
`GetBackup` catalog reads.

- `SaveBackup` looks up the catalog Project, copies `h5_file` to
  `.backup/{stem}.{sequence}.h5` with the next unused sequence, never
  overwrites, and writes `backup_version` and `last_backup_at` on the
  catalog row. Sequence considers local files, the catalog pointer, and —
  when `MONDAY_API_KEY` is set — Sequence values already on the board.
- `UploadBackup` uses a supplied local path or saves first, then creates a
  monday item named `{stem}.{sequence}.h5`, writes Project store / Series /
  Path / Sequence / State=`Current`, uploads the HDF5 file to Database, and
  marks earlier Current rows for that project `Superseded`. Upload requires
  `MONDAY_API_KEY`. The monday backup repository lists board items and
  uploads the HDF5 file through tiferet-monday, then writes catalog
  columns and marks earlier Current rows Superseded.

List and show stay catalog reads. Board id is never a caller argument.
Restore, verify, and prune are not this step.

**Fully agnostic** with respect to source medium and citation style: a
backup copies the store bytes; it does not interpret them.

## 6. How the behaviors compose

Feature workflows are declared as ordered steps rather than hard-coded call
order (`app/assets/feature.yml`). The intended composition is:

- **capture-source** — register a source and its bibliographic record.
- **attach-source-document** — optionally hold the work with the source under
  a document name (may happen at capture or later).
- **cite-passage** — pull a citation from an already-captured source.
- **deactivate-citation** — withdraw a citation from default discovery, or
  activate it again; excludes the evidence from list, search, and theme
  synthesis without deleting it or retiring its linkages.
- **link-citation** — connect a citation to one or more themes (pure structural linkage).
- **retire-linkage** — mark a citation's linkage to a theme as displaced, or
  reinstate it; excludes the evidence from synthesis without deleting it.
- **weight-linkage** — record or clear a relevancy weight on an existing
  linkage. Does not synthesize, and synthesis does not read the weight.
- **synthesize-theme** — synthesize or curate a theme's description across its full active linkage set (on demand or manual).
- **compose-abstract** — name an argument brief and join themes into it
  (structural); write or synthesize the body on demand.
- **render-citation** — format a citation in a requested style, for reuse
  wherever that citation appears.
- **assemble-outline** — name an outline, add named slots, and add or remove
  themes on those slots (no prose, no synthesizer).
- **open-paper** — create a Paper from an outline; draft each section's
  content and context.
- **save-backup** — copy a project's HDF5 store into the local `.backup`
  series.
- **upload-backup** — upload a local snapshot to the monday Store Backups
  board (saving first when needed).

Capture, attach, cite, and citation deactivate/activate form the "reading
loop." Theme link/retire/synthesize is the idea loop — the one loop that is
expected to turn over as the argument matures. Abstract compose/synthesize is
the argument loop. Outline is arrangement. Paper is the drafting loop.

```mermaid
flowchart LR
  SRC([Add source]) --> ATT["Attach document<br/>optional named body"]
  SRC --> CITE["Cite a passage<br/>excerpt + locator"]
  ATT --> CITE
  CITE --> LINK["Link to theme(s)<br/>structural association"]
  LINK --> THEME[("Theme<br/>active linkage set")]
  THEME --> RET["Retire / reinstate linkage<br/>displaced, not deleted"]
  RET --> THEME
  THEME --> SYNTH["Synthesize theme<br/>curated or on-demand"]
  SYNTH --> THEME
  THEME --> ABS["Compose abstract<br/>unidirectional theme join"]
  ABS --> ABSYN["Synthesize abstract<br/>curated or on-demand"]
  ABSYN --> ABS
  THEME --> ASM["Assemble outline<br/>named slots + themes"]
  CITE --> REND["Render citation<br/>in paper's style"]
  REND --> ASM
  ASM --> OUT([Outline])
  OUT --> PAP["Open paper<br/>sections from slots"]
  PAP --> DRAFT["Draft section<br/>content + context"]
```

## 7. Relationships / cross-boundary rules

A source has many citations; a citation belongs to exactly one source but may
hold linkages to many themes; a theme is defined by the full set of citations
currently linked to it. None of these relationships are optional metadata —
each is load-bearing for a specific later behavior:

- **Source → SourceAuthor** is what makes a source citable without inventing
  an Author entity: the names used in rendering are copies on the Source, not
  references to people. The copy is created by `add_author`; the transfer
  object may rehydrate the same value object from storage.
- **Source → Source document** is what makes reopen, download, and agent
  comparison possible: the body lives with the source, addressed by the
  document name on that source. A citation never stores the file.
- **Source → Overview note** keeps a researcher's document-level judgment with
  the work it describes. It neither substitutes for a passage's Citation
  context note nor becomes an Abstract or a second classification system.
- **Citation → Source** is what makes rendering (5.7) possible at all: a
  default citation carries only a locator, not a bibliographic record, so
  rendering always resolves through the source it names. A `type=link`
  citation follows `project_id:citation_id` to the origin default citation and
  that origin's Source; missing origin fails visibly and must not treat the
  pointer string as a quotation.
- **Citation lifecycle** (5.3) is what keeps the reading loop from becoming
  an inventory: deactivating a citation withdraws it from default list,
  search, and theme evidence, without deleting the row and without retiring
  the linkages that still name it. Show by id remains the provenance path
  back to a deactivated passage.
- **Citation → Theme** (via linkage) is what makes theme synthesis (5.5)
  possible: a theme's description is a function of *all* its active linkages
  whose citations are still active, not the newest one, so revising a theme
  requires reading that full set. That function does not read relevancy
  weight. The weight lives on the linkage so one citation can be judged
  separately for each theme. Retirement (5.4) is what lets a mapping turn
  over as the argument matures, without breaking the provenance path back to
  displaced evidence. Deactivation (5.3) is the parallel act on the evidence
  unit itself.
  A later base-score filter can read the weight from the linkage row without a
  theme rollup. That filter is not modeled yet.
- **Abstract → Theme** (via AbstractTheme) is what makes abstract synthesis
  (5.6) possible: the brief is a function of the joined themes' current
  descriptions, not of citations directly and not of a blob of ids on the
  abstract. The join is unidirectional; a theme may appear in many abstracts.
- **Theme → Outline** (via named `OutlineSlot` / `AddOutlineSlotTheme`) is
  arrangement only: a slot is a titled grouping that may include themes so a
  later Paper Section can be born with that membership. The slot and its
  theme joins are owned by the outline, not a second CRUD vertical.
- **Paper → Outline** is optional origin (`outline_id`), not a bidirectional
  sync. After open they are isomorphic only at that instant.
- **Paper → Paper Section / Paper Abstract / Paper Citation** is ownership:
  children have no life-cycle off the Paper aggregate.
- **Paper Section → Theme** (via join) is what makes a drafted section
  traceable: content + context walk back through themes to citations and
  sources. A section may have zero citations.
- **Paper Abstract** may copy a KB Abstract; it does not replace it.

This is why opening a paper (5.9) cannot be "the outline, plus prose in the
same row." Arrangement and manuscript are different acts. Judging a section
correctly requires the theme list and the context note, not only the drafted
text — the same shape of requirement the Tiferet Dialect Compiler names for
relationship checking (`docs/compiler/core-domain-distillation.md` in
`tiferet-takwin`, Section 7).

## 8. The agnostic core and the variable edge

Stated plainly, so that implementation work can be scoped against it:

**Agnostic — build once, never per axis:**
- Recording and preserving a citation's excerpt, optional surrounding-context
  note, locator reference, and optional researcher-authored title.
- Deactivating and activating a citation (state, not deletion; default list
  and search hide inactive rows; show by id still returns them).
- Recording and preserving an optional Source overview note about the work as a
  whole.
- Attaching, naming, and retrieving a source document (one optional body per
  source).
- Forming a linkage between a citation and a theme, retiring or
  reinstating that linkage, and recording or clearing its relevancy weight.
  Synthesis does not read the weight.
- Forming a unidirectional AbstractTheme join.
- The mechanism of theme synthesis and of abstract synthesis (each a
  description given a related set). The *services* stay separate.
- Assembling named slots into an outline (title plus optional themes; add or
  remove themes on an existing slot; not a synthesis service).
- Opening a Paper from an outline and drafting section content + context.
- Provenance from paper section (or outline slot) back through themes to source.

**Variable — one definition per axis:**
- **Per source medium:** the expected bibliographic fields, the shape of a
  locator, its rendered label, the download-name extension, and how a locator
  maps into an attached file.
- **Per citation style:** the rulebook a bibliographic record and locator are
  rendered through to produce an in-text citation and a reference-list entry.

**Anticipated entanglement — risks to design against, not yet incurred:**
Because no code exists, there is no line-referenced inventory to give here.
The honest equivalent, for a forward-looking distillation, is to name where
entanglement is *likely* to appear if the two axes are not deliberately
separated from day one:

- Treating "PDF" as the only source medium in the citation's locator shape,
  rather than letting locator shape vary by source medium from the start,
  would silently couple citation recording to one medium.
- Treating a presentation as a collection of every slide, rather than a Source
  from which a researcher selectively captures citations, would turn a reading
  workflow into a bulk-ingest inventory and bypass the judgment the domain
  exists to preserve.
- Treating a Source overview note as Citation context or an Abstract would
  collapse document-level context, passage-level context, and an argument-level
  synthesis into one ambiguous text field.
- Treating a SourceAuthor as an Author — giving the copied name an identity,
  a publisher id, or a life-cycle of its own — would pull author management
  into a domain that only needs enough name to cite a work. Constructing a
  SourceAuthor outside the source aggregate is the same entanglement: the
  value object would appear to exist on its own.
- Putting name parsing or locator display on a render event, rather than on
  SourceAuthor / Source / Citation, would hide domain behavior in the wrong
  layer and make a second style look like new Python instead of new rulebook
  data.
- Hard-coding one citation style's punctuation or field order into the
  bibliographic record itself, rather than keeping the record style-neutral
  and rendering per style on demand, would make adding a second style a
  rewrite instead of an addition.
- Letting assembly read a theme's synthesized description without also
  resolving live citation renderings would let an outline drift out of sync
  with its own citation style if that selection changes after themes are
  already assembled.
- Making "has a file" a second Source type, or putting PDF libraries inside
  attach/retrieve events, would couple the reading loop to one medium and one
  parser.
- Putting raw bytes on the Source domain object, or loading them on ordinary
  `get` / `list`, would make every bibliographic read pay for the file.
- Treating a source document, an Outline, or a Paper as a user-facing
  `tiferet-kb` Document would put infrastructure in the ubiquitous language.
- Treating Outline as Paper (or assembling prose into the outline) would
  collapse arrangement and drafting.
- Routing outline order through a synthesis service (or requiring an LLM to
  assemble) would hide a user arrangement act behind a prompt and make a
  later reorder look like re-generation.
- Keeping an opened Paper and its origin Outline in live sync would force
  two isomorphic structures to stay twins; they are not. Open is a fork.
- Creating Paper Section / Paper Abstract / Paper Citation outside the Paper
  aggregate would break the same lifecycle rule as a standalone SourceAuthor.
- Treating an Abstract as a Theme of themes, or routing both through one
  `ThemeSynthesisService` / one prompt, would collapse two jobs into one
  implementation and make a later abstract LLM a branch instead of a swap.
- Using "abstract" for a source's printed summary would collide with this
  argument-level noun.
- Adding tags beside themes would introduce a second, weaker classification
  the vision already rejected.
- Hard-deleting a linkage instead of retiring it would erase the fact that a
  source was once load-bearing for a theme, breaking provenance for exactly
  the citations whose displacement is most worth knowing about.
- Hard-deleting a citation instead of deactivating it would erase the passage
  itself, breaking the same provenance path and making a later restore look
  like a new capture.
- Collapsing citation deactivation and linkage retirement into one act would
  make the record unable to distinguish "this passage is no longer in the
  live reading set" from "this passage was displaced on this one theme."
- Auto-retiring a citation's linkages when the citation is deactivated would
  rewrite mapping history as a side effect of withdrawing the evidence unit.
- Treating retirement as a correction — collapsing "this evidence was
  displaced" and "this linkage was a mistake" into one act — would make the
  record unable to distinguish an argument that matured from one that was
  wrong.
- Making retirement a one-way door would push researchers toward re-linking as
  a workaround, which would restate a revised judgment as a brand-new one and
  lose the history the retirement was meant to keep.
- Treating the citation title as a second bibliographic title, or feeding it
  into citation-style rendering, would blur a researcher's evidence label into
  the source-owned metadata that rendering must read exclusively from
  `Source.title`.
- Treating evidence text as short metadata, or allowing a storage boundary to
  silently truncate it, would turn a citation into an inaccurate record while
  leaving no domain-visible signal that its evidence has been lost.
- Treating a `type=link` pointer as passage text, or copying origin excerpt and
  Source onto the link row, would freeze a second excerpt (that is RFP-16 copy)
  instead of keeping a live reference.
- Overloading citation–theme Linkage as this cross-project pointer would collapse
  two different nouns: Linkage attaches evidence to a theme; Citation.type=link
  points at another citation.
- Putting relevancy weight on Citation or Theme, or calculating it, would
  collapse a per-mapping judgment into one score. Feeding the weight into
  synthesis, or synthesizing because a weight was set, would rewrite narrative
  from a number. Treating absent as `0` or a low score, or retiring, hiding, or
  filtering because a weight is low, would run a base-score filter before that
  rule exists.

Naming these now is what the first implementation slice (Section 10) should
be built to avoid.

## 9. Boundaries

**Inside the domain:** capturing sources and their bibliographic records
(including SourceAuthor names copied from the work), recording an optional
source-wide overview note, attaching and naming a source document, retrieving
that named body, recording citations with their locators and optional titles,
deactivating and activating a citation without deleting it,
forming and refining linkages between citations and themes
(including retiring a displaced linkage, reinstating it, and recording an
optional relevancy weight on that mapping),
composing an abstract from a selection of themes, rendering citations in a
requested style, assembling an outline of named slots, and opening a Paper
whose sections hold drafted content, context, and theme membership, and
saving or uploading a project-store backup as a catalog snapshot of that
HDF5 file.

**Outside the domain:**
- Extracting text from a PDF, transcribing a book, parsing a presentation deck,
  or running OCR — supplied by infrastructure utilities the domain depends on
  (in Tiferet terms, a `FileService`-style component,
  `tiferet/interfaces/settings.py`), not authored by it.
- Inventing the paper's voice — the domain stores section content and a
  context note; it does not own narrative phrasing. Publication (venue, DOI)
  is a later event.
- Deciding *which* citation style a given paper requires — that is supplied to
  the domain as a selection, the same way a target outline shape is supplied,
  not decided by it.
- Managing Authors as people — identity, affiliation, name authority, merging
  two SourceAuthors into one person. A SourceAuthor is a copied name, not a
  person.
- Generic knowledge-base document/section types, HDF5 array I/O, and the
  shared store — infrastructure. A Paper may persist *through* those types;
  they are not ubiquitous-language nouns.
- monday.com transport, API keys, and multipart file upload — infrastructure
  the backup repository depends on. The domain names Backup, save, and
  upload; it does not own GraphQL or board ids.

## 10. Where this leads

This section names the domain gaps that remain against the vision. Each is a
candidate for its own RFP.

1. **Domain objects for the four core nouns.** No known gaps.
2. **The reading-loop events.** No known gaps. Citation deactivate/activate
   is modeled; linkages are not auto-retired when a citation is deactivated.
3. **Citation style as a declared rulebook.** No known gaps.
4. **One citation style as proof.** No known gaps.
5. **Source document attachment and retrieve.** No known gaps.
6. **Abstract composition.** No known gaps.
7. **Outline assembly.** Nested / hierarchical slots are not yet modeled.
8. **Paper.** Publication (venue, date, DOI) is not yet modeled.
9. **Linkage retirement.** **Not yet modeled:** hard deletion of a linkage,
   typed supersession (recording that citation X displaced citation Y), and
   retirement of an `AbstractTheme` join.
10. **Citation title.** **Not yet modeled:** bulk labeling of legacy
    citations, title-based search or filtering, and any second
    evidence-classification system beyond this single free-text label.
11. **Citation text capacity.** **Not yet modeled:** recovery of text already
    truncated under the old 4,000-byte limit.
12. **Presentation sources and overview notes.** **Not yet modeled:** a
    `Presentation` aggregate, slide inventory, deck parsing, or automatic
    slide extraction.
13. **Source URL and web medium.** **Not yet modeled:** multiple URLs or
    editions per source, and a dedicated `religious_text` medium with
    stronger canonical locator semantics.
14. **Base-score filter.** **Not yet modeled**, and the immediate next step:
    a rule that filters out citation links below a chosen relevancy score.
    The weight already lives on the linkage. Synthesis does not read it.
    Absent is unjudged, not a low score, so the filter can leave unweighted
    linkages in place without a schema change. Automatic retirement when one
    mapping is outweighed is also not modeled.

Together, closing these gaps is the difference between a set of ideas about
how a literature review knowledge base should work and the knowledge base the
vision statement describes.
