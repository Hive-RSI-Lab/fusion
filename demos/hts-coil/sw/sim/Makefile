# make: builds build-host/hts_sim, the controller and the plant model as a
# desktop program that speaks the host protocol on stdin/stdout.
CC ?= cc
CFLAGS ?= -O2 -std=c11 -Wall -Wextra -Werror
FW := ../firmware/components
OUT := build-host
SRCS := hts_sim.c $(FW)/hts_core/src/hc_core.c $(FW)/hts_core/src/hc_proto.c \
	$(FW)/hts_core/src/hc_conv.c $(FW)/hts_plant/src/hp_plant.c
INCS := -I$(FW)/hts_core/include -I$(FW)/hts_plant/include

$(OUT)/hts_sim: $(SRCS) $(wildcard $(FW)/*/include/*.h)
	mkdir -p $(OUT)
	$(CC) $(CFLAGS) $(INCS) $(SRCS) -lm -o $@

clean:
	rm -rf $(OUT)
