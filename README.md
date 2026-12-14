# Monkey Island blitter demo (SAM Coupé + SamFPGA)

Goal: a like-for-like comparison with Adrian's SAM port of Monkey Island. The SCUMM Bar (room 28) scrolls
as Guybrush walks across it, two pirates walk too, all drawn by the SamFPGA blitter (V2 build 208+),
frames a second on screen, and SAMantha plays the music. All graphics and music come from the owner's
own copy of the game's files (MI1.DAT, MUSIC.SND). **None of that data is ever committed** (.gitignore).

## Status (14 Dec 2026, evening)

- Done: MI1.DAT's format (below); `tools/mi4s.py` reads rooms and costumes; `tools/art.py MI1.DAT`
  writes `tools/build/art.bin` (room + 42 actor frames, 80K) and `build/data.asm` (font, palette, frame
  table, 3,952 fix-ups). Checked by rendering: the room and the walk cycles look right.
- `tools/build.sh MI1.DAT` (pyz80 1.3.0 from pip): art, `miblit.asm` (17K), `mkdisk.py` -> `build/monkey.mgt`
  ("AUTOmonkey", CODE 81920,376832: program padded to 32K, art, 256K of music as zeros) and
  `build/music_map.json` (where the music's bytes go in the image: 515 runs).
- Fixed on 14 Dec: 4 out-of-range `jr`; fix-ups for a see-through right pixel put the colour in the wrong
  nibble; walk frame used only the low byte of time/6; music_tick moved LOOP at the change-over (now
  half-way through a block); the frame interrupt was counted twice while INT stayed low (as samvid). On
  blitter version 4+ (build 210 on) the actors use MODE 0x22 (see-through by nibble) and skip the fix-ups.
- `tools/test_miblit.py` runs it in Sam-FPGA's SAM + blitter model (tools/scrolldemo): both blitter kinds
  pass (art and music copied in, flips, camera 0-192, interrupts counted once, SAMantha set up, SPACE).
- **On the card: `/Demos/monkeyblit.mgt`** (music filled in on the board's page from MUSIC.SND entry 7,
  read back and compared: identical). Not yet run on the SAM. Run it from the File Manager or
  `POST /api/fat/run?path=/Demos/monkeyblit.mgt`. To do: the owner's look, FPS against the real game.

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
