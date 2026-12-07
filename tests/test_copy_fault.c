#include <poll.h>
#include <sys/mman.h>
#include <sys/ioctl.h>
#include "test_common.h"

int main(void)
{
	struct vaccel_submit request = { .a = 19, .b = 23, .operation = VACCEL_OP_ADD };
	struct vaccel_submit next = { .a = 20, .b = 22, .operation = VACCEL_OP_ADD };
	struct vaccel_completion completion;
	struct pollfd pfd = { .fd = -1, .events = POLLIN };
	void *bad_destination = mmap(NULL, 4096, PROT_NONE, MAP_PRIVATE | MAP_ANONYMOUS, -1, 0);
	int fd = open_vaccel(O_NONBLOCK);

	CHECK(bad_destination != MAP_FAILED);
	CHECK(ioctl(fd, VACCEL_IOC_SUBMIT, &request) == 0);
	pfd.fd = fd;
	CHECK(poll(&pfd, 1, 5000) == 1);
	errno = 0;
	CHECK(read(fd, bad_destination, sizeof(completion)) == -1 && errno == EFAULT);
	CHECK(read(fd, &completion, sizeof(completion)) == sizeof(completion));
	CHECK(completion.request_id == request.request_id && completion.status == 0 &&
	      completion.result == 42);
	errno = 0;
	CHECK(read(fd, &completion, sizeof(completion)) == -1 && errno == EAGAIN);
	CHECK(ioctl(fd, VACCEL_IOC_SUBMIT, &next) == 0);
	CHECK(poll(&pfd, 1, 5000) == 1);
	CHECK(read(fd, &completion, sizeof(completion)) == sizeof(completion));
	CHECK(completion.request_id == next.request_id && completion.status == 0 &&
	      completion.result == 42);
	puts("test_copy_fault: PASS failed_copy_retained=1 retry_exactly_once=1 subsequent=1");
	close(fd);
	CHECK(munmap(bad_destination, 4096) == 0);
	return 0;
}
