CC ?= cc
CPPFLAGS += -I../include
CFLAGS ?= -O2 -g
CFLAGS += -std=c11 -Wall -Wextra -Werror -D_GNU_SOURCE
TESTS := test_basic test_async test_concurrent test_invalid test_copy_fault test_saturation
COMPAT_TEST := test_compat32
CC32 ?= gcc
CONCURRENCY_TRIALS ?= 30

.PHONY: all compat32 fault-injection run clean
all: $(TESTS)

compat32: $(COMPAT_TEST)

fault-injection: test_fault_injection

$(COMPAT_TEST): test_compat32.c test_common.h ../include/vaccel_uapi.h
	$(CC32) $(CPPFLAGS) $(CFLAGS) -m32 -static $(LDFLAGS) $< -o $@

%: %.c test_common.h ../include/vaccel_uapi.h
	$(CC) $(CPPFLAGS) $(CFLAGS) $(LDFLAGS) $< -o $@

test_concurrent: test_concurrent.c test_common.h ../include/vaccel_uapi.h
	$(CC) $(CPPFLAGS) $(CFLAGS) -DTRIALS=$(CONCURRENCY_TRIALS) $(LDFLAGS) $< -o $@

run: all
	@for test in $(TESTS); do ./$$test || exit $$?; done

clean:
	$(RM) $(TESTS) $(COMPAT_TEST) test_fault_injection
