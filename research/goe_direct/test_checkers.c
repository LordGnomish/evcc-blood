/* Does each checker find its mistake? Each of the three ways has to end with 99, and without a word it ends with 0. */
#include <limits.h>
#include <stdlib.h>
#include <string.h>

int main(int count, char **words) {
  volatile int big = INT_MAX;
  const char *way = count == 2 ? words[1] : "";
  char *volatile room = malloc(4);
  if (room == NULL) return 1;
  room[strcmp(way, "outside") == 0 ? 4 : 3] = 1;
  if (strcmp(way, "too big") == 0) big = big + count;
  for (int more = 0; more < 100 && strcmp(way, "lost") == 0; more++) room = malloc(4);
  free(room);
  return 0;
}
