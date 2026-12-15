/* Book fixture. A single offline Responses request on the guest loopback interface. */
#include <arpa/inet.h>
#include <errno.h>
#include <stdio.h>
#include <signal.h>
#include <sys/prctl.h>
#include <stdlib.h>
#include <string.h>
#include <strings.h>
#include <sys/socket.h>
#include <unistd.h>

static char request[1024*1024];

int main(int argc, char **argv)
{
    if (argc < 2) { fputs("usage: ix-loopback CLIENT [ARGUMENT ...]\n", stderr); return 1; }
    int listener = socket(AF_INET, SOCK_STREAM, 0), reuse = 1;
    struct sockaddr_in address = { .sin_family = AF_INET, .sin_port = htons(18081), .sin_addr.s_addr = htonl(INADDR_LOOPBACK) };
    if (listener < 0 || setsockopt(listener,SOL_SOCKET,SO_REUSEADDR,&reuse,sizeof(reuse)) || bind(listener,(struct sockaddr *)&address,sizeof(address)) || listen(listener,1)) { perror("loopback listener"); return 1; }
    /* Bind before starting the client. The child serves one request while its
       parent becomes the real Codex process. Both retain the same transcript. */
    pid_t parent = getpid();
    pid_t server = fork();
    if (server < 0) { perror("fork"); return 1; }
    if (server != 0) {
        close(listener);
        execvp(argv[1], argv + 1);
        perror(argv[1]);
        return 1;
    }
    if (prctl(PR_SET_PDEATHSIG, SIGTERM) < 0 || getppid() != parent) return 1;
    alarm(120);
    int client = accept(listener,NULL,NULL);
    if (client < 0) return 2;
    size_t used = 0, length = 0;
    char *body = NULL;
    while (used < sizeof(request)-1) {
        ssize_t n = read(client,request+used,sizeof(request)-1-used);
        if (n<=0) return 3;
        used += n;
        if (!body && (body=strstr(request,"\r\n\r\n"))) {
            char *p;
            for (p=request; p<body; p+=2) {
                if (!strncasecmp(p,"Content-Length:",15)) { length=strtoul(p+15,NULL,10); break; }
                p=strstr(p,"\r\n"); if (!p) return 4;
            }
            body += 4;
        }
        if (body && (size_t)(request+used-body)>=length) break;
    }
    if (strncmp(request,"POST /v1/responses HTTP/1.1\r\n",29) || !body || !length || !strstr(body,"VOLUME3-REQUEST")) {
        fprintf(stderr,"invalid request at %.38s (%zu body bytes)\n",request,length);return 5;
    }
    puts("received VOLUME3-REQUEST on loopback");
    if (fflush(stdout)!=0) return 6;
    FILE *out=fdopen(client,"w");
    fprintf(out,"HTTP/1.1 200 OK\r\nContent-Type: text/event-stream\r\nConnection: close\r\n\r\n");
    fputs("event: response.created\ndata: {\"type\":\"response.created\",\"response\":{\"id\":\"resp-book\"}}\n\n",out);
    fputs("event: response.output_item.added\ndata: {\"type\":\"response.output_item.added\",\"output_index\":0,\"item\":{\"type\":\"message\",\"id\":\"msg-book\",\"role\":\"assistant\",\"content\":[]}}\n\n",out);
    fputs("event: response.output_text.delta\ndata: {\"type\":\"response.output_text.delta\",\"output_index\":0,\"item_id\":\"msg-book\",\"content_index\":0,\"delta\":\"VOLUME3-ANSWER\"}\n\n",out);
    fputs("event: response.output_item.done\ndata: {\"type\":\"response.output_item.done\",\"output_index\":0,\"item\":{\"type\":\"message\",\"id\":\"msg-book\",\"role\":\"assistant\",\"content\":[{\"type\":\"output_text\",\"text\":\"VOLUME3-ANSWER\"}]}}\n\n",out);
    fputs("event: response.completed\ndata: {\"type\":\"response.completed\",\"response\":{\"id\":\"resp-book\",\"status\":\"completed\",\"output\":[]}}\n\n",out);
    if (fclose(out)!=0) return 6;
    close(listener);return 0;
}
