# The Assessor's roll: what we've learned

Notes from building the Assessor data (#233) from the [secured property tax roll](https://data.sf.gov/Housing-and-Buildings/Assessor-Historical-Secured-Property-Tax-Rolls/wv5m-vpq2/about_data) (DataSF `wv5m-vpq2`) and SF Planning's parcel outlines. They're for anyone using this data, and for whoever works on `scripts/build_assessor.py` next. Numbers are from the 2026-12-15 pull unless noted. Each item says what we do about it. Add to this when the data surprises you.

## Words we use

1. **Lot:** one row on the roll, with its own block-and-lot number (`blklot`, e.g. `3609042`). **Each condo unit is a lot.**
2. **Parcel:** the piece of land a lot is on: the roll's `mapblklot`. For most lots it's the lot itself; a condo building's units all share one parcel. Apps draw parcels and add their lots up. (We called these "outlines" until 2026-12-18; the summaries' `parcels` field was `outlines`.)
3. **Assessor block:** a lot number's first four characters, plus any letter (`3609`, `3735A`). Not a city block between four streets: a few are odd shapes.

## Condos

4. **Planning's parcel map has a copy of the building's outline for every condo unit, stacked.** A 20-unit condo is 20 identical shapes on top of each other, each with its own lot number. Drawn as they come, fills stack and get darker, a click hits the top copy only, and a filter that hides some units still shows the others. Apps draw one parcel per `mapblklot` (lots that a filter hides are drawn fully transparent rather than removed) and add the units up. #243 is about removing the copies at the source.
5. **The roll's lot area is close for single lots but often wrong for condos.** We use the parcel's area measured on our parcels tiles instead, and fall back to the roll's only when the parcel isn't in the tiles. Measuring had its own trap: the stacked copies (item 4) counted a condo's area once per unit until we counted each parcel once per tile (#239).
6. **How many:** 8,890 parcels have more than one lot; 4,698 of them have two, and the largest has 1,222.

## Sales

7. **Some rolls didn't update sale dates.** The 2017, 2020 and 2025 rolls repeat the previous year's dates. We take every distinct sale date a lot shows in any roll, so a sale missing from one roll still counts.
8. **Before 2007 we only know each lot's latest sale** as of the 2007 roll. Earlier sales aren't anywhere in the data, so sales by year start in 2007 (`sales_yr`); a decade chart would undercount the 1980s and 1990s.
9. **The latest year or two run low.** A sale reaches the roll a year or more after it's recorded.
10. **Each condo unit's sale counts.** A new condo building shows up as a spike: block 3616's 2014 building gives 115 sales in 2015.

## Year built

11. **1900 is often a placeholder for "old".** 12,850 lots say 1900. Before 1900, 1,719 lots, mostly on round years (1880, 1890). We keep the numbers as given and say so wherever year built shows.
12. **Year built changes from roll to roll, and that's usually a correction, not a rebuild.** Lot 3616061 says 2004 until 2021, then 1907. So we don't read building work from year built (item 15). For a parcel's year built we take the most common year among its lots on the latest roll.
13. **It's clumpy.** Many blocks were built within a decade or two, so a decade chart can be one tall bar. We keep yearly counts too (`built_yr`).
14. **Year built in the 1900s decade mixes three things:** the 1900 placeholder, real 1901–1905 buildings, and the rebuilding after the 1906 earthquake and fire. Charts by decade should split it into 1900, 1901–05 and 1906–09, and mark 1900 as often a placeholder.

## Building work

15. **There's no field for construction.** We read it from each lot's history, year to year from 2008: the building's area grew by 10% and 200 sq ft or more, or it gained a story (`GROW_SHARE`, `GROW_SQFT` in `work_events()`). Checked by hand on blocks 3609, 3616, 1425 and 3610; for example 3616003 went from 2,500 to 3,699 sq ft and from one story to two.
16. **New parcels are mostly condo conversions, not new buildings.** A parcel whose lots all first appear after 2007 has three usual causes. On blocks 3609, 3616, 1425 and 3610, 13 new parcels split this way:
    - **Older buildings turned into condos (8):** two or three condo units in a building from 1890–1910, often a TIC converting.
    - **New buildings (2):** 2014 with 115 units, and 2025 with 15 units.
    - **Commercial lots split or renumbered (3)**, on Mission St.

    The summaries keep them apart (`condo_yr`, `newbldg_yr`, `remap_yr`; `kind` in `work_events()`). A new parcel is a new building when its year built is within 3 years of when it appears (`NEW_BUILT_YEARS`); else condo when its lots are condo units (property class `Z…`); else a split or renumbering.

## Values

17. **Assessed, not market, value.** Prop 13 lets assessed value rise at most 2% a year until a sale or new construction, then resets it. Lots held a long time read far below market. We give land value per sq ft for all parcels and for those sold in the last 5 sale years, which are closer to market (city medians $163 and $533).
18. **The spread is wide.** Assessed value per lot: 10th percentile $127K, median $819K, 90th percentile $3.1M; 18% under $250K, 7.6% under $100K, 1.3% under $50K. 71% of lots list one unit.

## Homeowner's exemption

19. **It's claimed, so it undercounts owners who live there.** We only ever give a share for a block or area with at least 10 home lots, rounded to the nearest 10%, and never for one lot.

## Joining

20. **Lots join to parcels cleanly.** Every lot on the roll finds its `mapblklot` in Parcels – Active and Retired, and 99.3% of parcels are in our parcels tiles.
21. **Addresses are packed.** `property_location` packs the street number range, name, type and unit into fixed-width pieces; `address()` turns it into "2400–2402 Mission St".

## The download

22. **It's big.** 3,934,467 rows for 2007–2025 (about 211,000 lots a year), 1.82 GB as CSV, 191 MB gzipped. The Assessor profile Action pulls it into R2; this sandbox can't reach DataSF.

23. **Counting condo units outvotes a block's history.** Each condo unit is its own lot with its building's year, so a median over lots made a block with one new 300-unit building read as built in the 2000s (block 3730 in SoMa: 2005, though most of its parcels are from the 1910s). `built_median` is now over parcels, one year each (the same years as the `built_dec` / `built_yr` charts): 388 of 4,504 blocks moved 20 years or more. A block whose median is exactly 1900 usually means "mostly old, year unknown" (item 11); `built_1900` says how many parcels give that year.

24. **A block's spread mixes homes with everything else.** `value_min` / `value_max` are per taxable parcel: shops, apartment buildings and lots together, and a condo building is one parcel with its units added up, so block 3617 runs from $79K to $13.5M. `home_value_min` / `median` / `max` use only lots with use code SRES, which is one home per lot (houses, class D, and condo units, class Z), each on its own. Flats and apartment buildings are MRES, one lot for several homes, so they're left out. `home_land_psf_min` / `max` use parcels where every lot is SRES.
