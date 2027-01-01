#!/bin/sh
# sh tools/setup.sh  - installs what the build and the tests need on Ubuntu or Debian, and leaves alone what is there already
has() { command -v "$1" > /dev/null 2>&1; }
want=
has gcc || want="$want gcc"
has clang || want="$want clang"
has wasm-ld || want="$want lld"
has node || want="$want nodejs npm"
has arm-none-eabi-gcc || want="$want gcc-arm-none-eabi binutils-arm-none-eabi libnewlib-arm-none-eabi"
ls /usr/lib/*/libretro/mgba_libretro.so > /dev/null 2>&1 || want="$want libretro-mgba"
if [ "$want" ]; then
  echo "installing:$want"
  root=; [ "$(id -u)" = 0 ] || root=sudo
  $root apt-get update -qq && DEBIAN_FRONTEND=noninteractive $root apt-get install -y -qq --no-install-recommends $want > /dev/null || exit 1
fi
python3 -c 'import numpy, PIL' 2> /dev/null || python3 -m pip install -q numpy pillow || exit 1
NODE_PATH=$(npm root -g) node -e "require('playwright')" 2> /dev/null ||
  echo "only the test of the web page needs this: npm install -g playwright && npx playwright install chromium"
echo "ready: make, make web, make check"
