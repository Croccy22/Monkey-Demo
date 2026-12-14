# Monkey Island blitter demo (SAM Coupé + SamFPGA)

Goal: a like-for-like comparison with Adrian's SAM port of Monkey Island. The SCUMM Bar (room 28) scrolls
as Guybrush walks across it, two pirates walk too, all drawn by the SamFPGA blitter (V2 build 208+),
frames a second on screen, and SAMantha plays the music. All graphics and music come from the owner's
own copy of the game's files (MI1.DAT, MUSIC.SND). **None of that data is ever committed** (.gitignore).

## Status (14 Dec 2026, late evening)

- **Version 2, the scene as the game shows it** (owner: the first SAM port struggled with this scene):
  every object picture from room 28 and its scripts' animation on the game's clock (10 ticks a second):
  the pirate on the chandelier and its chain (206), the candle (200), 368/369 (207), the nine pirate
  groups at the tables (208-210), the three important-looking pirates (actor 3, costume 24, anim 6, each
  its own sequence), the cook (actor 6, costume 26) in and out of the kitchen behind the post and the
  round table (the z-plane), and Guybrush walking with the camera following. Music: 128K (11.9 s) looped.
- How it draws: the room lives in the board's memory, 512 bytes a row; a changed object is copied into it
  by the Z80 (a patch: the clean room with that picture on it) and marked for both screens; each frame on
  the hidden screen either the whole window (camera moved) or the actors' old boxes and the marked places,
  then the actors (see-through by nibble), then the z-plane pieces over the cook.
- Owner's test of version 2 (21:16): 19 fps scrolling, 44 still; the layering wrong. Fixed: the actors
  are drawn in order of their feet (as SCUMM), Guybrush and the cook follow routes through the room's walk
  boxes (resource word 1: 11 boxes of 20 bytes, 4 corners and a mask; x 43-330 by the tables mask 1), and
  an actor in a mask-1 box (and the important-looking pirates) gets the room's z-plane over it again, and
  the in-front parts of whatever picture each object shows (an object's own z-plane replaces the room's
  under it). Version 2.1 goes on as `/Demos/monkeyblit3.mgt`.
- `test_miblit.py` (Sam-FPGA's model): both blitter kinds pass. Version 1 is on the card as
  `/Demos/monkeyblit.mgt` (owner: 25 fps scrolling, 50 still); version 2 goes on as `/Demos/monkeyblit2.mgt`.

## Room 28's data (the SAM port's MI1.DAT)

- Header: +4 objects (52). Resource (+0x20): word 0 = the object table (16 bytes each: id, x/8, y/8, w/8,
  h, ..., walk x, walk y, ..., its code); +0x10 palette; +0x29D/+0x2A3 entry and local scripts (21: id and
  offset); last 256 bytes the colour map.
- After it, one packed stream: the background (w x h / 2), 85 bytes, the z-plane (w / 8 a row), more; then
  for objects 3-52 a 2-byte length and a packed picture (ending 0xFF): 1 byte, w x h / 2 pixels (a whole
  rectangle, background included), w / 8 x h of the object's own z-plane. SCUMM draws the lower table
  entries last (the mugs over the pirates). `mi4s.room_objects()`.

## The SCUMM Bar's music: MUSIC.SND entry 7

- Room 28's entry script ends `if !isSoundRunning(var 75) startSound(var 75)`; script 1 sets var 75 = 101
  (151 when var 48 = 4, Roland).
- The music driver in AUTOmain.O runs at file offset - 0x56F8 (from &8000). At &8043: sound - 99 indexes
  the byte table at &808B (the original CD track: 100 -> 12, **101 -> 8**, 102 -> 15 ...). Its play
  routine (&85F9) reads that track's 3-byte entry in MUSIC.SND's index, then the 6-byte entry.

## MI1.DAT ("MI4S", the SAM port's data file)

- Header 0x18 bytes ("MI4S", version 2, counts 100 rooms, 200, 200, 200, 5, 4). Then tables of 6-byte
  entries, offset (3 bytes LE) + size (3 bytes LE), 0 = not in this file: rooms at 0x18, scripts at 0x270,
  costumes at 0x720, sounds at 0xBD0, charsets at 0x1080 (5).
- Rooms present: 10, 17, 28 (SCUMM Bar, 640 x 144), 33 (1008 wide), 35, 38, 79, 81, 94, 96.
- Room blob: 32-byte header (w, h, ..., word at +10 = resource length). Resource from +0x20: the SAM
  palette (16 bytes) at room +0x30; the 256 -> 16 colour map (for costumes) is the resource's last 256
  bytes. Then the background, packed: 0x00-0x7F = n+1 literals, 0x80-0xFF = (n & 0x7F) + 3 bytes from a
  16-bit LE distance back; it starts 2 bytes after the resource (a 2-byte word first), row-major, SAM mode 4.
- Costumes: SCUMM v4/v5 classic format ('CO', format 0x58 = 16 colours, 4-bit RLE column-major pictures,
  offsets from the blob start). Costume 1 = Guybrush (walk anim 9: body pictures 9-14, head from anim 5),
  32 and 54 = pirates. Costume palettes are VGA indexes: through the room's 256 -> 16 map.
- Game code: AUTOmain.O runs at 0; `analysis/main.dis` is its disassembly. Palette: 16 SAM colours at
  &71BB from the room resource +0x10, remapped through &719B/&71AB, OTDR to port 248 (&42B2).

## MUSIC.SND (on the card: Games/Sam/Monkey Island, 31,117,312 bytes)

- 9-byte SAM header, then "SAMMUSC1"; +0x16 39 (its "disks"); +0x19 period 322 (11,015 Hz); +0x1B the
  entry table's sector (1); +0x1F the name; +0x43 the index's sector (2). Sectors are 512 bytes.
- Index at 0x400: 3 bytes per original CD track: entry number (word, FFFF = none), bit 0 of the third =
  loops. Track 8 -> entry 7, loops.
- Entries at 0x200, 24 x 6 bytes: disk (byte), sector in it (word), length in bytes (3, LE). Start =
  (disk x 1560 + sector) x 512 (1560: an MGT disk's sectors). Entry 7: sector 15008 (7,684,096),
  1,532,177 bytes (139 s). Samples signed 8-bit mono; SAMantha plays them as they are.
- The demo holds the first 256K (23.8 s) looped on channels 0 and 1, as two 128K blocks, switching LOOP
  half-way through each (`music_tick`). It goes into the image on the board's web page (Chrome on
  samfpga.local streams MUSIC.SND, takes the bytes, writes them through music_map.json, uploads). The
  board's server does one request at a time and keeps sending a file after the page has stopped
  reading it, so read MUSIC.SND once and wait for it to finish.

## Files

- `tools/mi4s.py` MI1.DAT reader · `tools/art.py` extractor · `tools/miblit.asm` the demo (pyz80) ·
  `tools/mkdisk.py` the disk · `tools/test_miblit.py` the model test · `tools/build.sh` all of it
- `tools/fonts.py`, `tools/snap128.py` copied from Sam-FPGA (font, .mgt writer)
- `analysis/` disassembler, AUTOmain.O disassembly, preview helpers
