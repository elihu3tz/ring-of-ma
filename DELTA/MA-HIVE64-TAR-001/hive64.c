#include <stdint.h>
#include <inttypes.h>
#include <stdio.h>
#include <assert.h>

enum { CELLS=64, MEMBERS=1190, QUEENS=1 };
typedef struct { unsigned members,dot,idot,flip,flop; } Cell;
typedef struct {
    Cell cells[CELLS];
    uint64_t state, known;
    unsigned queen_cell;
} Hive;

static unsigned popcount(uint64_t x) {
    unsigned n=0;
    while(x){x &= x-1; ++n;}
    return n;
}

static Hive init(void) {
    Hive h={0};
    h.known=UINT64_MAX;
    h.queen_cell=0; /* local axial CORE (0,0), GitBee */
    unsigned id=0;
    for(unsigned c=0;c<CELLS;c++){
        Cell *p=&h.cells[c];
        p->members=MEMBERS/CELLS+(c<MEMBERS%CELLS);
        for(unsigned j=0;j<p->members;j++,id++){
            if(id%4==0)++p->dot;else ++p->idot;
            if(id%2==0)++p->flip;else ++p->flop;
        }
    }
    return h;
}

/* Each event mask marks cells receiving a single X transition.
   Unknown observation removes validity; it never means zero. */
static void step(Hive *h,uint64_t edge,uint64_t valid) {
    h->known &= valid;
    h->state = (h->state ^ (edge & valid)) & h->known;
}

/* Axial coordinates on an 8-by-8 hexagonal patch, open boundaries. */
static uint64_t neighbors(unsigned c){
    static const int dx[]={1,-1,0,0,1,-1};
    static const int dy[]={0,0,1,-1,-1,1};
    int x=c%8,y=c/8;
    uint64_t m=0;
    for(unsigned i=0;i<6;i++){
        int a=x+dx[i],b=y+dy[i];
        if(a>=0&&a<8&&b>=0&&b<8)m|=UINT64_C(1)<<(b*8+a);
    }
    return m;
}

int main(void){
    Hive h=init();
    unsigned total=0,dot=0,idot=0,flip=0,flop=0,heavy=0;
    for(unsigned i=0;i<CELLS;i++){
        Cell c=h.cells[i];
        total+=c.members;dot+=c.dot;idot+=c.idot;flip+=c.flip;flop+=c.flop;
        heavy+=c.members==19;
        assert(c.members==18||c.members==19);
        assert(c.dot+c.idot==c.members&&c.flip+c.flop==c.members);
        uint64_t n=neighbors(i);
        assert(!(n&(UINT64_C(1)<<i))&&popcount(n)<=6);
        for(unsigned j=0;j<CELLS;j++)if(n&(UINT64_C(1)<<j))assert(neighbors(j)&(UINT64_C(1)<<i));
    }
    assert(total==MEMBERS&&dot==298&&idot==892&&flip==595&&flop==595&&heavy==38);
    assert(h.queen_cell<CELLS && total+QUEENS==1191);
    uint64_t mask=UINT64_C(0xBEBBDE);
    step(&h,mask,UINT64_MAX);assert(h.state==mask);
    step(&h,mask,UINT64_MAX);assert(h.state==0);
    step(&h,UINT64_MAX,UINT64_MAX);
    assert(popcount(h.state)==64);
    step(&h,0,UINT64_MAX^UINT64_C(1));assert(!(h.known&1));
    printf("{\"cells\":%d,\"workers\":%u,\"queen\":\"GitBee\",\"queen_cell\":%u,\"membership\":%u,\"dot\":%u,\"idot\":%u,\"flip\":%u,\"flop\":%u,\"cells_19\":%u,\"cells_18\":%u,\"known_after_missing\":%u,\"status\":\"PASS\"}\n",CELLS,total,h.queen_cell,total+QUEENS,dot,idot,flip,flop,heavy,CELLS-heavy,popcount(h.known));
}
