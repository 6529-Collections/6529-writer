# Buttons that do not name the action

> Rule `vague-action` · flagged · interface and curatorial

"Learn more", "Explore", "Discover", "Dive in" and "Click here" make the reader guess where a link goes. A button names its destination or its action: "All works", "Casey Reas", "Read the essay", "Propose a correction".

Ask: Where does the link go, or what does the button do?

| | Example |
| --- | --- |
| Flag | "Explore the artist" |
| Better | "Casey Reas" |
| Keep | "Explore" as the name of a page the site really has. |

The Flag and Better rows are from the Museum's language rubric.

The checker matches a string that starts with "Learn more", "Explore", "Discover", "Dive in", "Read more", "See more", "View more", "Find out more", "Get started", "Click here" or "Check it out". It also matches "click here", "learn more", "dive in" or "find out more" anywhere in a string.

The checker cannot tell the name of a real page from a vague label, so it flags the Keep row too. The rule is flagged, so the hit does not fail a check: a person answers the question, and keeps "Explore" when the site has a page by that name. On a Markdown page, an [opt-out](opt-out.md) comment records the reason.
