#ifndef TASK_H
#define TASK_H
#include "frame.h"
extern unsigned active;
void task_pair(void);
void schedule(struct frame *f);
#endif
