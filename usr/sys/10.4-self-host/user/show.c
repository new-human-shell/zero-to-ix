#include <stdio.h>

extern int cell(int, int);

int main(void)
{
        printf("row two, column seven = %d\n", cell(2, 7));
        return 0;
}
