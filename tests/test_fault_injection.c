#include <errno.h>
#include <fcntl.h>
#include <poll.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/ioctl.h>
#include <unistd.h>

#include "vaccel_uapi.h"

#define FAILLAB "/sys/kernel/debug/failslab/"

static int write_file(const char *path, const char *value)
{
	int fd = open(path, O_WRONLY | O_CLOEXEC);
	size_t length = strlen(value);
	int ret = fd >= 0 && write(fd, value, length) == (ssize_t)length ? 0 : -1;
	if (ret)
		fprintf(stderr, "fault control %s: %s\n", path, strerror(errno));
	if (fd >= 0)
		close(fd);
	return ret;
}

static int read_file(const char *path, char *buffer, size_t size)
{
	int fd = open(path, O_RDONLY | O_CLOEXEC);
	ssize_t length;
	if (fd < 0)
		fprintf(stderr, "fault control %s: %s\n", path, strerror(errno));
	if (fd < 0)
		return -1;
	length = read(fd, buffer, size - 1);
	close(fd);
	if (length < 0)
		return -1;
	buffer[length] = '\0';
	return 0;
}

static int write_text(const char *path, const char *value)
{
	char full[128];
	snprintf(full, sizeof(full), FAILLAB "%s", path);
	return write_file(full, value);
}

static void disable_injection(void)
{
	write_text("probability", "0");
	write_text("task-filter", "N");
	write_text("ignore-gfp-wait", "Y");
	write_file("/proc/self/make-it-fail", "0");
}

static int configure_injection(void)
{
	char start[64], end[64];
	if (read_file("/sys/module/vaccel/sections/.text", start, sizeof(start)) ||
	    read_file("/sys/module/vaccel/sections/.data", end, sizeof(end)))
		return -1;
	start[strcspn(start, "\n")] = '\0';
	end[strcspn(end, "\n")] = '\0';
	if (write_text("probability", "0") ||
	    write_text("require-start", start) || write_text("require-end", end) ||
	    write_text("stacktrace-depth", "32") || write_text("interval", "1") ||
	    write_text("times", "1") || write_text("space", "0") ||
	    write_text("verbose", "2") || write_text("ignore-gfp-wait", "N") ||
	    write_text("task-filter", "Y") ||
	    write_text("probability", "100"))
		return -1;
	return 0;
}

static int injected_once(void)
{
	char count[32];
	return !read_file(FAILLAB "times", count, sizeof(count)) && atoi(count) == 0;
}

static int submit_and_read(int fd, int a, int b)
{
	struct vaccel_submit request = { .a = a, .b = b, .operation = VACCEL_OP_ADD };
	struct vaccel_completion completion;
	struct pollfd pollfd = { .fd = fd, .events = POLLIN };
	if (ioctl(fd, VACCEL_IOC_SUBMIT, &request) || !request.request_id ||
	    poll(&pollfd, 1, 5000) != 1 ||
	    read(fd, &completion, sizeof(completion)) != sizeof(completion) ||
	    completion.request_id != request.request_id || completion.status ||
	    completion.result != a + b)
		return -1;
	return 0;
}

static int client_scenario(void)
{
	int fd, result = -1, target_errno = 0, fault_count = 0;
	if (configure_injection())
		goto out;
	if (write_file("/proc/self/make-it-fail", "1"))
		goto out;
	errno = 0;
	fd = open("/dev/vaccel", O_RDWR | O_CLOEXEC);
	write_file("/proc/self/make-it-fail", "0");
	target_errno = errno;
	fault_count = injected_once();
	if (fd >= 0 || target_errno != ENOMEM || !fault_count) {
		if (fd >= 0)
			close(fd);
		goto out;
	}
	disable_injection();
	fd = open("/dev/vaccel", O_RDWR | O_CLOEXEC);
	if (fd < 0 || submit_and_read(fd, 20, 22))
		goto out;
	close(fd);
	result = 0;
out:
	disable_injection();
	printf("VACCEL_FAULT scenario=client target=vaccel_open errno=%d injections=%d accepted=%d rejected=0 completed=%d recovery=%s\n",
	       target_errno, fault_count, result ? 0 : 1, result ? 0 : 1, result ? "FAIL" : "PASS");
	return result;
}

static int command_scenario(void)
{
	struct vaccel_submit request = { .a = 1, .b = 2, .operation = VACCEL_OP_ADD };
	struct vaccel_completion completion;
	int fd = open("/dev/vaccel", O_RDWR | O_CLOEXEC | O_NONBLOCK);
	unsigned long ids[VACCEL_QUEUE_CAPACITY];
	int result = -1, target_errno = 0, fault_count = 0, accepted = 0, completed = 0, i;
	if (fd < 0 || configure_injection())
		goto out;
	if (write_file("/proc/self/make-it-fail", "1"))
		goto out;
	errno = 0;
	i = ioctl(fd, VACCEL_IOC_SUBMIT, &request);
	write_file("/proc/self/make-it-fail", "0");
	target_errno = errno;
	fault_count = injected_once();
	if (i != -1 || target_errno != ENOMEM || request.request_id || !fault_count)
		goto out;
	disable_injection();
	if (read(fd, &completion, sizeof(completion)) != -1 || errno != EAGAIN)
		goto out;
	for (i = 0; i < (int)VACCEL_QUEUE_CAPACITY; i++) {
		request = (struct vaccel_submit) { .a = i, .b = 1, .operation = VACCEL_OP_ADD };
		if (ioctl(fd, VACCEL_IOC_SUBMIT, &request))
			goto out;
		ids[i] = request.request_id;
		accepted++;
	}
	request = (struct vaccel_submit) { .a = 1, .b = 1, .operation = VACCEL_OP_ADD };
	errno = 0;
	if (ioctl(fd, VACCEL_IOC_SUBMIT, &request) != -1 || errno != EAGAIN)
		goto out;
	while (completed < accepted) {
		struct pollfd pollfd = { .fd = fd, .events = POLLIN };
		if (poll(&pollfd, 1, 5000) != 1 ||
		    read(fd, &completion, sizeof(completion)) != sizeof(completion) || completion.status)
			goto out;
		for (i = 0; i < accepted && ids[i] != completion.request_id; i++)
			;
		if (i == accepted || ids[i] == 0)
			goto out;
		ids[i] = 0;
		if (completion.result != i + 1)
			goto out;
		completed++;
	}
	if (submit_and_read(fd, 10, 20) || read(fd, &completion, sizeof(completion)) != -1 || errno != EAGAIN)
		goto out;
	result = 0;
out:
	disable_injection();
	if (fd >= 0)
		close(fd);
	printf("VACCEL_FAULT scenario=command target=vaccel_submit errno=%d injections=%d accepted=%d rejected=2 completed=%d recovery=%s\n",
	       target_errno, fault_count, accepted + (result == 0), completed + (result == 0), result ? "FAIL" : "PASS");
	return result;
}

int main(int argc, char **argv)
{
	if (argc != 2)
		return 2;
	if (!strcmp(argv[1], "client"))
		return client_scenario();
	if (!strcmp(argv[1], "command"))
		return command_scenario();
	return 2;
}
