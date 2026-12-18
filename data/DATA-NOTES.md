# Streets, intersections and areas: what we've learned

Notes on the city's street and boundary data as we build it into `streets.json` and `data/boundaries/`: DataSF Streets – Active and Retired, List of Intersections, and the boundary sets. Each item says what we do about it. Add to this when the data surprises you. The Assessor's roll has its own notes in [assessor/DATA-NOTES.md](assessor/DATA-NOTES.md), and the map layers in [tiles/DATA-NOTES.md](tiles/DATA-NOTES.md).

## Streets (CNN segments)

1. **Some segments have no corner ids.** 781 segments have a from or to node (`fn` / `tn`) of 0. Block Party gives each the real corner within 15 m, else a made-up one (ids from 900000000, shared within 2 m), and drops node 0 (`Logic.load`). The fix should move here.
2. **The line doesn't always run from `f_st` to `t_st`.** One-way direction (`oneway` F / T) is relative to `f_st` → `t_st`, so compare the line's ends to the from-intersection before drawing an arrow.
3. **A segment naming its own street as a cross street is only a hint of a dead end.** Of about 500 such segments only about 120 are dead ends. We work dead ends out from the network instead (see the README).
4. **Ends that touch with no shared corner.** About 36 ends touch another street's line without an intersection between them (Comerford St meets Church and Sanchez; private streets around Stonestown and Sunnyside). Block Party counts an end within 1.5 m of another drivable, non-freeway street as open.
5. **Placeholder cross-street names** like "START: 1-99 BLOCK". Block Party uses the touching street's name there.
6. **Paper streets continue real ones.** The city often carries a street past its last drivable block as a paper segment (20th St past Noe, Cumberland St past Church). They don't count as a way through.
7. **Streets with gaps.** Some streets stop and start again (matched by position along the street in `match_blocks.py`), and some intersections are recorded as two nearby points.
8. **Two date formats.** The API writes `2013-11-07T00:00:00.000` and the site's Export writes `11/07/2013`. `ymd()` stores both as YYYY-MM-DD.

## Intersections

9. **The intersections file has no coordinates**, so we take them from the segments. For about 615 of about 9,800 intersections it names a street that no segment touches at that corner. We keep those names as extras and warn when the file is missing.

## Neighborhoods and districts

10. **The streets file's `nhood` is DPW's realtor-style neighborhood**, not the city's `analysis_neighborhood`, and the two disagree on many blocks (Valencia between 20th and Liberty: Inner Mission vs Mission). Boundary streets can sit on either side. We test each block against every set at 25/50/75% along it, so a block on a border gets both names, most-covered first.
11. **Area names have other spellings** ("Calle 24", "SoMa Pilipinas", district numbers with and without "District"). They all live in `data/aliases.json`, nowhere else.
12. **Some sets aren't from DataSF's own copy.** The Bay Area counties are from a California county boundaries file (DataSF `wamw-vt4s` didn't fit); the Bay Area ZIPs from DataSF's CSV export. See `sources.json`.

## Getting the data

13. **This sandbox can't reach DataSF** (nor the Terrarium elevation tiles). The Actions can; otherwise ask John for an Export.
