# Interface strings in the wrong shape

> Rule `string-shape` · judge only · interface and curatorial

Each kind of string has a shape. A browser title is the item's name and the site's. A meta description is one or two sentences of 110 to 160 characters written for that page. An H1 is the thing's name. A status is one of a fixed set of words, never a sentence.

Alt text depends on what the image is for, as the [interface voice](../voices/interface.md#alt-text-titles-and-descriptions) sets out:

- An artwork or a photograph: what a sighted visitor sees, in up to about 250 characters, starting with the kind of image. W3C's guidance on informative images: the text alternative conveys the meaning or content the image displays.
- An image that is the only content of a link or a button: the action it takes, in the words the control would use.
- An image beside visible text in the same link or button, or one that only decorates: empty alt text (`alt=""`), so a screen reader does not read it.

Ask: Is this the shape this kind of string takes, and does it say the one thing it is for?

| | Example |
| --- | --- |
| Flag | "Art, research, and collection records from the 6529 Network Museum. | 6529.io" |
| Better | "Casey Reas, Vera Molnár and Magnum photographers in the collection of the 6529 Network Museum, held on Ethereum since 2026." |

The Flag and Better rows are from the Museum's language rubric. W3C WAI, [Informative images](https://www.w3.org/WAI/tutorials/images/informative/), read on 29 November 2026.
