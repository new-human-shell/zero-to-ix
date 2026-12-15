/* A libc-free shell for Linux 0.01. Each command exercises a real kernel path. */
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
static void save(char *message)
{
    int fd=call(5,ptr("/note"),0100|01000|1,0644);
    if (fd<0) { puts("create failed\n"); return; }
    call(4,fd,ptr(message),len(message));
    call(4,fd,ptr("\n"),1);
    call(6,fd,0,0);
    call(36,0,0,0);
}
static void probe(void)
{
    const char *argv[]={"/bin/probe",0};
    const char *env[]={0};
    int status=-1, child=call(2,0,0,0);
    if (child==0) {
        call(11,ptr(argv[0]),ptr(argv),ptr(env));
        call(1,127,0,0);
    }
    if (child<0 || call(7,child,ptr(&status),0)!=child || status!=0) puts("exec failed\n");
    else puts("child exited 0\n");
}
static void pipe_demo(void)
{
    int fd[2], child, n, status;
    char bytes[40];
    const char *message="through the pipe\n";
    if (call(42,ptr(fd),0,0)<0) { puts("pipe failed\n"); return; }
    child=call(2,0,0,0);
    if (child==0) {
        call(6,fd[0],0,0);
        call(4,fd[1],ptr(message),len(message));
        call(1,0,0,0);
    }
    call(6,fd[1],0,0);
    if (child>0) {
        n=call(3,fd[0],ptr(bytes),sizeof bytes);
        if (n>0) call(4,1,ptr(bytes),n);
        call(7,child,ptr(&status),0);
    }
    call(6,fd[0],0,0);
}
__attribute__((section(".entry"),noreturn)) void start(void)
{
    char line[96];
    puts("Volume One shell\n");
    for (;;) {
        int n;
        puts("v1$ ");
        n=call(3,0,ptr(line),sizeof(line)-1);
        if (n<=0) continue;
        while (n && (line[n-1]=='\n' || line[n-1]=='\r')) --n;
        line[n]=0;
        if (equal(line,"probe")) probe();
        else if (equal(line,"cat")) show("/hello");
        else if (equal(line,"read")) { puts("note: "); show("/note"); }
        else if (equal(line,"pipe")) pipe_demo();
        else if (n>=5 && line[0]=='s' && line[1]=='a' && line[2]=='v' && line[3]=='e' && line[4]==' ') save(line+5);
        else if (n) puts("commands: probe, cat, pipe, save TEXT, read\n");
    }
}
