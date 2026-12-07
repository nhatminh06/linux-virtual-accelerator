#include <poll.h>
#include <pthread.h>
#include <sched.h>
#include <sys/ioctl.h>
#include "test_common.h"

#ifndef TRIALS
#define TRIALS 30
#endif
#ifndef THREADS
#define THREADS 4
#endif
#ifndef REQUESTS
#define REQUESTS 64
#endif
#define SUBMIT_RETRIES 100000

struct trial {
	pthread_barrier_t start;
	int fd;
	unsigned int seed;
	unsigned int accepted;
	unsigned int rejected;
	unsigned int completed;
	unsigned int duplicates;
	unsigned char seen[REQUESTS];
	struct vaccel_submit requests[REQUESTS];
	uint64_t request_ids[REQUESTS];
};

struct thread_arg {
	struct trial *trial;
	int index;
};

static void *submitter(void *data)
{
	struct thread_arg *arg = data;
	struct trial *trial = arg->trial;
	struct vaccel_submit *request;
	unsigned int i, attempts;
	int ret;

	pthread_barrier_wait(&trial->start);
	for (i = (unsigned int)arg->index; i < REQUESTS; i += THREADS) {
		request = &trial->requests[i];
		request->a = (int)(trial->seed + i);
		request->b = (int)i;
		request->operation = VACCEL_OP_ADD;
		for (attempts = 0; attempts < SUBMIT_RETRIES; attempts++) {
			ret = ioctl(trial->fd, VACCEL_IOC_SUBMIT, request);
			if (!ret || errno != EAGAIN)
				break;
			__sync_fetch_and_add(&trial->rejected, 1);
			sched_yield();
		}
		CHECK(attempts < SUBMIT_RETRIES && ret == 0);
		__atomic_store_n(&trial->request_ids[i], request->request_id, __ATOMIC_RELEASE);
		__sync_fetch_and_add(&trial->accepted, 1);
	}
	return NULL;
}

static void *drain_reader(void *data)
{
	struct trial *trial = data;
	struct vaccel_completion completion;
	struct pollfd pfd = { .fd = trial->fd, .events = POLLIN };
	int ret;
	unsigned int idle_polls = 0;

	for (;;) {
		if (__atomic_load_n(&trial->completed, __ATOMIC_ACQUIRE) == REQUESTS)
			break;
		ret = poll(&pfd, 1, 1000);
		if (!ret) {
			if (__atomic_load_n(&trial->completed, __ATOMIC_ACQUIRE) == REQUESTS)
				break;
			CHECK(++idle_polls <= 5);
			continue;
		}
		CHECK(ret == 1 && (pfd.revents & POLLIN));
		{
			ssize_t bytes = read(trial->fd, &completion, sizeof(completion));
			unsigned int i, attempt;
			if (bytes == -1) {
				CHECK(errno == EAGAIN);
				continue;
			}
			CHECK(bytes == sizeof(completion));
			idle_polls = 0;
			for (attempt = 0; attempt < SUBMIT_RETRIES; attempt++) {
				for (i = 0; i < REQUESTS; i++)
					if (__atomic_load_n(&trial->request_ids[i], __ATOMIC_ACQUIRE) ==
					    completion.request_id)
						break;
				if (i < REQUESTS)
					break;
				sched_yield();
			}
			CHECK(i < REQUESTS);
			if (__sync_lock_test_and_set(&trial->seen[i], 1))
				__sync_fetch_and_add(&trial->duplicates, 1);
			CHECK(!completion.status && completion.result ==
			      trial->requests[i].a + trial->requests[i].b);
			__sync_fetch_and_add(&trial->completed, 1);
		}
		if (__atomic_load_n(&trial->completed, __ATOMIC_ACQUIRE) == REQUESTS)
			break;
	}
	return NULL;
}

