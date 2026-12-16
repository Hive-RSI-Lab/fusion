# make: builds build-host/glow_sim, the controller and the plant model as a
# desktop program that speaks the host protocol on stdin/stdout.
CC ?= cc
CFLAGS ?= -O2 -std=c11 -Wall -Wextra -Werror
FW := ../firmware/components
OUT := build-host
SRCS := glow_sim.c $(FW)/glow_core/src/gc_core.c $(FW)/glow_core/src/gc_proto.c \
	$(FW)/glow_plant/src/gp_plant.c
INCS := -I$(FW)/glow_core/include -I$(FW)/glow_plant/include

$(OUT)/glow_sim: $(SRCS) $(wildcard $(FW)/*/include/*.h)
	mkdir -p $(OUT)
	$(CC) $(CFLAGS) $(INCS) $(SRCS) -lm -o $@

clean:
	rm -rf $(OUT)
