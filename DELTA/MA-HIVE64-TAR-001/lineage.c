#include <assert.h>
#include <stdint.h>
#include <inttypes.h>
#include <stdio.h>
enum { N=35, CELLS=64, PAIRS=N*(N-1)/2, WORKERS=2*PAIRS };
#define FULL ((UINT64_C(1)<<N)-1)
static unsigned popcount(uint64_t n){unsigned k=0;for(;n;n&=n-1)++k;return k;}
static unsigned cell_for(unsigned id){
    unsigned offset=0;
    for(unsigned c=0;c<CELLS;c++){
        offset+=WORKERS/CELLS+(c<WORKERS%CELLS);
        if(id<offset)return c;
    }
    assert(0);return 0;
}
int main(void){
    unsigned rank=0, occupancy[CELLS]={0};
    uint64_t masks[WORKERS];
    puts("{\"id\":\"GitBee\",\"role\":\"queen\",\"parent\":null,\"cell\":0}");
    for(unsigned i=0;i<N;i++)for(unsigned j=i+1;j<N;j++){
        uint64_t pair=(UINT64_C(1)<<i)|(UINT64_C(1)<<j);
        uint64_t mirror=FULL^pair;
        assert(popcount(pair)==2&&popcount(mirror)==33);
        assert((pair&mirror)==0&&(pair|mirror)==FULL);
        for(unsigned side=0;side<2;side++){
            unsigned id=2*rank+side,cell=cell_for(id);
            uint64_t mask=side?mirror:pair;
            masks[id]=mask;occupancy[cell]++;
            printf("{\"id\":\"GitBee/%s/%03u\",\"parent\":\"GitBee\",\"row\":35,\"k\":%u,\"mirror_rank\":%u,\"mask\":\"0x%09" PRIx64 "\",\"cell\":%u,\"pair\":[%u,%u]}\n",side?"FLOP":"FLIP",rank,side?33:2,rank,mask,cell,i,j);
        }
        rank++;
    }
    assert(rank==595);
    for(unsigned i=0;i<WORKERS;i++)for(unsigned j=0;j<i;j++)assert(masks[i]!=masks[j]);
    for(unsigned c=0;c<CELLS;c++)assert(occupancy[c]==(c<38?19u:18u));
    fprintf(stderr,"ASSERT PASCAL=595:595 QUEEN=1 MEMBERSHIP=1191 UNIQUE=1190 CELLS=64 PASS\n");
    return 0;
}
