#include <errno.h>
#include <fcntl.h>
#include <sched.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/mount.h>
#include <sys/reboot.h>
#include <sys/stat.h>
#include <sys/syscall.h>
#include <sys/utsname.h>
#include <sys/wait.h>
#include <unistd.h>

static int failures;
static int instrumented;
static int kcsan_profile;

static int read_value(const char *path, const char *key)
{
	char buffer[4096], needle[64], *value;
	int fd = open(path, O_RDONLY);
	ssize_t length;
	if (fd < 0)
		return -1;
	length = read(fd, buffer, sizeof(buffer) - 1);
	close(fd);
	if (length <= 0)
		return -1;
	buffer[length] = '\0';
	snprintf(needle, sizeof(needle), "%s:", key);
	value = strstr(buffer, needle);
	return value ? atoi(value + strlen(needle)) : -1;
}

static void kcsan_marker(const char *marker)
{
	int enabled = read_value("/sys/kernel/debug/kcsan", "enabled");
	int races = read_value("/sys/kernel/debug/kcsan", "data_races");
	int reports = read_value("/sys/kernel/debug/kcsan", "report_races");
	if (kcsan_profile)
		printf("%s enabled=%d data_races=%d report_races=%d\n", marker, enabled, races, reports);
}

static int debugfs_file(const char *path)
{
	struct stat st;

	return stat(path, &st) == 0 && S_ISREG(st.st_mode);
}

static void result(const char *name, int passed)
{
	printf("VACCEL_RESULT %s %s\n", name, passed ? "PASS" : "FAIL");
	if (!passed)
		failures++;
}

static int module_load(const char *parameters)
{
	int fd = open("/vaccel/vaccel.ko", O_RDONLY | O_CLOEXEC);
	int ret;

	if (fd < 0)
		return -1;
	ret = syscall(SYS_finit_module, fd, parameters, 0);
	close(fd);
	return ret;
}

static int module_unload(void)
{
	return syscall(SYS_delete_module, "vaccel", O_NONBLOCK);
}

static int lockdep_debug_locks(void)
{
	char buffer[4096], *state;
	int fd = open("/proc/lockdep_stats", O_RDONLY);
	ssize_t length;
	if (fd < 0)
		return -1;
	length = read(fd, buffer, sizeof(buffer) - 1);
	close(fd);
	if (length <= 0)
		return -1;
	buffer[length] = '\0';
	state = strstr(buffer, "debug_locks:");
	return state ? atoi(state + sizeof("debug_locks:") - 1) : -1;
}

static int run(const char *program, char *const argv[], const char *output)
{
	pid_t child = fork();
	int status;

	if (child == 0) {
		if (output) {
			int fd = open(output, O_WRONLY | O_CREAT | O_TRUNC, 0644);
			if (fd < 0 || dup2(fd, STDOUT_FILENO) < 0)
				_exit(126);
			close(fd);
		}
		execv(program, argv);
		_exit(127);
	}
	if (child < 0 || waitpid(child, &status, 0) != child)
		return -1;
	return WIFEXITED(status) ? WEXITSTATUS(status) : 128;
}

static pid_t start_benchmark(const char *output, const char *depth)
{
	pid_t child = fork();

	if (child == 0) {
		int fd = open(output, O_WRONLY | O_CREAT | O_TRUNC, 0644);
		char *const argv[] = { "/vaccel/vaccel_bench", "1000", (char *)depth, NULL };
		if (fd < 0 || dup2(fd, STDOUT_FILENO) < 0)
			_exit(126);
		close(fd);
		execv(argv[0], argv);
		_exit(127);
	}
	return child;
}

static void run_fault_scenario(const char *scenario)
{
	char *const argv[] = { "/vaccel/test_fault_injection", (char *)scenario, NULL };
	int failures = 0, debug_locks;
	if (module_load("worker_delay_ms=100")) {
		printf("VACCEL_FAULT_STEP module_load=FAIL\n");
		failures++;
	} else {
		printf("VACCEL_FAULT_STEP module_load=PASS\n");
		if (run(argv[0], argv, NULL)) {
			printf("VACCEL_FAULT_STEP scenario=FAIL\n");
			failures++;
		} else {
			printf("VACCEL_FAULT_STEP scenario=PASS\n");
		}
		if (module_unload() || module_load("") || module_unload()) {
			printf("VACCEL_FAULT_STEP lifecycle=FAIL\n");
			failures++;
		} else {
			printf("VACCEL_FAULT_STEP lifecycle=PASS\n");
		}
	}
	debug_locks = lockdep_debug_locks();
	printf("VACCEL_INSTRUMENTATION_FINAL lockdep_debug_locks=%d\n", debug_locks);
	if (instrumented && debug_locks != 1)
		failures++;
	printf("VACCEL_FAULT_FINAL %s failures=%d\n", failures ? "FAIL" : "PASS", failures);
	sync();
	reboot(RB_POWER_OFF);
}

