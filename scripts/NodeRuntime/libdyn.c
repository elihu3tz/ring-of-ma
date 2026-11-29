#include <math.h>
#include <stdint.h>
uint32_t ma_dyn_abi(void) { return 1; }
int ma_dyn_sphere(double x, double y, double z, double out[3]) {
    if (!out || !isfinite(x) || !isfinite(y) || !isfinite(z)) return 1;
    const double pi = acos(-1.0), r = hypot(hypot(x,y),z);
    const double area = 4*pi*r*r, volume = area*r/3;
    if (!isfinite(r) || !isfinite(area) || !isfinite(volume)) return 2;
    out[0]=r; out[1]=area; out[2]=volume; return 0;
}
int ma_dyn_split(double volume, double out[3]) {
    if (!out || !isfinite(volume) || volume < 0) return 1;
    out[0]=volume/4; out[1]=volume-out[0]; out[2]=(out[0]+out[1])-volume; return 0;
}
/* R .C ABI: arguments are passed by address. */
void ma_dyn_r_abi(int *version) { *version=(int)ma_dyn_abi(); }
void ma_dyn_r_sphere(const double xyz[3], double out[3], int *status) {
    *status=ma_dyn_sphere(xyz[0],xyz[1],xyz[2],out);
}
void ma_dyn_r_split(const double *volume, double out[3], int *status) {
    *status=ma_dyn_split(*volume,out);
}
