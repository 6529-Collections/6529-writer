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

The checker matches: "oops", "something went wrong", "an error occurred", "unknown error", "unexpected error", "please try again later", "invalid input"; and the messages the GOV.UK Design System and Google's error-message guidance give as ones to replace: "this field is required", "fill in the field", "answer the question", "select an option", "must have an entry", a message that is only "Invalid postal code." or the like, "permission denied", "unspecified error", an error code such as "0x0000000643", "technical difficulties", a message that opens with "Bad directory" and "time-out period exceeded". A match followed by a colon and a detail, or by a sentence of four words or more, passes, read as the cause or the next step ("Permission denied. Only users in the editors group have access."). The checker counts the words; it cannot tell whether the sentence names a cause, so a person reads it. "Please try again" is not taken as a next step.
