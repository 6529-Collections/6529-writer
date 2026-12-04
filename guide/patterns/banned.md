# Banned words

> Rule `banned` · strict · all voices

Some words carry no information in any 6529 text and mark a draft that nobody edited. Among them are "delve", "leverage", "seamless", "robust", "tapestry of", "testament to", "journey", "production-ready" and "trustless", and phrases such as "it's worth noting" and "in today's". A reader who meets one stops trusting the facts around it. The full list is in [the core guide](../core.md#banned-and-flagged-words).

Ask: What is the plain word, or the number, that this word stands in for?

| | Example |
| --- | --- |
| Flag | "Utilize `setPublisher` in order to leverage a dedicated release key." |
| Better | "Use `setPublisher` to authorize a key that publishes releases." |
| Keep | A cited title that contains the word, in quotes or italics: "Why Does ChatGPT 'Delve' So Much?" |
| Keep | "She prints on textile that can be stretched or hung as a tapestry." |
| Keep | "He cut seamless paper into human forms": seamless paper is a photographer's backdrop. |

The Flag and Better rows are from the 6529 Provenance writing guide.

The checker matches: Every word and phrase in the banned list, in any case. Text in double quotes, code, link targets and, in the curatorial and editorial voices, italic titles are skipped. In those two voices "journey" and "tapestry of" are left to `cliche`, because a photographer's journey through China is a journey, and a tapestry of the Last Supper on a wall is a tapestry. "Seamless" before "paper", "backdrop", "background", "roll" or "sweep" names a photographer's backdrop and passes.
