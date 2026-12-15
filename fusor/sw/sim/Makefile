# make: builds build-host/fusor_sim
CC ?= cc
CFLAGS ?= -O2 -std=c11 -Wall -Wextra -Werror
FW := ../firmware/components
OUT := build-host
SRCS := fusor_sim.c $(FW)/fusor_core/src/fc_core.c $(FW)/fusor_core/src/fc_gauge.c \
	$(FW)/fusor_core/src/fc_proto.c $(FW)/fusor_plant/src/fc_plant.c
INCS := -I$(FW)/fusor_core/include -I$(FW)/fusor_plant/include

$(OUT)/fusor_sim: $(SRCS) $(wildcard $(FW)/*/include/*.h)
	mkdir -p $(OUT)
	$(CC) $(CFLAGS) $(INCS) $(SRCS) -lm -o $@

clean:
	rm -rf $(OUT)
