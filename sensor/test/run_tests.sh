#!/bin/sh
# Build and run the encoder tests on a PC (needs gcc or cc).
set -e
cd "$(dirname "$0")"
${CC:-cc} -std=c11 -O2 -Wall -Wextra -o /tmp/test_si1133_math test_si1133_math.c ../src/si1133_math.c -lm
/tmp/test_si1133_math
