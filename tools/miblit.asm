; miblit.asm - the blitter's Monkey Island test: the SCUMM Bar from the owner's own MI1.DAT (art.py),
; scrolling as Guybrush walks across it, two pirates walking too, drawn by the board's blitter, with
; the music played by SAMantha. For comparing with the SAM port as it is (the Z80 drawing).
;
; Each frame, on the hidden screen: if the camera moved, the whole room window (256 x 144) is one
; copy job from the room in the board's memory; if not, only the places the actors were are put
; back. Then each actor is a see-through copy, and the Z80 puts right the bytes with one see-through
; pixel (art.py). Shown at the next frame interrupt. Frames a second at the bottom right.
; SPACE goes back to BASIC.
;
; Loading: one CODE file at 81920 (page 4), runs itself: the program (pages 4-5), then the art
; (ART_PAGES pages, from page 6) and the music (16 pages: 23.8 s of 8-bit samples at 11 kHz, filled
; in from MUSIC.SND when the disk is made on the board's web page). Both are copied into the board's
; memory (from page BIMG there) first. Then pages 6-7 and 8-9 are the two screens.
; A 512K SAM; the blitter's FPGA build (V2 build 208 or later). Assemble: build.sh.

LMPR:    equ 250
HMPR:    equ 251
VMPR:    equ 252
CLUT:    equ 248
STATUS:  equ 249
LINEINT: equ 249
BORDER:  equ 254
LEPR:    equ 128
BL_IDX:  equ 0xCE
BL_DAT:  equ 0xCF
SE_IDX:  equ 0xC0              ; SAMantha
SE_DAT:  equ 0xC1

SCRA:    equ 6                 ; the screens' first pages
SCRB:    equ 8
LOADPG:  equ 6                 ; the art and music, as loaded
MUS_PAGES: equ 16
BIMG:    equ 32                ; their first page in the board's memory
MUSPG:   equ BIMG+ART_PAGES
STACKTOP: equ 0x7F00
BUF:     equ 0x6000            ; 4K, for copying into the board's memory
ROOMW:   equ 320               ; the room: bytes a row
ROOMH:   equ 144
CAMMAX:  equ 192               ; the camera's furthest place, bytes (640 - 256 pixels)
BLOCKF:  equ 596               ; frames a 128K block of music lasts (period 322: 11015 Hz)

; variables (page 5)
frames:   equ 0x7000           ; 2 bytes, the frame interrupts
bas_sp:   equ 0x7002
bas_lmpr: equ 0x7004
bas_hmpr: equ 0x7005
bas_vmpr: equ 0x7006
show:     equ 0x7008
back:     equ 0x7009
txt_col:  equ 0x7013
txt_row:  equ 0x7014
ink:      equ 0x7015
tick:     equ 0x7016
dfr:      equ 0x7017           ; frames since the last move
lastf:    equ 0x7018           ; 2 bytes
flips:    equ 0x701A
fps:      equ 0x701B
fps_mark: equ 0x701C           ; 2 bytes
fps_dirty: equ 0x701E
cam:      equ 0x701F           ; the camera (bytes, 0-CAMMAX)
job:      equ 0x7020           ; 15 bytes: the blitter's registers 02-10
numbuf:   equ 0x7030
mus_t:    equ 0x7040           ; 2 bytes: frames into the music's two blocks (0 - 2 x BLOCKF)
mus_ph:   equ 0x7042           ; the block whose loop was set last (0, 1)
; per screen (A at scr_a, B at scr_b): the camera it was drawn at (255 = never) and the actors' boxes
; (3 x 4 bytes: x byte, y, width, height; width 0 = none)
scr_a:    equ 0x7050
scr_b:    equ 0x7060
; the actors: 3 x 16 bytes
act:      equ 0x7080
NACT:     equ 3
; actor: +0 x (quarter pixels, 2 bytes), +2 y (feet), +3 dir (0 right, 1 left), +4 speed (quarter
; pixels a frame), +5 min x (8-pixel units), +6 max x (8-pixel units), +7 state (0 walking, else frames
; left standing), +8 anim time (2 bytes), +10 actor number (frame table block), +11 pause (frames)

        dump 4,0
        org 0

; ---------------------------------------------------------------- entry (runs at 8000 at first)
start:  di
        in a,(LMPR)
        ld d,a
        in a,(HMPR)
        ld e,a
        and 0x1F
        or 0x20                 ; our page into section A (RAM)
        out (LMPR),a
        jp main

        defs 0x38-$
        jp int_frame

        defs 0x66-$
        retn

main:   ld (bas_sp),sp
        ld sp,STACKTOP
        ld a,d
        ld (bas_lmpr),a
        ld a,e
        ld (bas_hmpr),a
        in a,(VMPR)
        ld (bas_vmpr),a
        ld a,255
        out (LINEINT),a
        xor a
        out (BORDER),a
        im 1

        xor a                   ; the blitter there?
        out (BL_IDX),a
        in a,(BL_DAT)
        cp 0x42
        jr z,have_bl
        ld a,(bas_hmpr)         ; no: say so on BASIC's screen? simplest: back to BASIC
        jp quit
have_bl:
        in a,(BL_DAT)           ; register 01: VERSION. 4 or more (build 210 on): see-through by
        cp 4                    ; nibble in the blitter (MODE 0x22), no Z80 fix-ups
        ld a,2
        jr c,hb_old
        ld a,0x22
hb_old: ld (act_mode),a
        ld a,0x14               ; BURST 0, GAP 0
        out (BL_IDX),a
        xor a
        out (BL_DAT),a
        out (BL_DAT),a
        ld a,0x18               ; 18 0: no extra T-states; 19 0x93: the CPU's slot, every 4 T in the border;
        out (BL_IDX),a          ; 1A/1B: the screen's lines 64-255 (the defaults; set in case)
        xor a
        out (BL_DAT),a
        ld a,0x93
        out (BL_DAT),a
        ld a,64
        out (BL_DAT),a
        ld a,255
        out (BL_DAT),a
        ld a,0x1E               ; 48 us holds
        out (BL_IDX),a
        ld a,12
        out (BL_DAT),a

        call copy_load          ; the art and music into the board's memory, before the screens go over it
        ld hl,room_clut
        call set_clut
        ld a,SCRA
        call clear_screen
        ld a,SCRB
        call clear_screen
        ld a,SCRA
        call put_panel
        ld a,SCRB
        call put_panel
        ld a,SCRA
        ld (show),a
        or 0x60                 ; mode 4
        out (VMPR),a
        ld a,SCRB
        ld (back),a
        ld a,255
        ld (scr_a),a
        ld (scr_b),a
        ld hl,act_init
        ld de,act
        ld bc,NACT*16
        ldir
        call music_start
        ld hl,0
        ld (frames),hl
        ld (lastf),hl
        ld (fps_mark),hl
        xor a
        ld (flips),a
        ld (fps),a
        ld a,2
        ld (fps_dirty),a
        ei

; ---------------------------------------------------------------- the loop: move, draw, wait, show
mi_loop:
        di
        ld hl,(frames)
        ei
        ld de,(lastf)
        ld (lastf),hl
        or a
        sbc hl,de               ; frames since the last move (at most 50)
        ld a,h
        or a
        jr nz,ml_cap
        ld a,l
        cp 51
        jr c,ml_df
ml_cap: ld a,50
ml_df:  ld (dfr),a
        call move_all
        call music_tick

        ld hl,(frames)          ; once a second: the frames shown in it
        ld de,(fps_mark)
        or a
        sbc hl,de
        ld de,50
        sbc hl,de
        jr c,ml_draw
        ld hl,(fps_mark)
        add hl,de
        ld (fps_mark),hl
        ld a,(flips)
        ld (fps),a
        xor a
        ld (flips),a
        ld a,2
        ld (fps_dirty),a

ml_draw:
        ld a,(back)
        out (HMPR),a
        ld a,(fps_dirty)
        or a
        jr z,ml_nf
        dec a
        ld (fps_dirty),a
        call put_fps
ml_nf:  call draw_frame

        xor a                   ; show it at the next frame
        ld (tick),a
ml_w:   halt
        ld a,(tick)
        or a
        jr z,ml_w
        ld a,(back)
        ld b,a
        ld a,(show)
        ld (back),a
        ld a,b
        ld (show),a
        or 0x60
        out (VMPR),a
        ld hl,flips
        inc (hl)

        ld a,0x7F               ; SPACE
        in a,(0xFE)
        rra
        jp c,mi_loop
ml_rel: ld a,0x7F
        in a,(0xFE)
        rra
        jr nc,ml_rel
        jp quit

; ---------------------------------------------------------------- moving
move_all:
        ld ix,act
        ld b,NACT
ma_l:   push bc
        call move_one
        ld de,16
        add ix,de
        pop bc
        djnz ma_l
        ; the camera: Guybrush (actor 0) in the middle, within the room
        ld l,(ix-48+0)
        ld h,(ix-48+1)
        srl h                   ; quarter pixels -> bytes (/8)
        rr l
        srl h
        rr l
        srl h
        rr l
        ld de,64
        or a
        sbc hl,de
        jr nc,mc_1
        ld hl,0
mc_1:   ld de,CAMMAX
        push hl
        or a
        sbc hl,de
        pop hl
        jr c,mc_2
        ld hl,CAMMAX
mc_2:   ld a,l
        ld (cam),a
        ret

move_one:                       ; ix = the actor; dfr frames of it
        ld a,(dfr)
        or a
        ret z
        ld b,a
mo_f:   ld a,(ix+7)
        or a
        jr z,mo_walk
        dec (ix+7)              ; standing: count down, then walk the other way
        jr nz,mo_next
        ld a,(ix+3)
        xor 1
        ld (ix+3),a
        jr mo_next
mo_walk:
        ld l,(ix+8)             ; the walk's time
        ld h,(ix+9)
        inc hl
        ld (ix+8),l
        ld (ix+9),h
        ld l,(ix+0)
        ld h,(ix+1)
        ld e,(ix+4)
        ld d,0
        ld a,(ix+3)
        or a
        jr nz,mo_left
        add hl,de
        ld a,(ix+6)             ; past the right end? (8-pixel units x 32 = quarter pixels)
        jr mo_chk
mo_left:
        or a
        sbc hl,de
        ld a,(ix+5)
mo_chk: ld (ix+0),l
        ld (ix+1),h
        push hl                 ; the end in quarter pixels
        ld l,a
        ld h,0
        add hl,hl
        add hl,hl
        add hl,hl
        add hl,hl
        add hl,hl
        ex de,hl
        pop hl
        ld a,(ix+3)
        or a
        jr nz,mo_cl
        or a
        sbc hl,de               ; right: x >= end?
        jr c,mo_next
        jr mo_stop
mo_cl:  or a
        sbc hl,de               ; left: x < end?
        jr nc,mo_next
mo_stop:
        ld (ix+0),e
        ld (ix+1),d
        ld a,(ix+11)
        ld (ix+7),a
mo_next:
        djnz mo_f
        ret

; ---------------------------------------------------------------- drawing (the screen in HMPR at 8000)
draw_frame:
        ld a,(back)             ; IY = this screen's record
        ld iy,scr_a
        cp SCRA
        jr z,df_r
        ld iy,scr_b
df_r:   ld a,(cam)
        cp (iy+0)
        jr z,df_restore
        ld (iy+0),a
        call blit_room          ; the camera moved: the whole window
        jr df_actors
df_restore:                     ; the same camera: the actors' old boxes from the room
        push iy
        pop hl
        inc hl
        ld b,NACT
dr_l:   push bc
        ld a,(hl)               ; x byte
        inc hl
        ld e,(hl)               ; y
        inc hl
        ld c,(hl)               ; width
        inc hl
        ld d,(hl)               ; height
        inc hl
        push hl
        ld b,a
        ld a,c
        or a
        call nz,blit_box
        pop hl
        pop bc
        djnz dr_l
df_actors:
        ld ix,act
        push iy
        pop hl
        inc hl                  ; HL = this screen's boxes, filled in as the actors are drawn
        ld b,NACT
da_l:   push bc
        push hl
        call draw_actor         ; -> B x, E y, C width, D height (C = 0: not drawn)
        pop hl
        ld (hl),b
        inc hl
        ld (hl),e
        inc hl
        ld (hl),c
        inc hl
        ld (hl),d
        inc hl
        ld de,16
        add ix,de
        pop bc
        djnz da_l
        ret

; the room window: one job, 128 x 144 from the room at the camera
blit_room:
        ld a,(cam)
        ld l,a
        ld h,0
        call room_src           ; HL + A = the room's address + HL
        ld b,0
        ld c,0                  ; DST 8000
        ld d,ROOMH
        ld e,128
        jp room_job

; box: B = x byte, E = y, C = width, D = height: the room under it, at the camera
blit_box:
        ld a,e                  ; HL = y x 320 + cam + x
        push bc
        push de
        ld l,a
        ld h,0
        add hl,hl
        add hl,hl
        add hl,hl
        add hl,hl
        add hl,hl
        add hl,hl               ; y x 64
        ld d,h
        ld e,l
        add hl,hl
        add hl,hl               ; y x 256
        add hl,de               ; y x 320
        ld a,(cam)
        ld e,a
        ld d,0
        add hl,de
        pop de
        pop bc
        ld a,b
        push bc
        ld c,a
        ld b,0
        add hl,bc
        pop bc
        push de
        call room_src
        pop de
        ld a,e                  ; DST = y x 128 + x
        push af
        ld e,c                  ; width
        pop af
        push hl
        push af
        ld l,a
        ld h,0
        add hl,hl
        add hl,hl
        add hl,hl
        add hl,hl
        add hl,hl
        add hl,hl
        add hl,hl
        ld a,l
        or b
        ld c,a
        ld b,h
        pop af
        pop hl
        jp room_job_bc

; HL = an offset in the room -> job SRC (the room is at BIMG x 16384 in the board's memory)
room_src:
        ld (job+0),hl
        xor a
        ld (job+2),a
        ld a,(job+1)
        add a,(BIMG & 3) * 64
        ld (job+1),a
        ld a,BIMG >> 2
        adc a,0
        ld (job+2),a
        ret

; a copy from the room: SRC set; DST = 8000 + BC, D rows, E bytes
room_job:
room_job_bc:
        ld a,b
        or 0x80
        ld (job+4),a
        ld a,c
        ld (job+3),a
        ld a,e
        ld (job+5),a
        ld a,d
        ld (job+6),a
        ld hl,ROOMW
        ld (job+7),hl
        ld hl,128
        ld (job+9),hl
        xor a
        ld (job+11),a
        ld (job+12),a
        ld (job+13),a           ; MODE 0: copy
        inc a
        ld (job+14),a
        jp bl_job

; ---------------------------------------------------------------- an actor
; ix = the actor. Draws it (see-through) and puts the fix-ups in. Returns its box on the screen:
; B x byte, E y, C width (0: not on the screen), D height.
draw_actor:
        ; the frame: block (actor x 2 + dir) x NFR + (walking ? 1 + (time / 6) mod 6 : 0)
        ld a,(ix+7)
        or a
        ld c,0
        jr nz,da_st
        ld l,(ix+8)
        ld h,(ix+9)
        ld a,6
        call div_hl_a           ; HL = time / 6
        ld a,6
        call div_hl_a           ; A = (time / 6) mod 6, all 16 bits of it
        inc a
        ld c,a
da_st:  ld a,(ix+10)
        add a,a
        add a,(ix+3)
        ld b,a
        ld a,c
        ld c,NFR
da_blk: dec b
        jp m,da_fr
        add a,c
        jr da_blk
da_fr:  ld l,a                  ; IY... HL = frame_tab + n x 10
        ld h,0
        add hl,hl
        ld d,h
        ld e,l
        add hl,hl
        add hl,hl
        add hl,de
        ld de,frame_tab
        add hl,de
        push hl
        pop iy                  ; (the screen record is saved by the caller's HL)

        ; screen x (bytes, signed) = x / 8 - cam - feet x
        ld l,(ix+0)
        ld h,(ix+1)
        srl h
        rr l
        srl h
        rr l
        srl h
        rr l
        ld a,(cam)
        ld e,a
        ld d,0
        or a
        sbc hl,de
        ld e,(iy+5)
        or a
        sbc hl,de               ; HL = sx
        ld (a_sx),hl
        ; skip = sx < 0 ? -sx : 0
        xor a
        ld (a_skip),a
        bit 7,h
        jr z,da_nl
        ld a,l
        neg
        ld (a_skip),a
        ld hl,0
da_nl:  ld a,h                  ; the visible left edge >= 128: off the screen
        or a
        jp nz,da_none
        ld a,l
        cp 128
        jp nc,da_none
        ld (a_x),a
        ld b,a
        ld a,(a_skip)
        ld c,a
        ld a,(iy+3)             ; width - skip
        sub c
        jp c,da_none
        jp z,da_none
        ld c,a
        ld a,128                ; at most 128 - x
        sub b
        cp c
        jr nc,da_w
        ld c,a
da_w:   ld a,c
        ld (a_w),a
        ld a,(ix+2)             ; y = feet - feet y
        sub (iy+6)
        ld (a_y),a

        ; the job: SRC = BIMG x 16384 + frame offset + skip
        ld l,(iy+0)
        ld h,(iy+1)
        ld a,(a_skip)
        ld e,a
        ld d,0
        add hl,de
        ld a,(iy+2)
        adc a,0
        ld (job+0),hl
        ld e,a
        ld a,(job+1)
        add a,(BIMG & 3) * 64
        ld (job+1),a
        ld a,e
        adc a,BIMG >> 2
        ld (job+2),a
        ld a,(a_y)              ; DST = 8000 + y x 128 + x
        call line_addr
        ld a,(a_x)
        or l
        ld (job+3),a
        ld a,h
        ld (job+4),a
        ld a,(a_w)
        ld (job+5),a
        ld a,(iy+4)
        ld (job+6),a
        ld l,(iy+3)
        ld h,0
        ld (job+7),hl           ; SRC stride: the frame's width
        ld hl,128
        ld (job+9),hl
        xor a
        ld (job+11),a
        ld a,KEY
        ld (job+12),a
        ld a,(act_mode)         ; see-through copy: 2 (by byte, then the fix-ups) or 0x22 (by nibble)
        ld (job+13),a
        ld a,1
        ld (job+14),a
        call bl_job
        ld a,(act_mode)
        cp 2
        call z,fixups
        ld a,(a_x)
        ld b,a
        ld a,(a_y)
        ld e,a
        ld a,(a_w)
        ld c,a
        ld d,(iy+4)
        ret
da_none:
        ld c,0
        ret

; the fix-ups: each y, column, value (bit 7: keep the left pixel, put the value in the right; else keep
; the right, put value x 16 in the left)
fixups:
        ld l,(iy+7)
        ld h,(iy+8)
        ld b,(iy+9)
        ld a,b
        or a
        ret z
fx_l:   push bc
        ld a,(hl)               ; y
        inc hl
        push hl
        ld e,a
        ld a,(a_y)
        add a,e
        call line_addr          ; HL = the line
        ex de,hl
        pop hl
        ld a,(a_skip)           ; column - skip, within the width?
        ld c,a
        ld a,(hl)
        inc hl
        sub c
        jr c,fx_skip
        ld c,a
        ld a,(a_w)
        dec a
        cp c
        jr c,fx_skip
        ld a,(a_x)
        add a,c
        or e
        ld e,a                  ; DE = the screen byte
        ld a,(hl)
        inc hl
        bit 7,a
        jr z,fx_hi
        and 0x0F
        ld c,a
        ld a,(de)
        and 0xF0
        or c
        ld (de),a
        jr fx_n
fx_hi:  rlca                    ; the value (0-15) into the left pixel
        rlca
        rlca
        rlca
        ld c,a
        ld a,(de)
        and 0x0F
        or c
        ld (de),a
        jr fx_n
fx_skip:
        inc hl
fx_n:   pop bc
        djnz fx_l
        ret

a_sx:   defw 0
a_skip: defb 0
a_x:    defb 0
a_y:    defb 0
a_w:    defb 0
act_mode: defb 2

div_hl_a:                       ; HL = HL / A, A = the remainder
        ld c,a
        xor a
        ld b,16
dv_l:   add hl,hl
        rla
        cp c
        jr c,dv_n
        sub c
        inc l
dv_n:   djnz dv_l
        ret

; ---------------------------------------------------------------- the music (SAMantha, channels 0 and 1)
se_w:   push af                 ; register A <- E
        out (SE_IDX),a
        ld a,e
        out (SE_DAT),a
        pop af
        ret
music_start:
        ld a,0x40               ; GLOBAL: on
        ld e,1
        call se_w
        ld c,0                  ; channel 0, then 16 (channel 1)
ms_ch:  ld hl,mus_regs
        ld b,13
        ld a,c
ms_r:   ld e,(hl)
        call se_w
        inc hl
        inc a
        djnz ms_r
        ld a,c
        add a,16
        ld c,a
        cp 32
        jr nz,ms_ch
        ld a,0x0D               ; trigger both
        ld e,1
        call se_w
        ld a,0x1D
        call se_w
        ld hl,0
        ld (mus_t),hl
        ld a,1                  ; as music_tick sees mus_t 0: LOOP is block 1 already (mus_regs)
        ld (mus_ph),a
        ret
; START (block 0), LEN 65536 words, LOOP (block 1), LOOPLEN 65536 words, PERIOD 322, VOLUME 64
mus_regs:
        defb 0,0x80,MUSPG, 0,0, 0,0x80,MUSPG+8, 0,0, 322 & 0xFF,322 >> 8, 64

music_tick:                     ; half-way through each block, the loop goes to the other one
        ld hl,(mus_t)
        ld a,(dfr)
        ld e,a
        ld d,0
        add hl,de
        ld de,2*BLOCKF
        push hl
        or a
        sbc hl,de
        pop hl
        jr c,mt_1
        or a
        sbc hl,de
mt_1:   ld (mus_t),hl
        ; while a block plays, LOOP is set to the other one, half-way through it (well away from
        ; the change-over, so the frame count can drift): 0 = mid block 0 to mid block 1, LOOP =
        ; block 1; 1 = mid block 1 to mid block 0, LOOP = block 0
        ld de,BLOCKF/2
        or a
        sbc hl,de
        ld a,1
        jr c,mt_2               ; before mid block 0
        ld de,BLOCKF
        sbc hl,de
        ld a,0
        jr c,mt_2               ; before mid block 1
        ld a,1
mt_2:   ld hl,mus_ph
        cp (hl)
        ret z
        ld (hl),a
        ld e,MUSPG+8            ; the other block's page
        or a
        jr z,mt_3
        ld e,MUSPG
mt_3:   ld a,0x07
        call se_w
        ld a,0x17
        call se_w
        ret

; ---------------------------------------------------------------- screen helpers
line_addr:                      ; A = line -> HL = 8000 + line x 128
        ld h,a
        ld l,0
        srl h
        rr l
        set 7,h
        ret

copy_load:                      ; the SAM's pages LOADPG.. (art, then music) into the board's (BIMG onwards)
        ld b,0
cl_pg:  ld c,0
cl_ch:  push bc
        ld a,LOADPG
        add a,b
        out (HMPR),a
        ld a,c
        rlca
        rlca
        rlca
        rlca
        add a,0x80
        ld h,a
        ld l,0
        push hl
        ld de,BUF
        ld bc,4096
        ldir
        pop de
        pop bc
        push bc
        ld a,0x80
        out (HMPR),a
        ld a,BIMG
        add a,b
        out (LEPR),a
        ld hl,BUF
        ld bc,4096
        ldir
        pop bc
        inc c
        ld a,c
        cp 4
        jr nz,cl_ch
        inc b
        ld a,b
        cp ART_PAGES+MUS_PAGES
        jr nz,cl_pg
        ret

put_panel:                      ; A = a screen's page: the verbs under the room
        out (HMPR),a
        ld hl,verbs
pp_l:   ld a,(hl)
        or a
        ret z
        ld b,a                  ; row
        inc hl
        ld c,(hl)               ; column
        inc hl
        ld a,(hl)               ; ink
        inc hl
        push hl
        call print_at_hl
        pop hl
pp_s:   ld a,(hl)               ; past the text
        inc hl
        or a
        jr nz,pp_s
        jr pp_l
print_at_hl:                    ; (the text follows the 3 bytes)
        jp print_at

put_fps:
        ld hl,s_blit
        ld bc,0x1000
        ld a,4
        call print_at
        ld a,(fps)
        ld l,a
        ld h,0
        ld bc,0x1017
        ld a,15
        call print_num5
        ld hl,s_fps
        ld bc,0x101D
        ld a,4
        jp print_at

clear_screen:                   ; A = the screen's page: 24K of 0
        out (HMPR),a
        ld hl,0x8000
        ld de,0x8001
        ld bc,24575
        ld (hl),0
        ldir
        ret

set_clut:                       ; HL -> 16 palette bytes
        ld de,15
        add hl,de
        ld bc,0x0F00+CLUT
sc_l:   ld a,(hl)
        out (c),a
        dec hl
        dec b
        jp p,sc_l
        ret

; print_at: HL -> text (0-terminated), B = row, C = column (0-31), A = ink (0-15).
; Rows are 9 lines apart from line 2 (row 16: lines 146-152). The screen in HMPR at 8000.
print_at:
        ld (txt_col),bc
        ld e,a
        rlca
        rlca
        rlca
        rlca
        or e
        ld (ink),a
pa_ch:  ld a,(hl)
        or a
        ret z
        push hl
        call put_char
        pop hl
        inc hl
        ld a,(txt_col)
        inc a
        ld (txt_col),a
        jr pa_ch
put_char:
        sub 32
        jr nc,pc_ok
        xor a
pc_ok:  cp 96
        jr c,pc_ok2
        xor a
pc_ok2: ld l,a                  ; HL = font + char x 28
        ld h,0
        add hl,hl
        add hl,hl
        ld d,h
        ld e,l
        add hl,hl
        add hl,hl
        add hl,hl
        or a
        sbc hl,de
        ld de,font
        add hl,de
        push hl
        ld a,(txt_row)
        ld b,a
        add a,a
        add a,a
        add a,a
        add a,b
        add a,2
        call line_addr
        ld a,(txt_col)
        add a,a
        add a,a
        add a,l
        ld l,a
        ex de,hl
        pop hl
        ld a,(ink)
        ld c,a
        ld b,7
pc_row: push bc
        ld b,4
pc_b:   ld a,(hl)
        and c
        ld (de),a
        inc hl
        inc de
        djnz pc_b
        ex de,hl
        ld bc,124
        add hl,bc
        ex de,hl
        pop bc
        djnz pc_row
        ret

print_num5:
        push af
        push bc
        ld de,numbuf
        ld bc,10000
        call digit
        ld bc,1000
        call digit
        ld bc,100
        call digit
        ld bc,10
        call digit
        ld a,l
        add a,48
        ld (de),a
        inc de
        xor a
        ld (de),a
        ld hl,numbuf
        ld b,4
bz_l:   ld a,(hl)
        cp 48
        jr nz,bz_x
        ld (hl),32
        inc hl
        djnz bz_l
bz_x:   pop bc
        pop af
        ld hl,numbuf
        jp print_at
digit:  ld a,47
dg_l:   inc a
        or a
        sbc hl,bc
        jr nc,dg_l
        add hl,bc
        ld (de),a
        inc de
        ret

; ---------------------------------------------------------------- the blitter
bl_job: ld a,2                  ; the 15 bytes at job (registers 02-10, CTRL = go last), then wait
        out (BL_IDX),a
        ld hl,job
        ld bc,0x0F00+BL_DAT
        otir
bl_wait:
        ld a,0x10
        out (BL_IDX),a
        in a,(BL_DAT)
        bit 0,a
        jr nz,bl_wait
        ret

; ---------------------------------------------------------------- the interrupt
int_frame:
        push af
        in a,(STATUS)
        bit 3,a
        jr nz,int_x
        push hl
        ld hl,(frames)
        inc hl
        ld (frames),hl
        pop hl
        ld a,1
        ld (tick),a
        push bc                 ; not back until INT has gone (bit 3 high), or it's taken and counted
        ld b,64                 ; again (Sam-FPGA PROJECT_NOTES 14 Dec, samvid)
iw_l:   in a,(STATUS)
        and 8
        jr nz,iw_x
        djnz iw_l
iw_x:   pop bc
int_x:  pop af
        ei
        ret

; ---------------------------------------------------------------- back to BASIC
quit:   di
        ld a,0x40               ; SAMantha off
        ld e,0
        call se_w
        ld a,(bas_vmpr)
        out (VMPR),a
        ld hl,def_clut
        call set_clut
        ld a,(bas_hmpr)
        out (HMPR),a
        jp q_hi+0x8000
q_hi:   ld sp,(bas_sp)
        ld a,(bas_lmpr)
        out (LMPR),a
        ei
        ret

; ---------------------------------------------------------------- tables and text
; actors: x (quarter pixels), y, dir, speed, min, max (8-pixel units), state, time (2), actor, pause
act_init:
        defw 40*4
        defb 136,0,5,4,74,0
        defw 0
        defb 0,60,0,0,0,0
        defw 300*4
        defb 122,1,3,10,70,0
        defw 0
        defb 1,40,0,0,0,0
        defw 500*4
        defb 143,1,4,20,76,0
        defw 0
        defb 2,25,0,0,0,0

def_clut:
        defb 0,17,34,51,68,85,102,127,0,17,34,51,68,85,102,127
; verbs: row, column, ink, text
verbs:  defb 18,0,13
        defm "Open"
        defb 0,18,8,13
        defm "Close"
        defb 0,18,16,13
        defm "Push"
        defb 0,18,24,13
        defm "Pull"
        defb 0,19,0,13
        defm "Walk to"
        defb 0,19,8,13
        defm "Pick up"
        defb 0,19,16,13
        defm "Talk to"
        defb 0,19,24,13
        defm "Give"
        defb 0,20,0,13
        defm "Use"
        defb 0,20,8,13
        defm "Look at"
        defb 0,20,16,13
        defm "Turn on"
        defb 0,20,24,13
        defm "Turn off"
        defb 0,0
s_blit: defm "BLITTER"
        defb 0
s_fps:  defm "FPS"
        defb 0

include "build/data.asm"
prog_end:
