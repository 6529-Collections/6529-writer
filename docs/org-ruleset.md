# Requiring the check across the organization

An organization ruleset can require one workflow on every pull request in the repositories it
targets. A repository then cannot merge text that fails a strict rule under its own config, even
before it adds its own workflow.

The workflow reads the config, `.6529-writer.json`, from the pull request's own checkout. A pull
request can therefore change the config it is checked under: relax a rule, narrow `include` or
freeze a folder. The change shows in the diff. A repository that wants a config change to need an
owner's approval lists `.6529-writer.json` in its CODEOWNERS file and requires code-owner review
in its branch ruleset. Check that each targeted repository's protection does so before you rely on
the organization ruleset. Nothing here is applied yet: an organization owner takes these steps when the owner
decides 6529 Writer is ready.

## Before you start

- Each targeted repository has a `.6529-writer.json`. Without one, the check reads every page in
  the technical voice, which is wrong for Museum and interface text.
- The release you pin exists: the tag, and the commit it points to.
- The organization is on a GitHub Team or GitHub Enterprise plan, which organization rulesets
  need.
- You are an organization owner, or hold a custom organization role with the permission "Manage
  organization ref update rules and rulesets".

## Steps

1. Choose the release, and find the commit its tag points to:

   ```bash
   gh api repos/6529-Collections/6529-writer/commits/v0.9.0 --jq .sha
   ```

   Release tags here are annotated, so the tag's own object has a SHA of its own; the `commits`
   endpoint resolves the tag to the commit it points to. Pin the commit. A tag on this repository
   cannot move (its ruleset forbids it), and a commit pin also survives a renamed tag.

2. Find the repository ID:

   ```bash
   gh api repos/6529-Collections/6529-writer --jq .id
   ```

3. In the organization's settings, open Rules, then Rulesets, then New ruleset, then New branch
   ruleset. Name it "Writing: 6529 Writer required".

4. Set the enforcement to Evaluate first. The ruleset then reports what it would stop without
   stopping it, and the organization's rule insights show which pull requests would have failed.

5. Under Target repositories, add the repositories by name, or by a custom property such as
   `writing = 6529-writer`. Add only repositories that have their config.

6. Under Target branches, include the default branch.

7. Under Rules, turn on "Require workflows to pass before merging", add the workflow
   `.github/workflows/required-writing.yml` from `6529-Collections/6529-writer`, and give the
   commit from step 1.

8. Leave the bypass list empty, so administrators meet the rule too, and create the ruleset.

9. After a week in Evaluate, read the rule insights. When nothing it would stop was right to
   merge, set the enforcement to Active.

The same ruleset through the API. The repository ID is the one step 2 prints; put the commit from
step 1 in place of `COMMIT_FROM_STEP_1`. The two repositories it targets are an example: list the
ones that have their config.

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
        "ref": "refs/tags/v0.9.0",
        "sha": "COMMIT_FROM_STEP_1"
      }]
    }
  }],
  "bypass_actors": []
}
EOF
```

## Moving to a later release

Edit the ruleset's workflow to the new release's commit. Read that release's changelog first: a
rule that became strict fails new pull requests that write the fault, and the changelog names each
one.

## What the required workflow does

`.github/workflows/required-writing.yml` checks out the pull request with its history and runs the
composite action in `changed` mode, with the repository's own config. It reports the lines the pull
request changed, exactly as the reusable workflow does in a repository that calls it.
