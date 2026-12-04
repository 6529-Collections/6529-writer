# An opening that describes the page

> Rule `opening` · strict · all voices but interface

The first paragraph after the title is where a reader decides whether to keep reading. An opening that describes the page ("This page explains..."), restates the title as a fragment ("Why the registry is built the way it is."), asks a question, or is mostly links to other pages spends that moment on nothing. Open on a fact about the subject: what it does, what it guarantees, or what the reader can do with it.

Ask: What is the first fact about the subject that this reader needs?

| | Example |
| --- | --- |
| Flag | "Why `ProvenanceRegistry` is built the way it is. The specification says what the contract does; this page gives the reasons for the choices a reviewer is most likely to question." |
| Better | "Each institution deploys its own `ProvenanceRegistry`, with no proxy and no upgrade path. The code you verify on a block explorer is the code that runs." |
| Keep | "You publish a release from the Safe. The steps below assume the registry is deployed." A later sentence may point ahead. |
| Keep | "*WHO WE ARE* is a group portrait of the NFT world of 2021." An italic title followed by "is", "are", "was", "were", "has", "have" or "had" is the sentence's subject. |

The Flag and Better rows are the design page of 6529 Provenance before and after its rewrite.

The checker matches, in the first paragraph after the H1:

- "this page", "this document", "below", "the following" or "here you";
- a first sentence that starts with Why, How, What, Which or Who, or ends with a question mark;
- a first sentence of six content words or fewer that repeats the title;
- two or more links to other pages or sections whose text is 40% or more of the paragraph's words. One link alone does not count: the fault is an opening that lists other pages, and one link is not a list.
