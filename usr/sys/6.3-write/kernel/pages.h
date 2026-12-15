#ifndef PAGES_H
#define PAGES_H
#include <types.h>
#define PAGE_SIZE 4096u
#define PRESENT 1u
#define WRITABLE 2u
#define USER 4u
#define DIRECTORY ((u32 *)0x20000)
#define LOW_TABLE ((u32 *)0x21000)
void pages_prepare(void);
void pages_enable(void);
void pages_alias(void);
void pages_demand(void);
#endif
