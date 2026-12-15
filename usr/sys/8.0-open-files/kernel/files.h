#ifndef FILES_H
#define FILES_H
#include <types.h>
int file_open(const char *path);
int file_read(void *dst, unsigned n);
int file_close(void);
void files_fork(void);
#endif
