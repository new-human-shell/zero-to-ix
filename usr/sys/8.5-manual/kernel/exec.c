#include "exec.h"
#include "minix.h"
#include "pages.h"
#include "user.h"

struct executable { u32 magic, text, data, bss, syms, entry, trsize, drsize; };
static u8 loaded[PAGE_SIZE];

/* exec consumes pointers into the old image. Save a small, explicit argument
 * budget before replacing it. Offsets here are relative to the user segment. */
#define ARG_COUNT 4
#define ARG_LENGTH 64
static char arguments[ARG_COUNT][ARG_LENGTH];
static int collect_args(u32 vector)
{
    const u32 limit = USER_TOP - USER_BASE;
    if (!vector) return 0;
    for (unsigned n=0; n<=ARG_COUNT; ++n) {
        if (vector > limit - sizeof(u32)) return -14;
        u32 string = *(const u32 *)user_address(vector);
        if (!string) return n;
        if (n == ARG_COUNT) return -7;
        unsigned i=0;
        for (;;) {
            if (string >= limit) return -14;
            if (i == ARG_LENGTH) return -7;
            char c = *(const char *)user_address(string++);
            arguments[n][i++] = c;
            if (!c) break;
        }
        vector += sizeof(u32);
    }
    return -7;
}

/* Linux 0.01 create_tables puts argc, argv and envp at entry ESP. */
static u32 user_stack(u8 *dst, int count)
{
    u32 at = USER_TOP - USER_BASE;
    u32 pointers[ARG_COUNT];
    for (int n=count-1; n>=0; --n) {
        unsigned size=1;
        while (arguments[n][size-1]) ++size;
        at -= size;
        pointers[n] = at;
        for (unsigned i=0; i<size; ++i) dst[at+i] = arguments[n][i];
    }
    at = (at & ~3u) - sizeof(u32)*(count+5);
    u32 *stack = (u32 *)(dst+at);
    stack[0]=count;
    stack[1]=at+3*sizeof(u32);
    stack[2]=at+(count+4)*sizeof(u32);
    for (int n=0; n<count; ++n) stack[3+n]=pointers[n];
    stack[3+count]=0;
    stack[4+count]=0;
    return at;
}

int image_exec(struct frame *f, const char *path, u32 argv)
{
    struct disk_inode ino;
    struct executable h;
    if (disk_lookup(path, &ino)) return -2;
    if ((ino.mode & 0170000) != 0100000 || !(ino.mode & 0111)) return -13;
    if (disk_read(&ino, 0, &h, sizeof h) != sizeof h || h.magic != 0413 ||
        h.trsize || h.drsize || h.text > PAGE_SIZE || h.data > PAGE_SIZE - h.text ||
        h.bss > PAGE_SIZE - h.text - h.data || h.entry >= h.text) return -8;
    unsigned n = h.text + h.data;
    if (disk_read(&ino, 1024, loaded, n) != (int)n) return -8;

    int argc = collect_args(argv);
    if (argc < 0) return argc;

    /* Commit only after a complete successful read. */
    if (!user_write_prepare(USER_BASE, USER_TOP - USER_BASE)) return -14;
    u8 *dst = (u8 *)USER_BASE;
    for (unsigned i=0; i < USER_TOP - USER_BASE; ++i) dst[i] = i < n ? loaded[i] : 0;
    f->eip = h.entry;
    f->useresp = user_stack(dst, argc);
    f->flags = 0x202;
    return 0;
}
