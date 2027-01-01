# make            -> dist/<name>.gba     (needs arm-none-eabi-gcc, python3, numpy, pillow)
# make web        -> dist/<name>.html    (needs clang and wasm-ld; fetches Binaryen's wasm-opt with npx)
# make check      -> builds everything and runs every test, side by side, with one line for each (about a minute)
#
# For working on the game:
# make pc         -> build/pc: the same game code on the desktop, with memory checks; plays recorded keys
# make auto       -> build/auto: plays the game by itself        make autosan -> the same, with memory checks
# make autorom    -> build/auto.gba: the self-player as a ROM, for the emulator tests
# make webplay    -> the self-player as WebAssembly, New Game to the last step in node
CROSS ?= arm-none-eabi-
NAME := $(shell sed -n "s/^file  *\([^ ]*\).*/\1/p" game.txt)
PC = src/ppu.c src/plat_pc.c
SRC = src/sys.c src/gfx.c src/audio.c src/world.c src/script.c src/menu.c src/battle.c src/ring.c src/main.c src/gen/data.c
HDR = $(wildcard src/*.h) src/gen/ids.h
GBAFLAGS = -mcpu=arm7tdmi -mtune=arm7tdmi -mthumb -mthumb-interwork -O2 -ffreestanding -fno-strict-aliasing -fomit-frame-pointer -fno-builtin -Wall -Wextra -Wno-unused-function -Wno-misleading-indentation -Wno-unused-parameter
PCFLAGS = -std=gnu11 -g -O1 -fno-strict-aliasing -Wall -Wextra -Wno-unused-function -Wno-misleading-indentation -Wno-unused-parameter -Dmain=game_main -DDEBUG_START
SAN = -fsanitize=address,undefined -fno-sanitize-recover=undefined
HELPERS = tools/view.py tools/shots.py tools/look.py tools/move.py tools/web.py tools/fixrom.py
CONTENT = $(filter-out $(HELPERS),$(wildcard story/*.txt maps/*.txt tools/*.py tools/*.json tools/sdf.c)) game.txt
GBA = $(CROSS)gcc $(GBAFLAGS) -Ibuild -Wa,-Ibuild -nostartfiles -nostdlib -Wl,-T,src/gba.ld

all: dist/$(NAME).gba
pc: build/pc
auto: build/auto
autosan: build/autosan
autorom: build/auto.gba
web: dist/$(NAME).html

src/gen/data.c src/gen/ids.h build/assets.bin &: $(CONTENT)
	@python3 tools/build.py
dist/$(NAME).gba: $(SRC) src/crt0.s src/gba.ld $(HDR) build/assets.bin tools/fixrom.py game.txt
	@mkdir -p dist build
	@$(GBA) -Wl,-Map,build/rom.map src/crt0.s $(SRC) -lgcc -o build/rom.elf
	@$(CROSS)objcopy -O binary build/rom.elf $@
	@python3 tools/fixrom.py $@
build/auto.gba: $(SRC) src/autopilot.c src/crt0.s src/gba.ld $(HDR) build/assets.bin tools/fixrom.py game.txt
	@$(GBA) -DAUTOPILOT -Wl,-Map,build/auto.map src/crt0.s $(SRC) src/autopilot.c -lgcc -o build/auto.elf
	@$(CROSS)objcopy -O binary build/auto.elf $@
	@python3 tools/fixrom.py $@
build/assets.o: build/assets.bin
	@cd build && printf '.section .rodata\n.global assets\n.balign 16\nassets: .incbin "assets.bin"\n.section .note.GNU-stack,"",@progbits\n' > assets.s && cc -c assets.s -o assets.o
build/pc: $(SRC) $(PC) $(HDR) build/assets.o
	@gcc $(PCFLAGS) $(SAN) $(SRC) $(PC) build/assets.o -lm -o $@
build/auto: $(SRC) $(PC) src/autopilot.c $(HDR) build/assets.o
	@clang $(PCFLAGS) -O2 -DAUTOPILOT $(SRC) $(PC) src/autopilot.c build/assets.o -lm -o $@
build/autosan: $(SRC) $(PC) src/autopilot.c $(HDR) build/assets.o
	@gcc $(PCFLAGS) $(SAN) -DAUTOPILOT $(SRC) $(PC) src/autopilot.c build/assets.o -lm -o $@
dist/$(NAME).html: $(SRC) src/ppu.c src/plat_web.c $(HDR) build/assets.bin web/page.html tools/web.py game.txt
	@python3 tools/web.py page
build/play.wasm: $(SRC) src/ppu.c src/plat_web.c src/autopilot.c $(HDR) build/assets.bin tools/web.py
	@python3 tools/web.py play
webplay: build/play.wasm
	@node tests/webplay.js
check:
	@python3 tests/check.py
clean:
	rm -rf build src/gen
.DELETE_ON_ERROR:
.PHONY: all pc auto autosan autorom web webplay check clean
