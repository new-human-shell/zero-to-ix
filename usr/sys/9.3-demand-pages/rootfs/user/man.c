/* A manual page is an ordinary file. Topic names fit a Minix V1 directory entry. */
static int system_call(int number, int fd, void *buffer, int count)
{
    int result;
    __asm__ volatile("int $0x80" : "=a"(result)
        : "0"(number), "b"(fd), "c"(buffer), "d"(count) : "cc","memory");
    return result;
}
static int message(const char *text)
{
    int n = 0;
    while (text[n]) ++n;
    system_call(4, 1, (void *)text, n);
    return 1;
}
int manual(int argc, char **argv)
{
    char path[32] = "/usr/man/man1/";
    char block[96];
    int prefix = sizeof("/usr/man/man1/") - 1;
    if (argc != 2 || !argv[1][0]) return message("usage: man NAME\n");
    int i = 0;
    for (; argv[1][i]; ++i) {
        char c = argv[1][i];
        if (i >= 12 || c < 'a' || c > 'z') return message("invalid topic\n");
        path[prefix + i] = c;
    }
    path[prefix+i++] = '.';
    path[prefix+i++] = '1';
    path[prefix+i] = 0;
    int fd = system_call(5, (int)path, 0, 0);
    if (fd < 0) return message("no manual entry\n");
    int count;
    while ((count = system_call(3, fd, block, sizeof block)) > 0) {
        if (system_call(4, 1, block, count) != count) return 1;
    }
    system_call(6, fd, 0, 0);
    return count < 0;
}
