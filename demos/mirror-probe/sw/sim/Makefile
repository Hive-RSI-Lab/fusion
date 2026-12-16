# make: builds build-host/probe_sim, the controller and the probe/plasma model
# as a desktop program that speaks the host protocol on stdin/stdout.
CC ?= cc
CFLAGS ?= -O2 -std=c11 -Wall -Wextra -Werror
FW := ../firmware/components
OUT := build-host
SRCS := probe_sim.c $(FW)/probe_core/src/pc_core.c $(FW)/probe_core/src/pc_proto.c \
	$(FW)/probe_plant/src/pp_plant.c
INCS := -I$(FW)/probe_core/include -I$(FW)/probe_plant/include

$(OUT)/probe_sim: $(SRCS) $(wildcard $(FW)/*/include/*.h)
	mkdir -p $(OUT)
	$(CC) $(CFLAGS) $(INCS) $(SRCS) -lm -o $@

clean:
	rm -rf $(OUT)
