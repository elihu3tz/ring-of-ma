#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>
#include <errno.h>
#include <float.h>

extern uint32_t geometry(const double xyz[3], double out[13]);
extern const unsigned char replacement_id[3];
static const double PI=3.14159265358979323846;
static int valid(double x){return isfinite(x)&&fabs(x)<=1e50;}
static int close_to(double a,double b){return isfinite(a)&&isfinite(b)&&fabs(a-b)<=1e-12*fmax(1.0,fabs(b));}
static int test_case(double x,double y,double z){
    double p[3]={x,y,z},a[13],r=hypot(hypot(x,y),z),rho=hypot(x,y);
    uint32_t flags=geometry(p,a),expected=(rho==0?1u:0u)|(r==0?2u:0u);
    double r2=r*r,r3=r2*r,r4=r3*r;
    double ref[13]={r,atan2(y,x),atan2(rho,z),4*PI*r2,4*PI*r3/3,
      2*PI*PI*r2,PI*PI*r3/2,24*r2,8*r3,64*r3,16*r4,2*PI*PI*r3,PI*PI*r4/2};
    if(flags!=expected)return 0;
    for(int i=0;i<13;i++){
      if((i==1&&(flags&1))||(i==2&&(flags&2))){if(!isnan(a[i]))return 0;}
      else if(!close_to(a[i],ref[i]))return 0;
    }
    if(r>0 && (!close_to(a[3]/a[7],PI/6)||!close_to(a[4]/a[8],PI/6)||
        !close_to(a[11]/a[9],PI*PI/32)||!close_to(a[12]/a[10],PI*PI/32)))return 0;
    return 1;
}
static int selftest(void){
    double cases[][3]={{3,4,0},{-3,-4,2},{0,0,0},{0,0,5},{0,0,-5},{1,2,3}};
    for(size_t i=0;i<sizeof(cases)/sizeof(cases[0]);i++)
        if(!test_case(cases[i][0],cases[i][1],cases[i][2])){
          fprintf(stderr,"FAIL case %zu\n",i);return 1;
        }
    if(replacement_id[0]!=0xef||replacement_id[1]!=0xbf||replacement_id[2]!=0xbd)return 1;
    puts("PASS 6/6 geometry cases, undefined-angle flags, similarity ratios, U+FFFD bytes");
    return 0;
}
static int parse(const char*s,double*v){
    char*e;errno=0;*v=strtod(s,&e);
    return errno==0&&e!=s&&*e==0&&valid(*v);
}
int main(int argc,char**argv){
    if(argc==2&&!strcmp(argv[1],"--test"))return selftest();
    double p[3]={3,4,0},a[13];
    if(argc!=1&&(argc!=4||!parse(argv[1],&p[0])||!parse(argv[2],&p[1])||!parse(argv[3],&p[2]))){
      fputs("Usage: the_thing [x y z] | --test (finite coordinates, abs <= 1e50)\n",stderr);return 2;
    }
    uint32_t flags=geometry(p,a);
    const char*names[]={"r","azimuth_rad","inclination_rad","sphere_area","sphere_volume","torus_area","torus_volume","cube_area","cube_volume","hypercube_boundary_3d","hypercube_volume_4d","ball4_boundary_3d","ball4_volume_4d"};
    printf("THE THING | Cartesian -> spherical -> geometry\n");
    for(int i=0;i<13;i++){
       if(isnan(a[i]))printf("%-24s NULL\n",names[i]);else printf("%-24s %.15g\n",names[i],a[i]);
    }
    printf("status_flags=%u | replacement UTF-8=%02X %02X %02X\n",flags,replacement_id[0],replacement_id[1],replacement_id[2]);
    return 0;
}
