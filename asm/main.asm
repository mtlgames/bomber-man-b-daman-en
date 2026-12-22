; Code changes of the English build (build.py applies them after the graphics are in place).
;
; Player names: the original keeps 4 letters of 16x16 pixels, a 16-bit code each. The English build keeps 8 letters of
; 8x16 pixels in the same 8 bytes: one byte each, row << 4 | column of the name-entry grid, 86 = blank. The grid has a
; single page (tools/names.py draws it), and page 1 of the original holds the half-width letters: the left two tiles of a
; cell there are the picture of the letter with that code.
;
; Points: "ten" after a score is 2 letters (4 tiles) in the original, 6 tiles here.
;
; Code runs in the 80-BF mirror, where low RAM is in every bank. M = 8 bit, X = 16 bit unless noted.

hirom

!free_start = $C2E8E0     ; build.py keeps 02E8DC-02F3FF clear
!free_end = $C2F400

!grid_col = $49
!grid_row = $4A
!page = $51
!name = $0D8B             ; the name being typed or shown, 8 bytes
!length = $0D93
!rank_names = $0DC0       ; 5 x 8 bytes
!blank = $86
!map_word = $E35E         ; $5C column, $5D row, !page -> $5E: long pointer to the cell's four tile words
!copy_tile = $E270        ; Y offset of the tile word, X VRAM word address, $5C a buffer in bank 7F


; --- new code ---------------------------------------------------------------------------------------------------------

org !free_start
ten_stage_words:          ; build.py writes these: two rows of six tilemap words
    fill 24
ten_file_words:
    fill 24

macro draw_names(source, table, count)
    ldx #$0000
?next:
    phx
    rep #$20
    txa
    and #$0001
    asl #4
    sta $5E               ; the table has an address for every second letter
    txa
    and #$FFFE
    tax
    lda.l <table>,x
    clc
    adc $5E
    tay
    lda $01,s
    tax
    sep #$20
    lda <source>,x
    jsr name_draw
    plx
    inx
    cpx.w #<count>
    bne ?next
    rtl
endmacro

names_ranking:
    %draw_names(!rank_names, $C1C074, 40)

names_certificate:
    %draw_names(!name, $C2AE03, 8)

; A = letter code, Y = VRAM word address of its upper tile
name_draw:
    phb
    phk
    plb
    pha
    and #$0F
    sta $5C
    pla
    lsr #4
    sta $5D
    lda !page
    pha
    lda #$01
    sta !page
    rep #$20              ; stack: 1 = buffer, 3 = VRAM address, 5 = column and row
    lda $5C
    pha
    phy
    tya
    and #$0010            ; the upload runs at the next vertical blank, so neighbours take turns with four buffers,
    asl #6                ; as in the original: 7000 and 7200, 7400 and 7600
    ora #$7000
    pha
    sep #$20
    jsr !map_word
    ldy #$0000
    rep #$20
    lda $01,s
    sta $5C
    lda $03,s
    tax
    sep #$20
    jsr !copy_tile
    rep #$20
    lda $05,s
    sta $5C
    sep #$20
    jsr !map_word
    ldy #$0040
    rep #$20
    lda $01,s
    ora #$0200
    sta $5C
    lda $03,s
    clc
    adc #$0100
    tax
    pla
    pla
    pla
    sep #$20
    jsr !copy_tile
    pla
    sta !page
    plb
    rts

; A = letter code, X = its place in the name (0-7)
name_put:
    sta !name,x
    pha
    rep #$20
    txa
    asl #4
    clc
    adc #$7E80
    tay
    sep #$20
    pla
    bra name_draw

; The letter under the cursor goes into the name. Z set: it was END
name_type:
    rep #$20
    lda !length
    and #$00FF
    tax
    sep #$20
    lda !grid_row
    asl #4
    ora !grid_col
    cmp #$89
    beq .end
    jsr name_put
    lda #$01
.end:
    rts

ten_stage:
    rep #$20
    ldx #$000A
.next:
    lda.l ten_stage_words,x
    sta $7F8114,x
    lda.l ten_stage_words+12,x
    sta $7F8214,x
    dex #2
    bpl .next
    sep #$20
    rtl

; X = 0 for the upper row, 12 for the lower one
ten_file:
    rep #$20
    ldy #$0014
.next:
    lda.l ten_file_words,x
    sta [$62],y
    inx #2
    iny #2
    cpy #$0020
    bne .next
    sep #$20
    rtl

!staff_script = $C2EC00   ; tables of tools/staff.py, which build.py writes: 4-byte records,
!staff_sheets = $C2EF00   ; and pointers to the pointers of the sprite sheets
!staff_end = $C2F100

assert pc() <= !staff_script
assert !staff_end <= !free_end


; --- hooks ------------------------------------------------------------------------------------------------------------

org $C1C04B               ; ranking: draw five names
    jsl names_ranking-$400000
    rts

org $C2ADDA               ; certificate: draw the name
    jsl names_certificate-$400000
    rts

org $C2DEAD               ; name entry starts: an empty name
    ldx.w #!blank<<8|!blank

org $C2DF9B               ; no page tabs in row 8
    db $80                ; bne -> bra

org $C2DFC6
    cmp.b #$08            ; letters

org $C2E015
name_done:

org $C2DFF1
name_typed:

org $C2DFCA
    jsr name_type
    beq name_done
    bra name_typed

org $C2DFFC
    adc.w #$0008          ; the underscore moves by one letter

org $C2E007
    cmp.b #$08

org $C2E07E
name_erased:

org $C2E06A               ; A (16 bit) = place of the letter to erase
    tax
    sep #$20
    lda.b #!blank
    jsr name_put
    bra name_erased

org $C2E086
    sbc.w #$0008

org $C1B629
stage_copied:

org $C1B612               ; points after a stage
    jsl ten_stage-$400000
    bra stage_copied

org $C1B649
    lda.w #$0020          ; bytes per row

org $C1B66A
    lda.w #$0020

org $C1CCA9
file_upper:

org $C1CC97               ; points on the file select
    ldx.w #$0000
    jsl ten_file-$400000
    bra file_upper

org $C1CCDE
file_lower:

org $C1CCCC
    ldx.w #$000C
    jsl ten_file-$400000
    bra file_lower

org $C1CC8C
    lda.w #$0020

org $C1CCC1
    lda.w #$0020

org $C2925C               ; editor: the left help text is wiped and drawn one column further to the left, on either of
    ldx.w #$00C1          ; its two pages
org $C29263
    ldx.w #$04C1
org $C29405
    ldx.w #$00C1
org $C2940C
    ldx.w #$04C1

org $C2C598               ; staff roll: the new script and sheet list
    lda.w !staff_script,y
org $C2C5D1
    lda.w !staff_script,y
org $C2C5D7
    lda.w !staff_script+1,y
org $C2C5DC
    lda.w !staff_script+2,y
org $C2C5E2
    lda.w !staff_script+3,y
org $C2C5EA
    lda.w !staff_script+1,y
org $C2C5F1
    lda.w !staff_script+1,y
org $C2C5F6
    lda.w !staff_script+3,y
org $C2C603
    lda.w !staff_sheets,y
org $C2C60A
    lda.w !staff_sheets+2,y
