#ifndef TASK_H
#define TASK_H
#include "frame.h"
extern unsigned active;
int task_fork(struct frame *f);
void schedule(struct frame *f);
#endif
