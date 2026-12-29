#!/bin/sh
# Usage: sh host_test/run.sh   (needs any C++11 compiler)
set -e
here=$(cd "$(dirname "$0")" && pwd)
out=$(mktemp -d)
trap 'rm -rf "$out"' EXIT
${CXX:-c++} -std=c++11 -Wall -Wextra -Werror -I "$here/../include" "$here/test.cpp" -o "$out/test"
"$out/test" "$here/../../flipper"
