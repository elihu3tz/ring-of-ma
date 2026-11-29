/* THE THING — x86-64, GNU Intel syntax, SysV and Win64.
   All IEEE-754 constants are explicit little-endian bytes.
   uint32_t geometry(const double xyz[3], double out[13]);
   finite, magnitude-limited inputs; use C front-end validation. */
.intel_syntax noprefix
#ifdef _WIN32
.section .rdata,"dr"
#else
.section .rodata
#endif
.globl replacement_id
replacement_id: .byte 0xef,0xbf,0xbd
.p2align 3
pi_id:    .byte 0x18,0x2d,0x44,0x54,0xfb,0x21,0x09,0x40
two_id:   .byte 0,0,0,0,0,0,0,0x40
three_id: .byte 0,0,0,0,0,0,0x08,0x40
four_id:  .byte 0,0,0,0,0,0,0x10,0x40
six_id:   .byte 0,0,0,0,0,0,0x18,0x40
eight_id: .byte 0,0,0,0,0,0,0x20,0x40
zero_id:  .byte 0,0,0,0,0,0,0,0
nan_id:   .byte 0,0,0,0,0,0,0xf8,0x7f

.text
.globl geometry
#ifndef _WIN32
.type geometry,@function
#endif
geometry:
#ifdef _WIN32
    mov r10, rcx
    mov r11, rdx
#else
    mov r10, rdi
    mov r11, rsi
#endif
    sub rsp, 56
    movsd xmm0, QWORD PTR [r10]
    movsd xmm1, QWORD PTR [r10+8]
    movsd xmm2, QWORD PTR [r10+16]
    movsd QWORD PTR [rsp], xmm0
    movsd QWORD PTR [rsp+8], xmm1
    movsd QWORD PTR [rsp+16], xmm2
    xor eax, eax
    mulsd xmm0,xmm0
    mulsd xmm1,xmm1
    mulsd xmm2,xmm2
    addsd xmm0,xmm1
    movsd xmm3,xmm0
    sqrtsd xmm3,xmm3
    movsd QWORD PTR [rsp+24],xmm3
    addsd xmm0,xmm2
    sqrtsd xmm4,xmm0
    movsd QWORD PTR [r11],xmm4

    /* azimuth = atan2(y,x); polar inclination = atan2(rho,z) */
    ucomisd xmm3,QWORD PTR [rip+zero_id]
    je undefined_phi
    fld QWORD PTR [rsp+8]
    fld QWORD PTR [rsp]
    fpatan
    fstp QWORD PTR [r11+8]
    jmp polar_theta
undefined_phi:
    movsd xmm0,QWORD PTR [rip+nan_id]
    movsd QWORD PTR [r11+8],xmm0
    or eax,1
polar_theta:
    ucomisd xmm4,QWORD PTR [rip+zero_id]
    je undefined_theta
    fld QWORD PTR [rsp+24]
    fld QWORD PTR [rsp+16]
    fpatan
    fstp QWORD PTR [r11+16]
    jmp powers
undefined_theta:
    movsd xmm0,QWORD PTR [rip+nan_id]
    movsd QWORD PTR [r11+16],xmm0
    or eax,2
powers:
    /* Use only volatile XMM0..5 on both ABIs. */
    movsd xmm5,xmm4
    mulsd xmm5,xmm4
    movsd QWORD PTR [rsp+32],xmm5
    mulsd xmm5,xmm4
    movsd QWORD PTR [rsp+40],xmm5
    mulsd xmm5,xmm4
    movsd QWORD PTR [rsp+48],xmm5

    /* Sphere A,V */
    movsd xmm0,QWORD PTR [rsp+32]
    mulsd xmm0,QWORD PTR [rip+pi_id]
    mulsd xmm0,QWORD PTR [rip+four_id]
    movsd QWORD PTR [r11+24],xmm0
    mulsd xmm0,xmm4
    divsd xmm0,QWORD PTR [rip+three_id]
    movsd QWORD PTR [r11+32],xmm0

    /* Ring torus major radius r, minor radius r/2 */
    movsd xmm0,QWORD PTR [rsp+32]
    mulsd xmm0,QWORD PTR [rip+pi_id]
    mulsd xmm0,QWORD PTR [rip+pi_id]
    mulsd xmm0,QWORD PTR [rip+two_id]
    movsd QWORD PTR [r11+40],xmm0
    movsd xmm0,QWORD PTR [rsp+40]
    mulsd xmm0,QWORD PTR [rip+pi_id]
    mulsd xmm0,QWORD PTR [rip+pi_id]
    divsd xmm0,QWORD PTR [rip+two_id]
    movsd QWORD PTR [r11+48],xmm0

    /* Cube side 2r */
    movsd xmm0,QWORD PTR [rsp+32]
    mulsd xmm0,QWORD PTR [rip+four_id]
    mulsd xmm0,QWORD PTR [rip+six_id]
    movsd QWORD PTR [r11+56],xmm0
    movsd xmm0,QWORD PTR [rsp+40]
    mulsd xmm0,QWORD PTR [rip+eight_id]
    movsd QWORD PTR [r11+64],xmm0

    /* 4-cube boundary and hypervolume */
    mulsd xmm0,QWORD PTR [rip+eight_id]
    movsd QWORD PTR [r11+72],xmm0
    movsd xmm0,QWORD PTR [rsp+48]
    mulsd xmm0,QWORD PTR [rip+four_id]
    mulsd xmm0,QWORD PTR [rip+four_id]
    movsd QWORD PTR [r11+80],xmm0

    /* 4-ball boundary and hypervolume */
    movsd xmm0,QWORD PTR [rsp+40]
    mulsd xmm0,QWORD PTR [rip+pi_id]
    mulsd xmm0,QWORD PTR [rip+pi_id]
    mulsd xmm0,QWORD PTR [rip+two_id]
    movsd QWORD PTR [r11+88],xmm0
    movsd xmm0,QWORD PTR [rsp+48]
    mulsd xmm0,QWORD PTR [rip+pi_id]
    mulsd xmm0,QWORD PTR [rip+pi_id]
    divsd xmm0,QWORD PTR [rip+two_id]
    movsd QWORD PTR [r11+96],xmm0

    add rsp,56
    ret
#ifndef _WIN32
.size geometry,.-geometry
.section .note.GNU-stack,"",@progbits
#endif
