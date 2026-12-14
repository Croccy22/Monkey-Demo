# Monkey Island blitter demo (SAM Coupé + SamFPGA)

Goal: a like-for-like comparison with Adrian's SAM port of Monkey Island. The SCUMM Bar (room 28) scrolls
as Guybrush walks across it, two pirates walk too, all drawn by the SamFPGA blitter (V2 build 208+),
frames a second on screen, and SAMantha plays the music. All graphics and music come from the owner's
own copy of the game's files (MI1.DAT, MUSIC.SND). **None of that data is ever committed** (.gitignore).

## Status (14 Dec 2026, handed over mid-work)

- Done: MI1.DAT's format (below); `tools/mi4s.py` reads rooms and costumes; `tools/art.py MI1.DAT`
  writes `tools/build/art.bin` (room + 42 actor frames, 80K) and `build/data.asm` (font, palette, frame
  table, 3,952 fix-ups). Checked by rendering: the room and the walk cycles look right.
- `tools/miblit.asm` **assembles** (`tools/build.sh MI1.DAT`, pyz80 1.3.0 from pip): 16,987 bytes. Fixed on
  14 Dec: 4 out-of-range `jr` in draw_actor's clipping; fix-ups for a see-through right pixel wrote the
  left pixel's colour into the right nibble (now shifted up); the walk frame used only the low byte of
  time/6; music_tick moved LOOP at the block change-over (racy) instead of half-way through. Not yet run.
- To do: `mkdisk.py` (one AUTO CODE file at page 4: program padded to 32K, art, then 256K of music; only
  one copy, it won't fit twice), fill the music in on the board's web page (below), test on the SAM
  through Chrome (hands-free loop as in Sam-FPGA's PROJECT_NOTES, 13 Dec), measure FPS against the real game.
- Owner still to answer: which MUSIC.SND track is the SCUMM Bar.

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

## MUSIC.SND (on the card: Games/Sam/Monkey Island)

- 9-byte SAM header, "SAMMUSC1", 24 tracks, period 322 (11,015 Hz), name. Table at 0x200: 24 x 6 bytes:
  CD start (min, sec, frame) and length (3 bytes LE). Samples signed 8-bit mono from 0x300, tracks back
  to back (start = 0x300 + the lengths before it). SAMantha plays them as they are.
- The demo holds 256K (23.8 s) looped on channels 0 and 1, as two 128K blocks, switching LOOP half-way
  through each (`music_tick`). The plan: build the .mgt here with zeros where the music goes and a list of
  where each byte lands; Chrome on samfpga.local fetches the track's bytes from MUSIC.SND, writes them in,
  uploads the finished .mgt to the card (no game data passes through the chat or GitHub).

## Files

- `tools/mi4s.py` MI1.DAT reader · `tools/art.py` extractor · `tools/miblit.asm` the demo (pyz80)
- `tools/fonts.py`, `tools/snap128.py` copied from Sam-FPGA (font, .mgt writer)
- `analysis/` disassembler, AUTOmain.O disassembly, preview helpers
