# Maintainer launch checklist

The canonical implementation is already on main. Administrative configuration is deliberately separate from code CI. Run the following from an authenticated GitHub CLI session with repository administration, issues and contents permissions as appropriate. Review the target before executing; never paste credentials into context.

## 1. Native template and repository description

    gh api --method PATCH repos/Svyable/repo1 -F is_template=true -f description='Repo 1: the open standard for repositories that remember'

Alternatively enable Template repository in the repository general settings. New repositories should copy only the default branch, then initialize their own context and issue. Native templates do not copy issues.

## 2. GitHub Pages

In Settings → Pages, choose Deploy from a branch, main, /docs. For a repository with no Pages site yet, the equivalent admin CLI request is:

    gh api --method POST repos/Svyable/repo1/pages -f 'source[branch]=main' -f 'source[path]=/docs'

If a site already exists, inspect its current source rather than blindly replacing it. Verify https://svyable.github.io/repo1/ after GitHub reports a successful build. Check homepage, specification, guide, narrow viewport and keyboard navigation.

## 3. Pin Issue One

Open https://github.com/Svyable/repo1/issues/1 and select Pin issue. Keep it open. Do not use a closing keyword for #1.

## 4. Release

After CI and live Pages verification, review the merged revision, then publish a release against that immutable commit:

    git fetch origin main
    git rev-parse origin/main
    gh release create v1.0.0 --repo Svyable/repo1 --target <reviewed-full-commit-sha> --title 'Repo 1 v1.0.0' --notes-file CHANGELOG.md

Do not overwrite an existing release or tag. Confirm the tag, Pages status, template flag and canonical doctor. Consider explicit branch protection and required checks in repository settings; do not require blanket human review if objective verification is sufficient.

## 5. Real-world trial

Use a separate empty repository. Run scaffold, commit, push, init, doctor, init again and doctor again. Test partial initialization recovery and refusal of an unrelated issue on disposable data. Record the repo, revisions, commands, outcomes and limitations in context. The subprocess simulator in CI is not a live GitHub adoption trial.
