# Paragraphs that end by pointing elsewhere

> Rule `pointer-ending` · strict · all voices but interface

A paragraph that ends "SECURITY.md lists every limit." sends the reader away just as the paragraph should land. Once is a link; paragraph after paragraph in one section is a tell. Give the fact here, or one link where the reader needs it.

Ask: What fact would end the paragraph if the link were not there?

| | Example |
| --- | --- |
| Flag | The owner signs releases. [SECURITY.md](SECURITY.md) lists every limit. / A key publishes versions. Read [publishing.md](publishing.md) before you sign. |
| Better | "A stolen publisher key can publish until the owner revokes it; every version it published stays attributed to it." |
| Keep | "A paragraph that is only the pointer: a link line." |

The Flag row is from the checker's tests in 6529 Provenance.

The checker matches two or more paragraphs in one section whose last sentence points elsewhere. That sentence starts "Read", "See" or "Go to" before a link, or names a link and then "lists", "gives", "explains" or "covers".
