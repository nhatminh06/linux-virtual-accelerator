# Driver ownership and locking model

This audit describes the implementation in `driver/vaccel.c`. M4 and M5 added
qualification coverage; the current executable candidate and limits are in the
[qualification matrix](qualification.md).

## Ownership

- `vaccel_client` belongs to one open file description. `open` allocates it and
  initializes its kref, mutex, completion wait queue, and zeroed ring. Duplicated
  descriptors refer to that same file description and client.
- The file's initial kref is released in `release`. Every accepted command takes
  another client reference before it enters the global queue. The worker drops
  that reference after publishing the completion or accounting for a closing
  client, so close can race safely with queued work.
- Each `vaccel_command` is allocated before queue ownership transfers. A rejected
  command is freed on the submit path. An accepted command is owned by the global
  FIFO, then the worker, which frees it after processing.
- The global FIFO owns pointers to accepted commands. The per-client completion
  ring owns completed records until a successful `read` copies each record to
  userspace. `outstanding` reserves ring capacity at acceptance and decreases on
  read, or when a completion is discarded for a closing client.

## Locks and wakeups

- `client->lock` protects `closing`, `head`, `tail`, `count`, and `outstanding`.
  The global `command_lock` protects the command FIFO indices/count and entries.
- Submit acquires the client mutex before the global spinlock. The worker removes
  work under the spinlock, releases it, and only then acquires the client mutex.
  There is no nested reverse acquisition.
- `command_wait` wakes the worker after enqueue. `completion_wait` wakes poll/read
  waiters after completion publication and when release marks a client closing.
  `poll` registers before checking `count` under the mutex.
- Module teardown deregisters the device and stops the worker; `kthread_stop`
  allows it to drain accepted commands before module state disappears.

## User copies and failures

- Submit copies the request in before validating it and copies the assigned ID
  out before taking ownership. Allocation, client-capacity, or global-capacity
  failures free the command and do not increment `outstanding` or enqueue it.
  An ID may be consumed even if copy-out or later admission fails; IDs are unique,
  not a gap-free count of accepted requests.
- Synchronous add copies in, computes with checked signed addition, then copies
  the result out. Invalid addresses return `EFAULT`; overflow returns `ERANGE`.
- Read rejects undersized or non-record-multiple buffers. It keeps the client
  mutex while copying and removes a completion only after that record copies
  successfully. A first-record copy fault returns `EFAULT` and leaves it queued;
  after earlier records were copied, it returns that byte count and leaves the
  faulting and later records queued for retry. Userspace memory can be partially
  modified by a faulting `copy_to_user`, so retry must use a valid destination.

M4 tests verify invalid submit and synchronous ioctl pointers, failed completion
copy followed by exactly-once retry, multiple readers on a shared description,
duplicate descriptor lifetime, close with pending work, and client isolation.
