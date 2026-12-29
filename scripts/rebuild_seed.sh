#!/usr/bin/env bash
# Rebuild seed/ from data/boc.sqlite3. The database itself stays out of git.
set -euo pipefail
root="$(cd "$(dirname "$0")/.." && pwd)"
db="$root/data/boc.sqlite3"
test -f "$db"
tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT
# Checkpoint so the snapshot includes the latest committed pages.
python3 - "$db" "$tmp/boc.sqlite3" <<'PY'
import sqlite3, sys
src = sqlite3.connect(sys.argv[1])
dst = sqlite3.connect(sys.argv[2])
src.backup(dst)
dst.close()
src.close()
PY
xz -T0 -c "$tmp/boc.sqlite3" > "$tmp/boc.sqlite3.xz"
rm -f "$root"/seed/boc.sqlite3.xz.part-*
split -b 47185920 -d -a 2 "$tmp/boc.sqlite3.xz" "$root/seed/boc.sqlite3.xz.part-"
(
  cd "$root/seed"
  sha256sum boc.sqlite3.xz.part-* > SHA256SUMS
  sha256sum "$tmp/boc.sqlite3" | awk '{print $1"  boc.sqlite3 (after unpacking)"}' >> SHA256SUMS
)
echo "seed rebuilt"