static int emit_file(const char *path)
{
	char buffer[16384];
	ssize_t bytes;
	int fd = open(path, O_RDONLY);

	if (fd < 0) {
		perror(path);
		return -1;
	}
	printf("VACCEL_ARTIFACT_BEGIN %s\n", path);
	while ((bytes = read(fd, buffer, sizeof(buffer))) > 0) {
		if (write(STDOUT_FILENO, buffer, (size_t)bytes) != bytes) {
			close(fd);
			return -1;
		}
	}
	close(fd);
	printf("VACCEL_ARTIFACT_END %s\n", path);
	return bytes < 0 ? -1 : 0;
}

int main(void)
{
	static const char *tests[] = {
		"test_basic", "test_async", "test_concurrent", "test_invalid",
		"test_compat32", "test_copy_fault",
	};
	static const char *depths[] = { "1", "8", "32", "64" };
	char profile[32] = "ordinary";
	struct utsname uts;
	char path[128], output[128];
	int i, trial, status;
	pid_t first, second;

	setvbuf(stdout, NULL, _IONBF, 0);
	{
		int fd = open("/vaccel/profile", O_RDONLY);
		ssize_t n = fd >= 0 ? read(fd, profile, sizeof(profile) - 1) : -1;
		if (fd >= 0) close(fd);
		if (n > 0) { while (n > 0 && (profile[n - 1] == '\n' || profile[n - 1] == '\r')) profile[--n] = '\0'; }
	}
	instrumented = !strcmp(profile, "kernel-a") || getenv("VACCEL_INSTRUMENTED") != NULL || access("/vaccel/instrumented", F_OK) == 0;
	kcsan_profile = !strcmp(profile, "kernel-b");
	printf("VACCEL_PROFILE %s\n", profile);
	mkdir("/proc", 0755); mkdir("/sys", 0755); mkdir("/dev", 0755); mkdir("/tmp", 01777); mkdir("/sys/kernel", 0755); mkdir("/sys/kernel/debug", 0755);
	if (mount("proc", "/proc", "proc", 0, NULL) ||
	    mount("sysfs", "/sys", "sysfs", 0, NULL) ||
	    ((instrumented || kcsan_profile) && mount("debugfs", "/sys/kernel/debug", "debugfs", 0, NULL)) ||
	    mount("devtmpfs", "/dev", "devtmpfs", 0, NULL)) {
		perror("mount");
		return 1;
	}
	if (kcsan_profile) {
		printf("VACCEL_KCSAN enabled=%d online_cpus=%ld setup_watchpoints=%d data_races=%d report_races=%d\n",
		       read_value("/sys/kernel/debug/kcsan", "enabled"), sysconf(_SC_NPROCESSORS_ONLN),
		       read_value("/sys/kernel/debug/kcsan", "setup_watchpoints"),
		       read_value("/sys/kernel/debug/kcsan", "data_races"),
		       read_value("/sys/kernel/debug/kcsan", "report_races"));
	}
	uname(&uts);
	printf("VACCEL_GUEST_UNAME %s %s %s\n", uts.sysname, uts.release, uts.machine);
	{
		int mounted = 0, fd, debug_locks = lockdep_debug_locks();
		char mounts[4096];

		fd = open("/proc/mounts", O_RDONLY);
		if (fd >= 0) {
			ssize_t n = read(fd, mounts, sizeof(mounts) - 1);
			close(fd);
			if (n > 0) {
				mounts[n] = '\0';
				mounted = strstr(mounts, " /sys/kernel/debug debugfs ") != NULL;
			}
		}
		printf("VACCEL_INSTRUMENTATION mode=%s debugfs=%s kasan=%s lockdep=%s "
		       "lockdep_debug_locks=%d fault_injection=%s failslab=%s fail_page_alloc=%s fail_function=%s "
		       "lockdep_stats=%s\n",
		       instrumented ? "instrumented" : "ordinary",
		       mounted ? "mounted" : "unavailable",
		       instrumented ? "boot-log-required" : "unavailable",
		       access("/proc/lockdep", F_OK) == 0 && debug_locks == 1 ? "active" : "unavailable",
		       debug_locks,
		       debugfs_file("/sys/kernel/debug/failslab/probability") && debugfs_file("/sys/kernel/debug/fail_page_alloc/probability") ? "available" : "unavailable",
		       debugfs_file("/sys/kernel/debug/failslab/probability") ? "available" : "unavailable",
		       debugfs_file("/sys/kernel/debug/fail_page_alloc/probability") ? "available" : "unavailable",
		       debugfs_file("/sys/kernel/debug/fail_function/injectable") ? "available" : "unavailable",
		       access("/proc/lockdep_stats", F_OK) == 0 ? "available" : "unavailable");
	}
	if (access("/vaccel/fault-client", F_OK) == 0) {
		run_fault_scenario("client");
		return 0;
	}
	if (access("/vaccel/fault-command", F_OK) == 0) {
		run_fault_scenario("command");
		return 0;
	}

	result("module_load", module_load("") == 0);
	result("device_node", access("/dev/vaccel", R_OK | W_OK) == 0);
	for (i = 0; i < (int)(sizeof(tests) / sizeof(tests[0])); i++) {
		snprintf(path, sizeof(path), "/vaccel/%s", tests[i]);
		char *const argv[] = { path, NULL };
		result(tests[i], run(path, argv, NULL) == 0);
	}
	result("module_unload", module_unload() == 0);

	result("delayed_module_load", module_load("worker_delay_ms=20") == 0);
	{
		char *const argv[] = { "/vaccel/test_saturation", NULL };
		result("test_saturation", run(argv[0], argv, NULL) == 0);
	}
	result("delayed_module_unload", module_unload() == 0);

	for (i = 0; i < 20; i++)
		if (module_load("") || module_unload())
			break;
	result("load_unload_20", i == 20);

	if (!failures) {
		int loaded = module_load("") == 0;

		result("benchmark_module_load", loaded);
		if (!loaded)
			goto emit_artifacts;
		for (trial = 1; trial <= 3; trial++) {
			for (i = 0; i < (int)(sizeof(depths) / sizeof(depths[0])); i++) {
				snprintf(output, sizeof(output), "/tmp/depth%s-trial%d.csv", depths[i], trial);
				char *const argv[] = { "/vaccel/vaccel_bench", "1000", (char *)depths[i], NULL };
				result("benchmark", run(argv[0], argv, output) == 0);
			}
		}
		first = start_benchmark("/tmp/multiclient-1.csv", "32");
		second = start_benchmark("/tmp/multiclient-2.csv", "32");
		result("benchmark_multiclient_1", waitpid(first, &status, 0) == first && WIFEXITED(status) && !WEXITSTATUS(status));
		result("benchmark_multiclient_2", waitpid(second, &status, 0) == second && WIFEXITED(status) && !WEXITSTATUS(status));
		result("benchmark_module_unload", module_unload() == 0);
	}

emit_artifacts:
	for (trial = 1; trial <= 3; trial++)
		for (i = 0; i < (int)(sizeof(depths) / sizeof(depths[0])); i++) {
			snprintf(output, sizeof(output), "/tmp/depth%s-trial%d.csv", depths[i], trial);
			if (emit_file(output))
				failures++;
		}
	if (emit_file("/tmp/multiclient-1.csv"))
		failures++;
	if (emit_file("/tmp/multiclient-2.csv"))
		failures++;
	if (instrumented) {
		int debug_locks = lockdep_debug_locks();
		printf("VACCEL_INSTRUMENTATION_FINAL lockdep_debug_locks=%d\n", debug_locks);
		if (debug_locks != 1)
			failures++;
	}
	kcsan_marker("VACCEL_KCSAN_FINAL");
	printf("VACCEL_FINAL %s failures=%d\n", failures ? "FAIL" : "PASS", failures);
	sync();
	reboot(RB_POWER_OFF);
	return failures ? 1 : 0;
}
