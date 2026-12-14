; miblit.asm - the blitter's Monkey Island test: the SCUMM Bar (room 28) from the owner's own MI1.DAT
; (art.py), as the game shows it, drawn by the board's blitter, with the music played by SAMantha. For
; a feel of how a port of the game would act on the blitter.
;
; What moves, as room 28's scripts do it, on the game's clock (a tick every 6/60 s: 10 a second):
; - the pirate on the chandelier and its chain, every tick (script 206);
; - the candle, a random picture every tick (200);
; - object 368/369, 1 s and 2 s (207);
; - the pirates at the tables: every 4-7 ticks a group plays its 3 pictures there and back (208-210);
; - the three important-looking pirates (actor 3), each its own sequence of pictures;
; - the cook (actor 6) comes out of the kitchen, walks, goes back; he passes behind the post and the
;   round table (the room's z-plane);
; and Guybrush walks across the room, the camera following him (every frame, smoothly).
;
; The room is in the board's memory, 512 bytes a row. An object that changes is copied into it there by
; the Z80 (its picture is a patch: the room with the picture on it, art.py) and the place is marked for
; both screens. Each frame, on the hidden screen: if the camera moved, the whole window (256 x 144) is
; one copy job; if not, the places the actors were and the marked places are copied back. Then each
; actor is a see-through copy (by nibble on blitter version 4 and later), and for the cook, the pieces
; of the room in front of him are copied over him again (see-through). Shown at the next frame
; interrupt. Frames a second at the bottom right. SPACE goes back to BASIC.
;
; Loading: one CODE file at 81920 (page 4), runs itself: the program (pages 4-5), then the art
; (ART_PAGES pages, from page 6) and the music (8 pages: 11.9 s of 8-bit samples at 11 kHz, filled in
; from MUSIC.SND when the disk is made on the board's web page). Both are copied into the board's memory
; (from page BIMG there) first. Then pages 6-7 and 8-9 are the two screens.
; A 512K SAM; the blitter's FPGA build (V2 build 208 or later; 212 or later keeps the interrupts).

LMPR:    equ 250
HMPR:    equ 251
VMPR:    equ 252
CLUT:    equ 248
STATUS:  equ 249
LINEINT: equ 249
BORDER:  equ 254
LEPR:    equ 128
HEPR:    equ 129
BL_IDX:  equ 0xCE
BL_DAT:  equ 0xCF
SE_IDX:  equ 0xC0              ; SAMantha
SE_DAT:  equ 0xC1

SCRA:    equ 6                 ; the screens' first pages
SCRB:    equ 8
LOADPG:  equ 6                 ; the art and music, as loaded
MUS_PAGES: equ 8
BIMG:    equ 32                ; their first page in the board's memory
MUSPG:   equ BIMG+ART_PAGES
STACKTOP: equ 0x7F00
BUF:     equ 0x6000            ; 4K, for copying into the board's memory
ROOMH:   equ 144
CAMMAX:  equ 192               ; the camera's furthest place, bytes (640 - 256 pixels)
TICKF:   equ 5                 ; frames a game tick (50 / 10)
NACT:    equ 5
NDIRTY:  equ 12                ; marked places a screen can hold (more: the whole window)
HIDE:    equ 450               ; frames the cook stays in the kitchen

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
gt_acc:   equ 0x7040           ; frames towards the next game tick
seed:     equ 0x7041
cand_cur: equ 0x7042
chand_st: equ 0x7043
flip_cur: equ 0x7044
flip_wt:  equ 0x7045
grp_cur:  equ 0x7046           ; the group playing (255: none)
grp_st:   equ 0x7047
grp_wt:   equ 0x7048
act_mode: equ 0x7049           ; the actors' MODE: 2 (by byte) or 0x22 (by nibble, version 4 on)
fg_sx:    equ 0x704A           ; fg_over: the actor's box on the screen
fg_y:     equ 0x704B
fg_w:     equ 0x704C
fg_h:     equ 0x704D
fg_px:    equ 0x704E           ; 2 bytes: a piece's left edge on the screen (signed)
fg_n:     equ 0x7050
grp_shown: equ 0x7051          ; 9 bytes: the picture each group shows
; per screen (A at scr_a, B at scr_b): the camera it was drawn at (255 = never) and the actors' boxes
; (NACT x 4 bytes: x byte, y, width, height; width 0 = none)
scr_a:    equ 0x7060
scr_b:    equ 0x7080
; per screen: the marked places: a count, then NDIRTY x 5 bytes (room x byte (2), y, width, height)
dirty_a:  equ 0x70A0
dirty_b:  equ 0x70E0
cur_pic:  equ 0x7120           ; NSLOTS: the picture each object slot shows (art.py SLOTS)
; the actors: NACT x 16 bytes
act:      equ 0x7140
order:    equ 0x7190           ; NACT: the actors in the order they're drawn (by their feet)
; actor: +0 x (quarter pixels, 2 bytes), +2 y (feet), +3 facing (0 right, 1 left), +4 bit 0 going back
; along the route, bit 1 behind the z-plane (its walk box's mask), +5 the step on its route (2 bytes), +7
; state (0 walking, else frames left standing), +8 walk time (2 bytes; kind 1: the place in its sequence),
; +10 first frame (kind 1: the sequence's start, 2 bytes), +11 frames a direction, +12 pause (frames), +13
; kind (0 Guybrush: walks his route; 1 a sequence on the game's clock, behind the z-plane; 2 the cook: walks
; his route out of the kitchen and back, then stays in), +14 frames left in the kitchen (2 bytes)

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
        jp nz,quit
        in a,(BL_DAT)           ; register 01: VERSION. 4 or more (build 210 on): see-through by nibble
        cp 4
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
        ld hl,var_init          ; the game's state
        ld de,gt_acc
        ld bc,var_init_end-var_init
        ldir
        ld hl,slot_init         ; the pictures showing
        ld de,cur_pic
        ld bc,NSLOTS
        ldir
        ld hl,grp_shown         ; every group on its first picture
        ld b,NGROUPS
mz_g:   ld (hl),0
        inc hl
        djnz mz_g
        ld a,255
        ld (scr_a),a
        ld (scr_b),a
        xor a
        ld (dirty_a),a
        ld (dirty_b),a
        ld hl,scr_a+1           ; no boxes yet
        ld b,NACT*4
mz_a:   ld (hl),a
        inc hl
        djnz mz_a
        ld hl,scr_b+1
        ld b,NACT*4
mz_b:   ld (hl),a
        inc hl
        djnz mz_b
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

; ---------------------------------------------------------------- the loop: move, tick, draw, wait, show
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
        ld a,(dfr)              ; the game's clock
        ld hl,gt_acc
        add a,(hl)
        ld (hl),a
ml_gt:  ld a,(gt_acc)
        cp TICKF
        jr c,ml_fps
        sub TICKF
        ld (gt_acc),a
        call game_tick
        jr ml_gt

ml_fps: ld hl,(frames)          ; once a second: the frames shown in it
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

; ---------------------------------------------------------------- moving (every frame)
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
        ld hl,(act+0)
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

move_one:                       ; ix = the actor; dfr frames of it, along its route
        ld a,(ix+13)
        cp 1
        ret z                   ; a sequence: moved by the game's clock
        cp 2
        jr nz,mo_go
        ld l,(ix+14)            ; the cook in the kitchen: count down
        ld h,(ix+15)
        ld a,h
        or l
        jr z,mo_go
        ld a,(dfr)
        ld e,a
        ld d,0
        or a
        sbc hl,de
        jr nc,mo_k
        ld hl,0
mo_k:   ld (ix+14),l
        ld (ix+15),h
        ret
mo_go:  ld a,(dfr)
        or a
        jp z,mo_pos
        ld b,a
mo_f:   ld a,(ix+7)
        or a
        jr z,mo_walk
        dec (ix+7)              ; standing: count down, then back the other way
        jr nz,mo_next
        ld a,(ix+4)
        xor 1
        ld (ix+4),a
        jr mo_next
mo_walk:
        ld l,(ix+8)             ; the walk's time
        ld h,(ix+9)
        inc hl
        ld (ix+8),l
        ld (ix+9),h
        ld l,(ix+5)
        ld h,(ix+6)
        bit 0,(ix+4)
        jr nz,mo_back
        inc hl                  ; forwards: at the far end, stand
        ld (ix+5),l
        ld (ix+6),h
        call route_len          ; DE = steps - 1
        or a
        sbc hl,de
        jr c,mo_next
        ld a,(ix+12)
        ld (ix+7),a
        jr mo_next
mo_back:
        dec hl                  ; backwards: at the start, stand (the cook goes in)
        ld (ix+5),l
        ld (ix+6),h
        ld a,h
        or l
        jr nz,mo_next
        ld a,(ix+13)
        cp 2
        jr nz,mo_bs
        res 0,(ix+4)            ; (out again next time)
        ld (ix+14),HIDE & 255
        ld (ix+15),HIDE >> 8
        jr mo_pos
mo_bs:  ld a,(ix+12)
        ld (ix+7),a
mo_next:
        dec b
        jp nz,mo_f
mo_pos: call route_base         ; the step's place, facing and mask
        ld l,(ix+5)
        ld h,(ix+6)
        add hl,hl
        add hl,hl
        add hl,de
        ld a,(hl)
        ld (ix+0),a
        inc hl
        ld a,(hl)
        ld (ix+1),a
        inc hl
        ld a,(hl)
        ld (ix+2),a
        inc hl
        ld a,(hl)
        and 1
        xor (ix+4)
        and 1
        ld (ix+3),a
        ld a,(hl)
        and 2
        ld c,a
        ld a,(ix+4)
        and 1
        or c
        ld (ix+4),a
        ret

route_base:                     ; DE = the actor's route
        ld de,path_gb
        ld a,(ix+13)
        or a
        ret z
        ld de,path_ck
        ret
route_len:                      ; DE = its steps - 1
        ld de,GB_PLEN-1
        ld a,(ix+13)
        or a
        ret z
        ld de,CK_PLEN-1
        ret

; ---------------------------------------------------------------- the game's clock (10 a second)
game_tick:
        ld ix,act               ; the sequences: the next picture
        ld b,NACT
gs_l:   ld a,(ix+13)
        cp 1
        jr nz,gs_n
        ld l,(ix+8)
        ld h,(ix+9)
        inc hl
        ld a,(hl)
        cp 255
        jr nz,gs_s
        ld l,(ix+10)
        ld h,(ix+11)
gs_s:   ld (ix+8),l
        ld (ix+9),h
gs_n:   ld de,16
        add ix,de
        djnz gs_l

        ld a,3                  ; the candle: a random one (200)
        call rand_n
        ld hl,cand_cur
        cp (hl)
        jr z,gt_ch
        ld (hl),a
        add a,P_CANDLE
        call patch

gt_ch:  ld a,(chand_st)         ; the pirate on the chandelier and its chain (206)
        inc a
        cp 6
        jr c,gt_c1
        xor a
gt_c1:  ld (chand_st),a
        push af
        add a,P_CHAND
        call patch
        pop af
gt_c2:  cp 3
        jr c,gt_c3
        sub 3
        jr gt_c2
gt_c3:  add a,P_CHAIN
        call patch

        ld hl,flip_wt           ; 369 for 1 s, 368 for 2 s (207)
        dec (hl)
        jr nz,gt_gr
        ld a,(flip_cur)
        xor 1
        ld (flip_cur),a
        ld (hl),10
        jr z,gt_f1
        ld (hl),20
gt_f1:  add a,P_FLIP
        call patch

gt_gr:  ld a,(grp_cur)          ; the pirates at the tables (208-210)
        cp 255
        jr z,gt_g3
        ld c,a
        ld a,(grp_st)
        ld e,a
        ld d,0
        ld hl,pingpong
        add hl,de
        ld b,(hl)               ; the picture (0-2)
        inc a
        ld (grp_st),a
        cp 6
        jr c,gt_g1
        ld a,255
        ld (grp_cur),a
gt_g1:  ld e,c
        ld hl,grp_shown
        add hl,de
        ld a,(hl)
        cp b
        jr z,gt_g3
        ld (hl),b
        ld a,c                  ; patch P_GROUPS + group x 3 + picture
        add a,a
        add a,c
        add a,b
        add a,P_GROUPS
        call patch
gt_g3:  ld hl,grp_wt
        dec (hl)
        ret nz
        ld a,4
        call rand_n
        add a,4
        ld (grp_wt),a
        ld a,NGROUPS
        call rand_n
        ld (grp_cur),a
        xor a
        ld (grp_st),a
        ret

pingpong:
        defb 0,1,2,2,1,0

rand_n:                         ; A = 0 .. n-1 (n in A, at most 128)
        push bc
        ld c,a
        ld a,(seed)
        ld b,a
        add a,a
        add a,a
        add a,b
        add a,0x17
        ld b,a
        ld a,r
        xor b
        ld (seed),a
        and 0x7F
rn_l:   cp c
        jr c,rn_x
        sub c
        jr rn_l
rn_x:   pop bc
        ret

; patch A: the object's picture into the room in the board's memory (the Z80: HMPR bit 7 puts the board's
; memory at 8000 (LEPR) and C000 (HEPR)), then the place marked for both screens
patch:  push ix
        push af                 ; the slot shows this picture now
        ld e,a
        ld d,0
        ld hl,patch_slot
        add hl,de
        ld e,(hl)
        ld hl,cur_pic
        add hl,de
        pop af
        ld (hl),a
        ld l,a
        ld h,0
        add hl,hl
        add hl,hl
        add hl,hl
        ld de,patch_tab
        add hl,de
        push hl
        pop ix                  ; IX = page, offset (2), x (2), y, width, height
        ld a,0x80
        out (HMPR),a
        ld a,(ix+0)
        add a,BIMG
        out (LEPR),a
        ld l,(ix+1)
        ld h,(ix+2)
        set 7,h                 ; the source at 8000 + offset
        ld c,(ix+5)             ; C = the room's row
        ld b,(ix+7)             ; B = rows
pt_row: push bc
        ld a,c                  ; the row's page and place: BIMG + row / 32, C000 + (row & 31) x 512 + x
        rrca
        rrca
        rrca
        rrca
        rrca
        and 7
        add a,BIMG
        out (HEPR),a
        ld a,c
        and 31
        add a,a
        add a,0xC0
        ld d,a
        ld e,0
        ld a,e                  ; + x (0-319)
        add a,(ix+3)
        ld e,a
        ld a,d
        adc a,(ix+4)
        ld d,a
        ld c,(ix+6)
        ld b,0
        ldir
        pop bc
        inc c
        djnz pt_row
        ld hl,dirty_a
        call mark
        ld hl,dirty_b
        call mark
        pop ix
        ret

mark:   ld a,(hl)               ; HL = a screen's marked places; IX the patch
        cp NDIRTY
        jr c,mk_ok
        ld a,255                ; full: that screen draws the whole window next time
        ld de,dirty_a
        or a
        sbc hl,de
        jr nz,mk_b
        ld (scr_a),a
        ret
mk_b:   ld (scr_b),a
        ret
mk_ok:  inc (hl)
        ld e,a
        add a,a
        add a,a
        add a,e
        inc a
        ld e,a
        ld d,0
        add hl,de
        ld a,(ix+3)
        ld (hl),a
        inc hl
        ld a,(ix+4)
        ld (hl),a
        inc hl
        ld a,(ix+5)
        ld (hl),a
        inc hl
        ld a,(ix+6)
        ld (hl),a
        inc hl
        ld a,(ix+7)
        ld (hl),a
        ret

; ---------------------------------------------------------------- drawing (the screen in HMPR at 8000)
draw_frame:
        ld a,(back)             ; IY = this screen's record, HL its marked places
        ld iy,scr_a
        ld hl,dirty_a
        cp SCRA
        jr z,df_r
        ld iy,scr_b
        ld hl,dirty_b
df_r:   push hl
        ld a,(cam)
        cp (iy+0)
        jr z,df_restore
        ld (iy+0),a
        call blit_room          ; the camera moved: the whole window
        pop hl
        ld (hl),0               ; (marked places in it already)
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
        pop hl                  ; then the marked places
        ld b,(hl)
        ld (hl),0
        inc hl
        ld a,b
        or a
        jr z,df_actors
dm_l:   push bc
        push hl
        call blit_marked
        pop hl
        ld de,5
        add hl,de
        pop bc
        djnz dm_l
df_actors:
        call sort_actors
        push iy
        pop hl
        inc hl                  ; HL = this screen's boxes, filled in as the actors are drawn
        ld de,order
        ld b,NACT
da_l:   push bc
        push de
        push hl
        ld a,(de)               ; IX = the next actor (by their feet: further back first)
        ld l,a
        ld h,0
        add hl,hl
        add hl,hl
        add hl,hl
        add hl,hl
        ld de,act
        add hl,de
        push hl
        pop ix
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
        ld a,c
        or a
        jr z,da_nf
        ld a,(ix+13)            ; behind the z-plane: the room in front of it over it again
        cp 1
        jr z,da_fg
        bit 1,(ix+4)
        jr z,da_nf
da_fg:  push hl
        call fg_over
        pop hl
da_nf:  pop de
        inc de
        pop bc
        djnz da_l
        ret

sort_actors:                    ; order = the actors by y, the smallest first (as SCUMM draws them)
        ld hl,order
        xor a
so_i:   ld (hl),a
        inc hl
        inc a
        cp NACT
        jr nz,so_i
        ld c,1
so_o:   ld b,c
so_j:   ld a,b
        or a
        jr z,so_n
        ld hl,order
        ld e,b
        ld d,0
        add hl,de
        ld a,(hl)
        call act_y
        ld e,a
        dec hl
        ld a,(hl)
        call act_y
        cp e
        jr c,so_n
        jr z,so_n
        ld a,(hl)               ; swap
        inc hl
        ld d,(hl)
        ld (hl),a
        dec hl
        ld (hl),d
        dec b
        jr so_j
so_n:   inc c
        ld a,c
        cp NACT
        jr nz,so_o
        ret
act_y:  push hl                 ; A = an actor -> its y
        push de
        ld l,a
        ld h,0
        add hl,hl
        add hl,hl
        add hl,hl
        add hl,hl
        ld de,act+2
        add hl,de
        ld a,(hl)
        pop de
        pop hl
        ret

; the room window: one job, 128 x 144 from the room at the camera
blit_room:
        ld a,(cam)
        ld l,a
        ld h,0
        ld e,0
        call room_src
        ld bc,0                 ; DST 8000
        ld d,ROOMH
        ld e,128
        jp room_job

; a marked place (HL -> room x (2), y, width, height) where it's in the window
blit_marked:
        ld e,(hl)
        inc hl
        ld d,(hl)
        inc hl
        push hl
        ld a,(cam)              ; DE = its left edge on the screen (signed)
        ld l,a
        ld h,0
        ex de,hl
        or a
        sbc hl,de
        ex de,hl
        pop hl
        ld a,(hl)               ; y
        inc hl
        ld c,(hl)               ; width
        inc hl
        ld b,(hl)               ; height
        ld l,a
        ld h,b                  ; L = y, H = height
        push hl
        call clip_x             ; DE left (signed), C width -> B x, C width (0: none)
        pop hl
        ld a,c
        or a
        ret z
        ld e,l
        ld d,h
        jp blit_box

; DE = a left edge on the screen in bytes (signed), C = width: B = the visible left edge, C = the visible
; width within 0-127 (0: none)
clip_x: bit 7,d
        jr z,cx_pos
        ld a,e                  ; off the left: width + left
        add a,c
        jr nc,cx_none           ; (wholly off: no carry... the left is at least -255)
        jr z,cx_none
        bit 7,a
        jr nz,cx_none
        ld c,a
        ld b,0
        jr cx_right
cx_pos: ld a,d
        or a
        jr nz,cx_none
        ld a,e
        cp 128
        jr nc,cx_none
        ld b,a
cx_right:
        ld a,128                ; at most 128 - x
        sub b
        cp c
        ret nc
        ld c,a
        ret
cx_none:
        ld c,0
        ret

; box: B = x byte, E = y, C = width, D = height: the room under it, at the camera
blit_box:
        push bc
        push de
        ld a,(cam)              ; HL = cam + x
        add a,b
        ld l,a
        ld a,0
        adc a,0
        ld h,a
        call room_src           ; (E = y)
        pop de
        pop bc
        push bc
        ld a,e                  ; DST = y x 128 + x
        call line_addr
        ld a,l
        or b
        ld l,a
        pop bc
        ld e,c                  ; E = width, D = height
        ld c,l
        ld b,h
        jp room_job

; E = a row, HL = a byte in it (0-319) -> job SRC: the room at BIMG x 16384 in the board's memory, 512
; bytes a row (so 144 rows are 72K: 17 bits)
room_src:
        ld a,e
        and 127
        add a,a
        add a,h
        ld h,a
        ld (job+0),hl
        ld a,e
        rlca
        and 1
        ld b,a
        ld a,(job+1)
        add a,(BIMG & 3) * 64
        ld (job+1),a
        ld a,BIMG >> 2
        adc a,b
        ld (job+2),a
        ret

; a copy from the room: SRC set; DST = 8000 + BC, D rows, E bytes
room_job:
        ld a,b
        or 0x80
        ld (job+4),a
        ld a,c
        ld (job+3),a
        ld a,e
        ld (job+5),a
        ld a,d
        ld (job+6),a
        ld hl,512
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
; ix = the actor. Draws it (see-through). Returns its box on the screen:
; B x byte, E y, C width (0: not on the screen), D height.
draw_actor:
        ld a,(ix+13)
        cp 1
        jr z,da_seq
        cp 2
        jr nz,da_walk
        ld a,(ix+14)            ; the cook in the kitchen: nothing
        or (ix+15)
        jp nz,da_none
da_walk:                        ; first + dir x frames + (walking ? 1 + (time / 6) mod (frames - 1) : 0)
        ld a,(ix+7)
        or a
        ld c,0
        jr nz,da_st
        ld l,(ix+8)
        ld h,(ix+9)
        ld a,6
        call div_hl_a
        ld a,(ix+11)
        dec a
        call div_hl_a
        inc a
        ld c,a
da_st:  ld a,(ix+3)
        or a
        ld a,(ix+10)
        jr z,da_r
        add a,(ix+11)
da_r:   add a,c
        jr da_fr
da_seq: ld l,(ix+8)             ; a sequence: the picture it's at
        ld h,(ix+9)
        ld a,(hl)
da_fr:  ld l,a                  ; IY = frame_tab + n x 8
        ld h,0
        add hl,hl
        add hl,hl
        add hl,hl
        ld de,frame_tab
        add hl,de
        push hl
        pop iy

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
        ld a,(iy+7)             ; the frame's see-through colour
        ld (job+12),a
        ld a,(act_mode)
        ld (job+13),a
        ld a,1
        ld (job+14),a
        call bl_job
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

a_skip: defb 0
a_x:    defb 0
a_y:    defb 0
a_w:    defb 0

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

; ---------------------------------------------------------------- the room in front of an actor
; B x byte, E y, C width, D height: the actor's box. Each piece of the room's z-plane that meets it is
; copied over it again (see-through: the piece's other pixels are its KEY), only where they meet.
fg_lo:  equ 0x705A
fg_ly:  equ 0x705B
fg_wd:  equ 0x705C
fg_hd:  equ 0x705D
fg_over:
        ld a,b
        ld (fg_sx),a
        ld a,e
        ld (fg_y),a
        ld a,c
        ld (fg_w),a
        ld a,d
        ld (fg_h),a
        ld hl,piece_tab         ; the room's z-plane
        ld b,NPIECES
fo_l:   push bc
        push hl
        push hl
        pop iy
        call fg_piece
        pop hl
        ld de,9
        add hl,de
        pop bc
        djnz fo_l
        ld hl,cur_pic           ; the objects': each slot's picture as it shows now
        ld b,NSLOTS
fs_l:   push bc
        push hl
        ld l,(hl)
        ld h,0
        ld e,l
        ld d,h
        add hl,hl
        add hl,hl
        add hl,hl
        add hl,de
        ld de,objfg_tab
        add hl,de
        push hl
        pop iy
        ld a,(iy+6)
        or a
        call nz,fg_piece
        pop hl
        inc hl
        pop bc
        djnz fs_l
        ret

fg_piece:                       ; IY = the piece: SRC (3), room x (2), y, width, height, KEY
        ld l,(iy+3)             ; its left edge on the screen (signed)
        ld h,(iy+4)
        ld a,(cam)
        ld e,a
        ld d,0
        or a
        sbc hl,de
        ld (fg_px),hl
        ld a,(fg_sx)            ; lo = max(left, box x)
        ld e,a
        ld d,0
        push hl
        or a
        sbc hl,de
        pop hl
        jp p,fp_1
        ex de,hl
fp_1:   push hl                 ; (lo)
        ld hl,(fg_px)           ; hi = min(left + width, box x + width)
        ld e,(iy+6)
        ld d,0
        add hl,de
        ld a,(fg_sx)
        ld e,a
        ld a,(fg_w)
        add a,e
        ld e,a
        ld d,0
        push hl
        or a
        sbc hl,de
        pop hl
        jp m,fp_2
        ex de,hl
fp_2:   pop de                  ; DE = lo, HL = hi
        or a
        sbc hl,de
        ret m
        ret z
        ld a,l
        ld (fg_wd),a
        ld a,e
        ld (fg_lo),a
        ld a,(iy+5)             ; lo y = max(piece y, box y)
        ld c,a
        ld a,(fg_y)
        cp c
        jr nc,fp_3
        ld a,c
fp_3:   ld (fg_ly),a
        ld b,a
        ld a,(iy+5)             ; hi y = min(piece y + height, box y + height)
        add a,(iy+7)
        ld c,a
        ld a,(fg_y)
        ld hl,fg_h
        add a,(hl)
        cp c
        jr c,fp_4
        ld a,c
fp_4:   sub b
        ret c
        ret z
        ld (fg_hd),a
        ; SRC = the piece + (lo y - piece y) x width + (lo - left)
        ld a,(fg_ly)
        sub (iy+5)
        ld e,(iy+6)
        call mul_a_e            ; HL = A x E
        ld a,(fg_lo)
        ld e,a
        ld d,0
        add hl,de
        ld de,(fg_px)
        or a
        sbc hl,de
        ld e,(iy+0)
        ld d,(iy+1)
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
        ld a,(fg_ly)            ; DST = 8000 + lo y x 128 + lo
        call line_addr
        ld a,(fg_lo)
        or l
        ld (job+3),a
        ld a,h
        ld (job+4),a
        ld a,(fg_wd)
        ld (job+5),a
        ld a,(fg_hd)
        ld (job+6),a
        ld l,(iy+6)
        ld h,0
        ld (job+7),hl
        ld hl,128
        ld (job+9),hl
        xor a
        ld (job+11),a
        ld a,(iy+8)
        ld (job+12),a
        ld a,(act_mode)
        ld (job+13),a
        ld a,1
        ld (job+14),a
        jp bl_job

mul_a_e:                        ; HL = A x E
        ld hl,0
        ld d,0
        or a
        ret z
        ld b,a
me_l:   add hl,de
        djnz me_l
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
        jp se_w
; START, LEN 65536 words (128K), LOOP the same, LOOPLEN 65536 words, PERIOD 322 (11015 Hz), VOLUME 64
mus_regs:
        defb 0,0x80,MUSPG, 0,0, 0,0x80,MUSPG, 0,0, 322 & 0xFF,322 >> 8, 64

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
        call print_at
        pop hl
pp_s:   ld a,(hl)               ; past the text
        inc hl
        or a
        jr nz,pp_s
        jr pp_l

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
; the game's state, from gt_acc: gt_acc, seed, cand_cur, chand_st, flip_cur, flip_wt, grp_cur, grp_st, grp_wt
var_init:
        defb 0,0x5A,0,0,0,10,255,0,5
var_init_end:

; actors: x (quarter pixels), y, facing, route flags, step (2), state, time / sequence (2),
; first frame / sequence (2: first, frames a direction), pause, kind, frames in the kitchen (2)
act_init:
        defw 50*4                               ; Guybrush, at the start of his route
        defb 130,0,0,0,0,0
        defw 0
        defb GB_FIRST,GB_NFR,60,0
        defw 0
        defw 630*4                              ; the cook, in the kitchen at first
        defb 121,1,2,0,0,0
        defw 0
        defb CK_FIRST,CK_NFR,80,2
        defw 150
        defw BOSS_X*4                           ; the important-looking pirates
        defb BOSS_Y,0,0,0,0,0
        defw boss_seq0,boss_seq0
        defb 0,1
        defw 0
        defw BOSS_X*4
        defb BOSS_Y,0,0,0,0,0
        defw boss_seq1,boss_seq1
        defb 0,1
        defw 0
        defw BOSS_X*4
        defb BOSS_Y,0,0,0,0,0
        defw boss_seq2,boss_seq2
        defb 0,1
        defw 0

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
