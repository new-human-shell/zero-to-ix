#ifndef TASK_H
#define TASK_H
#include "frame.h"
extern unsigned active;
int task_fork(struct frame *f);
void task_exit(struct frame *f);
void task_wait(struct frame *f);
void schedule(struct frame *f);
#endif
