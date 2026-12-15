show: show.o cell.o
	gcc -o show show.o cell.o
show.o: show.c
	gcc -O -c show.c
cell.o: cell.c width.h
	gcc -O -c cell.c