static unsigned int run_trial(unsigned int seed)
{
	struct trial trial = { .fd = open_vaccel(O_NONBLOCK), .seed = seed };
	pthread_t writers[THREADS], readers[THREADS];
	struct thread_arg args[THREADS];
	struct vaccel_submit extra = { .operation = VACCEL_OP_ADD };
	struct vaccel_submit independent = { .a = 100, .b = 23, .operation = VACCEL_OP_ADD };
	struct vaccel_completion completion;
	int independent_fd = open_vaccel(O_NONBLOCK);
	int i;

	CHECK(ioctl(independent_fd, VACCEL_IOC_SUBMIT, &independent) == 0);
	CHECK(pthread_barrier_init(&trial.start, NULL, THREADS + 1) == 0);
	for (i = 0; i < THREADS; i++) {
		args[i] = (struct thread_arg) { .trial = &trial, .index = i };
		CHECK(pthread_create(&writers[i], NULL, submitter, &args[i]) == 0);
		CHECK(pthread_create(&readers[i], NULL, drain_reader, &trial) == 0);
	}
	/* Four simultaneous first submits contend on one open description. */
	pthread_barrier_wait(&trial.start);
	for (i = 0; i < THREADS; i++)
		CHECK(pthread_join(writers[i], NULL) == 0);
	for (i = 0; i < THREADS; i++) {
		void *status;
		CHECK(pthread_join(readers[i], &status) == 0 && status == NULL);
	}
	CHECK(trial.accepted == REQUESTS && trial.completed == REQUESTS);
	CHECK(trial.duplicates == 0);
	for (i = 0; i < REQUESTS; i++) {
		CHECK(trial.seen[i] && trial.request_ids[i]);
		for (int j = i + 1; j < REQUESTS; j++)
			CHECK(trial.request_ids[i] != trial.request_ids[j]);
	}
	CHECK(ioctl(trial.fd, VACCEL_IOC_SUBMIT, &extra) == 0);
	{
		struct pollfd pfd = { .fd = trial.fd, .events = POLLIN };
		CHECK(poll(&pfd, 1, 5000) == 1);
	}
	CHECK(read(trial.fd, &completion, sizeof(completion)) == sizeof(completion));
	CHECK(completion.request_id == extra.request_id && completion.status == 0 &&
	      completion.result == 0);
	CHECK(read(independent_fd, &completion, sizeof(completion)) == sizeof(completion));
	CHECK(completion.request_id == independent.request_id && completion.status == 0 &&
	      completion.result == 123);
	close(independent_fd);
	CHECK(pthread_barrier_destroy(&trial.start) == 0);
	close(trial.fd);
	return trial.rejected;
}

static void shared_dup_lifetime(void)
{
	struct vaccel_submit request = { .a = 1, .b = 41, .operation = VACCEL_OP_ADD };
	struct vaccel_completion completion;
	int fd = open_vaccel(O_NONBLOCK), duplicate = dup(fd);

	CHECK(duplicate >= 0);
	CHECK(ioctl(fd, VACCEL_IOC_SUBMIT, &request) == 0);
	close(fd);
	{
		struct pollfd pfd = { .fd = duplicate, .events = POLLIN };
		CHECK(poll(&pfd, 1, 5000) == 1 && (pfd.revents & POLLIN));
	}
	CHECK(read(duplicate, &completion, sizeof(completion)) == sizeof(completion));
	CHECK(completion.request_id == request.request_id && completion.status == 0 &&
	      completion.result == 42);
	close(duplicate);
}

int main(void)
{
	unsigned int rejected_total = 0;
	int trial;

	for (trial = 0; trial < TRIALS; trial++)
		rejected_total += run_trial(0x5eed0000U + (unsigned int)trial);
	shared_dup_lifetime();
	printf("test_concurrent: PASS trials=%d submitters=%d readers=%d clients=2 "
	       "requests_per_trial=%d queue_capacity=%u "
	       "shared_accepted=%d shared_completed=%d "
	       "independent_accepted=%d independent_completed=%d "
	       "recovery_accepted=%d recovery_completed=%d "
	       "dup_lifetime_accepted=1 dup_lifetime_completed=1 rejected=%u "
	       "duplicates=0 missing=0 unexpected=0 seeds=0x%08x-0x%08x\n",
	       TRIALS, THREADS, THREADS, REQUESTS, VACCEL_QUEUE_CAPACITY,
	       TRIALS * REQUESTS, TRIALS * REQUESTS,
	       TRIALS, TRIALS, TRIALS, TRIALS, rejected_total, 0x5eed0000U,
	       0x5eed0000U + TRIALS - 1);
	return 0;
}
