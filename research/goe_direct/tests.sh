#!/usr/bin/env bash
# Build and run the go-e direct test: plain, or checked with the memory and UB checkers.
set -euo pipefail
cd "$(dirname "$0")"

mode=${1:-}
case "$mode" in
  plain|checked) ;;
  *) echo "usage: bash research/goe_direct/tests.sh plain|checked" >&2; exit 2 ;;
esac
if [ "$mode" = checked ]; then
  export ASAN_OPTIONS=exitcode=99
  export UBSAN_OPTIONS=exitcode=99
fi

work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
common=(-std=c11 -O2 -Wall -Wextra)
if [ "$mode" = plain ]; then
  flags=("${common[@]}" -Werror)
else
  # plain has looked at the warnings already; with the checkers GCC says some are not reliable
  flags=("${common[@]}" -fsanitize=address,undefined -fno-sanitize-recover=all -fno-omit-frame-pointer -g)
fi

pkg-config --modversion libcurl
read -r -a curl_cflags <<< "$(pkg-config --cflags libcurl)"
read -r -a curl_libs <<< "$(pkg-config --libs libcurl)"
# nm writes into a file first: with pipefail, nm | grep can fail although the name is there
cc "${flags[@]}" "${curl_cflags[@]}" -c fetch_direct.c -o "$work/fetch_direct.o"
nm "$work/fetch_direct.o" > "$work/symbols"
if grep -q 'cave_goe_http_get_loopback' "$work/symbols"; then
  echo "the test-only name cave_goe_http_get_loopback is in the production object" >&2
  exit 1
fi

if [ "$mode" = checked ]; then
  cc "${flags[@]}" "${curl_cflags[@]}" test_checkers.c -o "$work/checkers"
  for way in '' outside 'too big' lost; do
    want=99; [ -n "$way" ] || want=0
    "$work/checkers" "$way" && ended=0 || ended=$?
    if [ "$ended" -ne "$want" ]; then
      echo "no checker has noticed: $way" >&2
      exit 1
    fi
  done
fi

cc "${flags[@]}" "${curl_cflags[@]}" test_goe_http.c "${curl_libs[@]}" -lpthread -o "$work/test"
timeout 20 "$work/test"
