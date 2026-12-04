# Require the 6529 Writer check across an organization

The 6529 Writer check is a workflow job that runs 6529 Writer's checker, `6529-writer check`, on the
lines a pull request changes. The job fails when a strict rule hits a changed line. An organization
ruleset can require a workflow on every pull request into the branches it targets. Once the ruleset
below is Active, which step 9 sets, a pull request into the default branch of a targeted repository
cannot merge while it adds a strict hit under that repository's config. That holds even before the
repository adds a workflow of its own. The `6529-Collections` organization has not created this
ruleset.

The workflow reads the config, `.6529-writer.json`, from the pull request's own checkout. A pull
request can therefore change the config it is checked under: relax a rule, narrow `include` or
freeze a folder. The change shows in the diff. A repository that wants a config change to need a
code owner's approval lists `.6529-writer.json` in its CODEOWNERS file and requires code-owner
review in its branch ruleset. Check that each targeted repository's protection does so before you
rely on the organization ruleset.

## Before you start

- Each targeted repository has a `.6529-writer.json`. Without one, the check reads every page in
  the technical voice, which is wrong for 6529 Network Museum labels and interface strings.
- The release you pin exists: the tag, and the commit it points to.
- The organization is on GitHub Enterprise Cloud. GitHub documents the rule this ruleset uses,
  "Require workflows to pass before merging", in
  [its documentation for GitHub Enterprise Cloud](https://docs.github.com/en/enterprise-cloud@latest/repositories/configuring-branches-and-merges-in-your-repository/managing-rulesets/available-rules-for-rulesets#require-workflows-to-pass-before-merging).
  [Its REST API reference](https://docs.github.com/en/rest/orgs/rules?apiVersion=2022-11-28#create-an-organization-repository-ruleset)
  says the Evaluate enforcement status, which step 4 uses, "is only available with GitHub
  Enterprise".
- You are an organization owner, or hold a custom organization role with the permission "Manage
  organization ref update rules and rulesets".

## Steps

1. Choose the release, and find the commit its tag points to, with the release's tag in place of
   `v0.10.2`:

   ```bash
   gh api repos/6529-Collections/6529-writer/commits/v0.10.2 --jq .sha
   ```

   6529 Writer's release tags are annotated, so each tag object has a SHA of its own. The
   `commits` endpoint resolves the tag to the commit it points to. Step 7 pins that commit, and
   the ruleset then runs `required-writing.yml` as that commit holds it.

   `required-writing.yml` calls 6529 Writer's composite action, `action.yml`, by its tag,
   `6529-Collections/6529-writer@v0.10.2`, so the action's code still depends on the tag. A
   ruleset on `6529-Collections/6529-writer` stops anyone from updating or deleting a tag whose
   name starts with `v`, and its bypass list is empty. A person who can edit that repository's
   rulesets can still change or remove that ruleset.

2. If you create the ruleset in the organization's settings, go on to step 3. If you create it
   [through the API](#create-the-ruleset-through-the-api), find the repository ID, which the
   command takes as `repository_id`:

   ```bash
   gh api repos/6529-Collections/6529-writer --jq .id
   ```

3. In the organization's settings, open Rules, then Rulesets, then New ruleset, then New branch
   ruleset. Name it "Writing: 6529 Writer required".

4. Set the enforcement to Evaluate. The ruleset then stops nothing, and its rule insights show
   which actions would have passed or failed if it were active.

5. Under Target repositories, add the repositories by name, or by a custom property such as
   `writing = 6529-writer`. Add only repositories that have their config.

6. Under Target branches, include the default branch.

7. Under Rules, turn on "Require workflows to pass before merging", add the workflow
   `.github/workflows/required-writing.yml` from `6529-Collections/6529-writer`, and give the
   commit from step 1.

8. Leave the bypass list empty, so administrators meet the rule too, and create the ruleset.
   Organization owners, and holders of the role named above, can still edit it, its bypass list
   included.

9. After a week in Evaluate, read the rule insights. When the ruleset would have stopped no pull
   request that was right to merge, set the enforcement to Active. When it would have stopped one,
   leave the enforcement at Evaluate, find the strict hit in that pull request's run of
   `Writing (required)`, and fix its cause in that repository:
   - When the text has the fault, fix the text.
   - When the config gives the page the wrong voice, or reads a page it was not meant to read,
     correct the config.
   - When the rule is wrong for that one line, add an
     [opt-out](../guide/core.md#where-the-rules-are-enforced) that gives the reason. A JSON string
     takes no opt-out, so give its field another voice, or relax the rule in the config.

   Then read the rule insights again after another week.

## Create the ruleset through the API

To create the same ruleset through the API, run this command in place of steps 3 to 8, then go on
with step 9. Check that `repository_id` holds the ID that step 2 prints. Put the commit from
step 1 in place of `COMMIT_FROM_STEP_1`, and the release's tag in place of `v0.10.2`. The two
repositories under `repository_name` are an example: list the ones that have their config.

```bash
gh api orgs/6529-Collections/rulesets --method POST --input - <<'EOF'
{
  "name": "Writing: 6529 Writer required",
  "target": "branch",
  "enforcement": "evaluate",
  "conditions": {
    "ref_name": { "include": ["~DEFAULT_BRANCH"], "exclude": [] },
    "repository_name": { "include": ["6529-provenance", "6529-provenance-app"], "exclude": [] }
  },
  "rules": [{
    "type": "workflows",
    "parameters": {
      "workflows": [{
        "path": ".github/workflows/required-writing.yml",
        "repository_id": 1477076503,
        "ref": "refs/tags/v0.10.2",
        "sha": "COMMIT_FROM_STEP_1"
      }]
    }
  }],
  "bypass_actors": []
}
EOF
```

## Check that the ruleset works

Once the enforcement is Active, open a pull request in a targeted repository that adds a strict
hit on a page the repository's config includes. The word "seamless" is one: the strict `banned`
rule reports it. The pull request's checks show a run of the `Writing (required)` workflow. Its
`writing` job fails, with an error titled `6529 Writer banned` on the added line, and GitHub does
not let the pull request merge. When the checks show no `Writing (required)` run, the ruleset does
not target that repository, or the pull request's base is not the default branch. Close the pull
request without merging it.

## Moving to a later release

Read the new release's changelog first. It names each rule that became strict, and such a rule
fails new pull requests that add its fault. Then find the new release's commit as in step 1, and
edit the ruleset's workflow to pin it.

## What the required workflow does

`.github/workflows/required-writing.yml` checks out the pull request with its full history and runs
6529 Writer's composite action, `action.yml` at the root of `6529-Collections/6529-writer`. It runs
the action in `changed` mode, with the targeted repository's own config. In `changed` mode the
action reports the hits that touch a line the pull request changed, including the lines on either
side of a deletion, as [ci.md](ci.md#changed-lines-only) explains. A strict hit fails the job, as it
does in the reusable workflow, `.github/workflows/writing.yml`, that a repository can call from a
workflow of its own. The required workflow skips `6529-Collections/6529-writer` itself, whose CI
runs the action from the pull request's checkout.
