/* A libc-free shell shared by the jwnix machine and Linux 0.01. */
static int call(int nr, int a, int b, int c)
{
    int result;
    __asm__ volatile("int $0x80" : "=a"(result) : "0"(nr), "b"(a), "c"(b), "d"(c) : "memory", "cc");
    return result;
}
#define ptr(p) ((int)(p))
static int len(const char *s) { int n=0; while (s[n]) ++n; return n; }
static void puts(const char *s) { call(4,1,ptr(s),len(s)); }
static int equal(const char *a, const char *b)
{
    while (*a && *a==*b) { ++a; ++b; }
    return *a==*b;
}
static void show(const char *path)
{
    char buf[96];
    int fd=call(5,ptr(path),0,0), n;
    if (fd<0) { puts("open failed\n"); return; }
    while ((n=call(3,fd,ptr(buf),sizeof buf))>0) call(4,1,ptr(buf),n);
    call(6,fd,0,0);
}
static void command(const char *path, const char *argument)
{
    const char *argv[]={path,argument,0};
    const char *env[]={0};
    int status=-1, child=call(2,0,0,0);
    if (child==0) {
        call(11,ptr(argv[0]),ptr(argv),ptr(env));
        call(1,127,0,0);
    }
    if (child < 0 || call(7,child,ptr(&status),0) != child) puts("child unavailable\n");
    else if (status == 0) puts("child exited 0\n");
    else if (status == (127 << 8)) puts("cannot execute command\n");
    else puts("child returned an error\n");
}
__attribute__((section(".entry"),noreturn)) void start(void)
{
    char line[96];
    puts("A shell from disk\n");
    for (;;) {
        int n;
        puts("ix$ ");
        n=call(3,0,ptr(line),sizeof(line)-1);
        if (n<=0) continue;
        while (n && (line[n-1]=='\n' || line[n-1]=='\r')) --n;
        line[n]=0;
        if (equal(line,"probe")) command("/bin/probe",0);
        else if (equal(line,"man")) command("/bin/man",0);
        else if (n>4 && line[0]=='m' && line[1]=='a' && line[2]=='n' && line[3]==' ')
            command("/bin/man",line+4);
        else if (line[0]=='/') {
            char *arg=line;
            while (*arg && *arg!=' ') ++arg;
            if (*arg) *arg++=0;
            command(line,*arg ? arg : 0);
        }
        else if (equal(line,"cat")) show("/hello");
        else if (n) puts("commands: cat, probe, man NAME, /path [word]\n");
    }
}
