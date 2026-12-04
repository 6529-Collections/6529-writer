# Talk about how the work was done

> Rule `process` · strict · all voices

Review rounds, scores, who decided, how many tests pass and which agent built what are the history of the work, not facts about the thing. They go in the changelog or the pull request. On a page they push the subject aside and ask the reader to trust a process they cannot see.

Ask: What does the reader learn about the subject from this sentence?

| | Example |
| --- | --- |
| Flag | "After two review rounds, the profile settled on nine families." |
| Better | "The profile defines nine record-type families. Each family's schema adds its kinds and the shape of `body`." |
| Keep | "The owner deletes a version", where the owner is a role in the contract. |
| Keep | "The page signs a settle only on that decision's own nonce lane." In a technical or developer text, a lane, a coordinator, a judge or a milestone is process talk only when its sentence also names agents, reviews, branches, merges or a decision. |
| Keep | "Key hash: `0x787d` (500 gwei lane)." A Chainlink VRF key hash names a gas lane. |
| Keep | "A city road runs between bus platforms. In the middle of the lanes a person sits in a blue tub." A lane of a road, and "memory lane", are not a team's lanes, unless the lane's own sentence names a review, a merge or a decision. |

The Flag and Better rows are from the provenance writing guide.

The checker matches: Process words and phrases: "review rounds", "adversarial review", "the owner decided", "built by agents", "we verified", "312 tests pass", "scored 9 of 10", "worktree", "subagent". The single words "lane", "judge", "coordinator" and "milestone" count in the developer, solidity and technical voices only: on a Museum page a coordinator is usually a person. After "VRF" or "Chainlink" a coordinator is a contract, and passes. In the solidity voice it passes too ("The coordinator returned a zero request ID"), unless the text makes it a person. "Our coordinator" is a person, and so is a coordinator who "approved", "decided", "agreed", "reviewed", "signed off", "asked for", "wants" or "chose".
