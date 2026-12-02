# Publish the audited Field Edition

The package contains an annotated Git tag, the complete source tree and a self-contained portfolio demo. Keep the original nine Field Edition archives in their own folder. The publication script reads them without changing them.

## Prepare the checkout

Extract the publication kit. Open a shell in the extracted folder containing `pitchvision-v2.0.0.bundle`. Python 3.11 or 3.12, Git and GitHub CLI are required for these commands. macOS with Homebrew can install them with `brew install git gh python@3.12`. If `python3 --version` is older than 3.11, activate a 3.12 venv first.

```bash
git clone --branch main pitchvision-v2.0.0.bundle pitchvision
cd pitchvision
git remote remove origin
git tag --list v2.0.0
git log -1 --oneline --decorate
```

The removed origin points at the local bundle. No remote GitHub project exists as a result of cloning. The kit also contains a regular `source/` folder for people who want to open the viewer without cloning.

## Build the release files

Set the quoted path to the directory containing the nine original downloaded ZIPs, or to the extracted Field Edition. Put all nine ZIPs in the same directory. This takes roughly 400 MB for the new pack files. Installation uses another 370 MB plus temporary staging space. If you downloaded the publication packs directly, skip the build and use their folder as the release directory.

```bash
python3 scripts/field_assets.py build "/path/to/original-nine-archives" ../release-assets
(cd ../release-assets && shasum -a 256 -c SHA256SUMS.txt)
```

## Publish privately

Authenticate the GitHub CLI in a terminal you control. Select the owner account, then run the guarded publisher. The script refuses a dirty checkout, a different account, an unexpected tag, an existing origin, an existing repository or mismatched release bytes. GitHub's create operation also refuses a conflicting name. If interrupted after repository creation, inspect the remote and resume only the missing steps below.

```bash
gh auth login --hostname github.com
gh auth setup-git
bash scripts/publish_private.sh ../release-assets
```

The script prints the actual repository and release URLs returned by GitHub. For a private release, another authorized viewer can obtain the packs with the following commands.

```bash
gh release download v2.0.0 -R medhanshxverma/pitchvision -D ../downloaded-assets
python3 scripts/field_assets.py install ../downloaded-assets
```

If a publish attempt stopped partway, run `gh repo view medhanshxverma/pitchvision --json nameWithOwner,visibility,url`, `git remote -v`, `git ls-remote origin`, and `gh release view v2.0.0 -R medhanshxverma/pitchvision`. Confirm ownership, private visibility and that the main commit matches the local tag. The individual push, topic and release commands are in the final lines of [the publisher](../../scripts/publish_private.sh). If an upload was interrupted, use `gh release upload v2.0.0 ../release-assets/EXACT-MISSING-FILENAME -R medhanshxverma/pitchvision` for each missing asset. Download the release into an empty folder and verify it against the checkout’s checksum manifest.

## Review, then enable the public site

Review the private README, screenshots, licensed clips, file inventory, source and release. The following commands **make the repository and release public**. Run them only when you decide to publish. The static site uses GitHub Pages from a public repository on GitHub Free. It has no server or inference bill. Do not enable paid Pages for a private repository.

```bash
target=medhanshxverma/pitchvision
test "$(gh api user --jq .login)" = medhanshxverma
gh api --method PATCH "repos/$target" -F private=false --silent
test "$(gh repo view "$target" --json visibility --jq .visibility)" = PUBLIC
pages_tree=$(git rev-parse v2.0.0:site)
pages_commit=$(git -c user.name="PitchVision Publication" -c user.email="pitchvision-publication@users.noreply.github.com" commit-tree "$pages_tree" -m "Publish the v2.0.0 portfolio demo")
git push origin "$pages_commit:refs/heads/gh-pages"
gh api --method POST "repos/$target/pages" -f 'source[branch]=gh-pages' -f 'source[path]=/'
gh api "repos/$target/pages" --jq '{status,html_url}'
```

If Pages already exists, inspect `gh api "repos/$target/pages"` before changing its source. Wait for its status to become `built`. Open the exact HTTPS URL returned by GitHub, play and seek the clip, select a track, and try the Research and Credits links. Set the repository website after that check with `gh repo edit "$target" --homepage "$(gh api "repos/$target/pages" --jq .html_url)"`. Confirm release downloads in a signed-out session. The publisher uses ordinary Git and GitHub release assets. No Git LFS, organization installation or custom domain is necessary.

## Pin it

On your GitHub profile, choose **Customize your pins**, find **pitchvision**, select it and save. Open the profile signed out and check that the repository card and website link appear.

[GitHub file limits](https://docs.github.com/en/repositories/working-with-files/managing-large-files/about-large-files-on-github) · [Pages publishing sources](https://docs.github.com/en/pages/getting-started-with-github-pages/configuring-a-publishing-source-for-your-github-pages-site) · [GitHub Pages plans](https://docs.github.com/en/pages/getting-started-with-github-pages/what-is-github-pages) · [GitHub Releases](https://docs.github.com/en/repositories/releasing-projects-on-github/about-releases)
