/*
 * ix adapter for the JWNIX 80 by 25 cell renderer.
 * The original renderer draws hardware cursor updates in cursor_draw.
 * This device exposes its backing cells; it does not own the VGA controller.
 */
#include <linux/fs.h>
#include <linux/init.h>
#include <linux/miscdevice.h>
#include <linux/mutex.h>
#include <linux/uaccess.h>

#define VGA_WIDTH 80
#define VGA_HEIGHT 25
#define BS 8
#define TAB 9
#define LF 10
#define COLOR(term) (term->fg_color | term->bg_color << 4)

static u16 screen[VGA_WIDTH * VGA_HEIGHT];
static struct {
    u8 fg_color, bg_color;
    u16 *buffer;
    u32 row, col;
} terminal_state = { .fg_color = 7, .buffer = screen }, *term = &terminal_state;

static DEFINE_MUTEX(screen_lock);
static void cursor_draw(void) {}

/* Static declarations keep the original function bodies private to this file. */
static u16 make_vgaentry(u8 character);
static void terminal_initialize(void);
static void terminal_putentryat(unsigned char c, unsigned int x, unsigned int y);
static void terminal_putchar(unsigned char c);
#include "jwnix-terminal.inc"

static ssize_t screen_read(struct file *file, char __user *out, size_t count,
                           loff_t *position)
{
    ssize_t result;

    mutex_lock(&screen_lock);
    result = simple_read_from_buffer(out, count, position, screen, sizeof(screen));
    mutex_unlock(&screen_lock);
    return result;
}

static ssize_t screen_write(struct file *file, const char __user *in, size_t count,
                            loff_t *position)
{
    u8 bytes[256];
    size_t done = 0;

    while (done < count) {
        size_t i, n = min(count - done, sizeof(bytes));
        if (copy_from_user(bytes, in + done, n))
            return done ? (ssize_t)done : -EFAULT;
        mutex_lock(&screen_lock);
        for (i = 0; i < n; ++i) {
            if (bytes[i] == '\f') {
                term->row = term->col = 0;
                terminal_initialize();
            } else {
                terminal_putchar(bytes[i]);
            }
        }
        mutex_unlock(&screen_lock);
        done += n;
    }
    return done;
}

static loff_t screen_seek(struct file *file, loff_t offset, int whence)
{
    return fixed_size_llseek(file, offset, whence, sizeof(screen));
}

static const struct file_operations screen_operations = {
    .owner = THIS_MODULE,
    .read = screen_read,
    .write = screen_write,
    .llseek = screen_seek,
};

static struct miscdevice screen_device = {
    .minor = MISC_DYNAMIC_MINOR,
    .name = "jwnix",
    .fops = &screen_operations,
    .mode = 0600,
};

static int __init screen_init(void)
{
    terminal_initialize();
    return misc_register(&screen_device);
}
device_initcall(screen_init);
