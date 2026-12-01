# Errors that say nothing

> Rule `vague-error` · flagged · interface and developer

"Oops", "Something went wrong" and "An error occurred" leave the reader with no next step. GOV.UK's design system puts it plainly: explain what went wrong and how to fix it. Say what failed, what state was kept, and what the reader can do now.

Ask: What failed, and what can the reader do next?

| | Example |
| --- | --- |
| Flag | "Oops! Something went wrong." |
| Better | "The Safe did not receive the proposal. Nothing was signed. Try again, or check the Safe's queue." |
| Keep | "A string that is followed in the same view by the specific cause and the next step." |

GOV.UK Design System, [Error message](https://design-system.service.gov.uk/components/error-message/), read on 29 November 2026. The examples are illustrative.

The checker matches:

- "oops", "something went wrong", "an error occurred", "unknown error", "unexpected error", "please try again later" and "invalid input";
- the messages the GOV.UK Design System and Google's error-message guidance give as ones to replace: "this field is required", "fill in the field", "answer the question", "select an option" and "must have an entry";
- a message that is only "Invalid postal code." or the like, or that opens with "Bad directory";
- "permission denied", "unspecified error", "technical difficulties", "time-out period exceeded" and an error code such as "0x0000000643".

A match passes when what follows it names a detail, a cause or a next step:

- a colon and three words or more;
- an instruction after a colon or in the next sentence, in either case ("Permission denied: sign in.", "Permission denied. Use another account.");
- a next sentence of four words or more, read as the cause or the next step ("Permission denied. Only users in the editors group have access.").

The checker only counts the words, so a person reads whether the sentence names a cause: "Permission denied. Everything is still very mysterious." passes too. "Try again", with or without "please", is not taken as a next step.
