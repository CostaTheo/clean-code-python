# make            -> dist/cobbers-opalheart.gba     (needs arm-none-eabi-gcc, python3, numpy, pillow)
# make pc         -> build/pc: same game code on the desktop with memory checks, used by the tests
# make auto       -> build/auto: self-playing PC build     make autorom -> self-playing ROM for emulator tests
# make web        -> dist/cobbers-opalheart.html    (needs clang and wasm-ld; fetches Binaryen's wasm-opt with npx)
# make webplay    -> plays the WebAssembly build from New Game to the last step in node
CROSS ?= arm-none-eabi-
PC = src/ppu.c src/plat_pc.c
SRC = src/sys.c src/gfx.c src/audio.c src/world.c src/script.c src/menu.c src/battle.c src/ring.c src/main.c src/gen/data.c
HDR = $(wildcard src/*.h) src/gen/ids.h
GBAFLAGS = -mcpu=arm7tdmi -mtune=arm7tdmi -mthumb -mthumb-interwork -O2 -ffreestanding -fno-strict-aliasing -fomit-frame-pointer -fno-builtin -Wall -Wextra -Wno-unused-function -Wno-misleading-indentation -Wno-unused-parameter
PCFLAGS = -std=gnu11 -g -O1 -fno-strict-aliasing -Wall -Wextra -Wno-unused-function -Wno-misleading-indentation -Wno-unused-parameter -Dmain=game_main
CONTENT = $(wildcard story/*.txt maps/*.txt tools/*.py tools/*.json tools/sdf.c)
all: dist/cobbers-opalheart.gba
src/gen/data.c src/gen/ids.h build/assets.bin: $(CONTENT)
	python3 tools/build.py
dist/cobbers-opalheart.gba: $(SRC) src/crt0.s src/gba.ld $(HDR) build/assets.bin tools/fixrom.py
	@mkdir -p dist build
	$(CROSS)gcc $(GBAFLAGS) -Ibuild -Wa,-Ibuild -nostartfiles -nostdlib -Wl,-T,src/gba.ld -Wl,-Map,build/rom.map src/crt0.s $(SRC) -lgcc -o build/rom.elf
	$(CROSS)objcopy -O binary build/rom.elf $@
	python3 tools/fixrom.py $@
autorom: $(SRC) src/autopilot.c $(HDR) build/assets.bin
	$(CROSS)gcc $(GBAFLAGS) -DAUTOPILOT -Ibuild -Wa,-Ibuild -nostartfiles -nostdlib -Wl,-T,src/gba.ld -Wl,-Map,build/auto.map src/crt0.s $(SRC) src/autopilot.c -lgcc -o build/auto.elf
	$(CROSS)objcopy -O binary build/auto.elf build/auto.gba
	python3 tools/fixrom.py build/auto.gba
build/assets.o: build/assets.bin
	cd build && printf '.section .rodata\n.global assets\n.balign 16\nassets: .incbin "assets.bin"\n.section .note.GNU-stack,"",@progbits\n' > assets.s && cc -c assets.s -o assets.o
pc: $(SRC) $(PC) $(HDR) build/assets.o
	gcc $(PCFLAGS) -DDEBUG_START -fsanitize=address,undefined -fno-sanitize-recover=undefined $(SRC) $(PC) build/assets.o -o build/pc
auto: $(SRC) $(PC) src/autopilot.c $(HDR) build/assets.o
	clang $(PCFLAGS) -O2 -DAUTOPILOT $(SRC) $(PC) src/autopilot.c build/assets.o -o build/auto
autosan: $(SRC) $(PC) src/autopilot.c $(HDR) build/assets.o
	gcc $(PCFLAGS) -DAUTOPILOT -fsanitize=address,undefined -fno-sanitize-recover=undefined $(SRC) $(PC) src/autopilot.c build/assets.o -o build/autosan
web: $(SRC) src/ppu.c src/plat_web.c $(HDR) build/assets.bin web/page.html tools/web.py
	python3 tools/web.py page
webplay: $(SRC) src/ppu.c src/plat_web.c src/autopilot.c $(HDR) build/assets.bin tools/web.py
	python3 tools/web.py play
	node tests/webplay.js
clean:
	rm -rf build src/gen
.PHONY: all pc auto autosan autorom web webplay clean
