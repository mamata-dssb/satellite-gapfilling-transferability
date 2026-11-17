#!/usr/bin/env bash
# Clone the original pipeline into reference/, which is gitignored.
# We do not vendor their code. Each person clones it themselves.
set -euo pipefail

mkdir -p reference
if [ -d reference/PFT_gapfilling ]; then
  echo "already present: reference/PFT_gapfilling"
else
  git clone https://github.com/EhsanMehdipour/PFT_gapfilling.git reference/PFT_gapfilling
fi

cd reference/PFT_gapfilling
echo
echo "commit tested:"
git log -1 --format="%H  %cd"
