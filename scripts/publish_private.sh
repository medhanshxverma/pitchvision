#!/usr/bin/env bash
# Run from the tagged checkout. Requires git, gh, Python 3.11+ and the release packs.
set -euo pipefail
cd "$(git rev-parse --show-toplevel)"
target=medhanshxverma/pitchvision
packs=${1:?Usage: bash scripts/publish_private.sh /path/to/release-assets}
test "$(gh api user --jq .login)" = medhanshxverma || { echo "Sign in as medhanshxverma."; exit 1; }
test "$(git rev-parse HEAD)" = "$(git rev-parse 'v2.0.0^{commit}')" || { echo "Check out the audited v2.0.0 commit."; exit 1; }
test -z "$(git status --porcelain --untracked-files=normal)" || { echo "Use a clean source checkout."; exit 1; }
python3 - "$packs" <<'PY'
from pathlib import Path
import hashlib,sys
root=Path(sys.argv[1])
manifest=Path("docs/publication/release-SHA256SUMS.txt").read_bytes()
assert (root/"SHA256SUMS.txt").read_bytes()==manifest,"Release checksum list differs"
for line in manifest.decode().splitlines():
    h,p=line.split()
    with (root/p).open("rb") as f:
        assert hashlib.file_digest(f,"sha256").hexdigest()==h,p
PY
if gh repo view "$target" >/dev/null 2>&1; then
  echo "Repository already exists. Stopping before making changes."; exit 1
fi
if git remote get-url origin >/dev/null 2>&1; then
  echo "This checkout has an origin. Use the publication bundle instructions."; exit 1
fi
gh repo create "$target" --private --source=. --remote=origin --push \
  --description "Soccer player tracking with YOLOv8, OpenCV and a synchronized Film Room. Includes measured TeamTrack benchmarks and an offline demo."
test "$(gh repo view "$target" --json visibility --jq .visibility)" = PRIVATE
git push origin refs/tags/v2.0.0
gh repo edit "$target" --add-topic python,computer-vision,opencv,yolov8,sports-analytics,soccer,football,object-detection,object-tracking,machine-learning,data-visualization
assets=()
while read -r hash filename; do assets+=("$packs/$filename"); done < docs/publication/release-SHA256SUMS.txt
gh release create v2.0.0 --repo "$target" --verify-tag --title 'PitchVision Field Edition — v2.0.0' --notes-file docs/publication/RELEASE.md "$packs/SHA256SUMS.txt" "${assets[@]}"
gh repo view "$target" --json nameWithOwner,url,visibility,repositoryTopics
gh release view v2.0.0 --repo "$target" --json url,assets,tagName
