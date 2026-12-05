#!/usr/bin/env bash
set -euo pipefail

repo_root=$(git rev-parse --show-toplevel)
cd "$repo_root"

base_ref=${BASE_REF:-origin/work}
if ! git rev-parse --verify "$base_ref^{commit}" >/dev/null 2>&1; then
  printf 'Missing comparison ref %s; fetch it or set BASE_REF.\n' "$base_ref" >&2
  exit 2
fi

max_file_bytes=10000000
max_changed_bytes=100000000
changed_list=$(mktemp)
trap 'rm -f "$changed_list"' EXIT

{
  git diff --name-only "$base_ref"...HEAD
  git diff --name-only "$base_ref"
  git diff --cached --name-only
  git ls-files --others --exclude-standard
} | sort -u > "$changed_list"

failed=0
while IFS= read -r -d '' path; do
  bytes=$(wc -c < "$path" | tr -d '[:space:]')
  if (( bytes > max_file_bytes )); then
    printf 'FAIL: file exceeds 10 MB (%s bytes): %s\n' "$bytes" "$path" >&2
    failed=1
  fi
done < <(find . -type f ! -path './.git/*' -print0)

changed_bytes=0
changed_count=0
head_commit=$(git rev-parse HEAD)
base_commit=$(git rev-parse "$base_ref")
while IFS= read -r path; do
  [[ -n "$path" ]] || continue
  if [[ -f "$path" ]]; then
    bytes=$(wc -c < "$path" | tr -d '[:space:]')
  elif git cat-file -e "$head_commit:$path" 2>/dev/null; then
    bytes=$(git cat-file -s "$head_commit:$path")
  elif git cat-file -e "$base_commit:$path" 2>/dev/null; then
    bytes=$(git cat-file -s "$base_commit:$path")
  else
    continue
  fi

  changed_count=$((changed_count + 1))
  changed_bytes=$((changed_bytes + bytes))
  if (( bytes > max_file_bytes )); then
    printf 'FAIL: changed file exceeds 10 MB (%s bytes): %s\n' "$bytes" "$path" >&2
    failed=1
  fi
done < "$changed_list"

if (( changed_bytes > max_changed_bytes )); then
  printf 'FAIL: changed files total %s bytes, above 100 MB.\n' "$changed_bytes" >&2
  failed=1
fi

if (( failed )); then
  exit 1
fi

printf 'PASS: files are at most 10 MB; %s changed files total %s bytes (limit 100 MB).\n' \
  "$changed_count" "$changed_bytes"
