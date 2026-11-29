#include <stdint.h>
/* Validity is separate from the bit. State is explicit, no hidden globals. */
uint8_t gate_tick(uint8_t q, uint8_t valid, uint8_t edge) {
    if (!valid) return 2;
    return (q & 1u) ^ (edge != 0);
}
