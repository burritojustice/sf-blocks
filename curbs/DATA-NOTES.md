# SFMTA Digital Curb: what we've learned

Notes from building the [SF Curbs & Parking](https://burritojustice.github.io/sf-blocks/curbs/) map (#108) on SFMTA's [Digital Curb API](https://www.sfmta.com/DigitalCurb) (CDS 1.1). They're for anyone using this data, and for SFMTA if they want to know what trips people up. Numbers are from our weekly pulls (2026-12-05 and 2026-12-07) unless noted. Each item says what we do about it.

## Getting the data

1. **No CORS headers.** A web page can't call the API directly. We go through our own [gateway](../gateway/), a small Cloudflare Worker that adds the headers and caches answers.
2. **500 zones per answer, no paging.** `/zones?min_lat=…` stops at 500 with no sign that it stopped. We ask in squares of 0.004° and split any square that comes back full into four. A citywide pull asks about 2,040 squares.
3. **Rules come one at a time.** Each zone lists its rule ids (`curb_policy_ids`), and each rule is a separate `/policies/{id}` request. There's no bulk download. A citywide pull names about 17,500 rules.
4. **Heavy rate limiting.** A full pull makes about 21,500 requests and gets about 5,500 "429 Too Many Requests" back. With waits and retries (about 7,600), it takes 4.5 hours, so our weekly pull runs over several GitHub Actions jobs and carries on where it stopped. On the map, rules are asked for two at a time, with up to 7 retries.
5. **About 1 in 6 rules can't be found.** About 2,950 of the 17,500 rule ids that zones name answer "404 not found" every time we ask. Zones still point at them, so some of a zone's rules are always missing; 11 zones citywide end up with no rules we can read.
6. **Random "not found".** Some rules that exist answer 404 now and then, and answer normally a moment later. We retry a 404 once before believing it.
7. **One rule on nearly every zone never loads.** `50396405-0200-4cab-e063-501d240a3d71` is on almost every zone and never answers, so we skip it.
8. **Slow answers.** A single rule can hang for a long time before answering, so the map stops waiting after a few seconds and fills it in when it arrives.

## Zones

9. **`length` is often wrong.** It matches the zone's own line within 10% for about 80% of zones; the rest are off, some by kilometers. We measure the line instead.
10. **`num_spaces` undercounts.** It's worked out for each zone on its own and rounded down, and curb is cut into short zones at every driveway. On blocks like 33rd Ave in the Outer Sunset (3–4 m driveways with 4–5 m of curb between), most pieces count 0 spaces even though a car parks in each gap. We join touching parking zones on a side and count one car per 3.8 m, plus one per 6.1 m after that; metered stretches keep SFMTA's count (one per meter).
11. **No parking angle.** Nothing says whether parking is parallel, angled or perpendicular, so any count from length, ours or SFMTA's, is low where cars park at an angle. We found West Portal's 45° parking about 50% low, and 90° parking much lower.
12. **Every driveway has the same rule** (no parking, all day, purpose "driveway"). The data can't tell a driveway a household parks across from one signed "No parking". We treat driveways as not parking on sides where everything else is red (about 1,575 of 19,865 block sides with driveways).
13. **No curb colors.** Paint (red, yellow, white, blue, green) isn't a field; we infer it from the rules (activity, purpose, user class, limits, rates).
14. **Zones can overlap.** Some stretches have more than one zone on top of each other with rules for different hours, so adding up zone lengths can count a stretch twice.
15. **Some fields are missing.** On a sample of 11,444 zones: about 1% have no `num_spaces`, 1.2% no `street_name`, and 0.7% no `cross_street_end_name`. Street names are in capitals.
16. **Lines aren't tied to street ids.** Zones carry street names but not the city's street (CNN) ids. We match each to a street and side by distance and direction: 99.2% place on a street side and 98.4% on an assessor block. SFMTA's lines run about 5.7 m (median) from the street centerlines.
17. **RPP areas are words in a rule.** Permit areas appear as user classes like "residential permit z", not as a code or field on the zone.

- **Zone ids:** we name zones by the start of SFMTA's `curb_zone_id`. Six characters left 3,229 of 357,000 zones sharing theirs; eight (since 2026-12-11) leaves about 15, and the build logs any. Old six-character links still open a zone that starts that way.

## Rules

18. **No names or descriptions.** A rule has activities, purposes, user classes, limits, rates and times, but no title or sign text, so there's nothing to show a person but what we build from the parts.
19. **Times cross midnight** (e.g. 18:00–02:00) and rules are ranked by `priority` when they overlap. Both are allowed by CDS, but every reader has to handle them.
20. **Rule ids get re-issued.** Between 2026-12-05 and 2026-12-07, 425 zones got a different set of rule ids with no change in what kind of curb they are. A diff by rule id alone overstates change, so we split "kind" changes from "rules only" changes.

- **Permit exemptions drop out on street-cleaning days.** In 7,708 of 25,728 zones that have a residential permit exemption, a time limit and street cleaning (2026-12-07 pull), the exemption leaves out the cleaning day entirely, so read literally the time limit binds permit holders all that day, not just during the two hours of cleaning. It clusters by permit area (Q 92%, W 83%, P 81%, HV 74%, X 72%, I 68%, S 63%; H, T, N, M under 2%) and by date (zones last updated in 2020: 50%; 2019: 29%; 2024: 15%), which looks like how areas were entered rather than real signs. The data has no field for who entered a zone. We assume the exemption holds outside the cleaning hours. Full list by zone: #219.
- **Other rule problems** (#219, CSV by zone): the same policy listed more than once; times that end before they start and aren't overnight (loading 06:00–02:00); rules always under a higher-priority rule (meter rates under an all-week "no parking"); two different rules at the same times and priority (2 hr and 4 hr); times written as spreadsheet dates (`12/30/1899 8:00:00 AM`) or `7:00`, and `tues`.
- **Double curbs:** about 4,400 zones overlap another zone on the same curb for 5 m or more (#219).

## Dates and change

21. **`last_updated_date` doesn't move when a zone's rules change.** The curb on Divisadero between Fell and Hayes went from loading to passenger loading between our pulls, but its date stayed 2019-09-23. We label it "SFMTA's date" and keep our own record of changes, by pull.
22. **`published_date` is the day you ask.** Every zone gets a fresh one, so it can't be used to find changes.
23. **A pull can miss zones.** 9 zones on 27th Ave between California and Clement showed up as "new" in the 2026-12-07 pull, mixed in among their neighbors, with SFMTA dates from 2019 and 2022 and nothing gone. They almost certainly existed on 2026-12-05 and that pull's answers left them out. So "new" in one pull isn't proof a curb was just added; we'll watch whether this repeats.
24. **No change feed.** There's no "changed since" query, so the only way to see what changed is to pull everything and compare. We keep each pull in R2 and each pull's changes in `data/curbs/history/`.

## What's not there

25. **No daylighting flag.** AB 413 (no parking within 20 ft of the approach side of a crosswalk, in force since 2025-01-01) isn't marked on zones or rules. We work it out from where red curb sits at each corner. Zones start after the corner's curve, so the 20 ft (measured from the crosswalk) leaves about 10 ft of straight curb to keep clear; SFMTA's daylighting paints 13-20 ft of red there. SFMTA reports 65% of intersections daylighted (May 2026).
26. **No hydrants, no meters by id.** Hydrant clearance isn't in the data. Meters are a separate DataSF dataset (`8vzz-qzz9`) that we join by place.
27. **No curb or street widths.** For parking area we assume 8 ft per space (SF Planning Code 155). Hard curb lines come from SFMTA's 2016 curb lines and USGS's 2026 survey (27% of the city so far).

## Wish list for SFMTA

- A bulk download (zones and rules together, daily), or paging on `/zones`.
- CORS headers.
- Fix or remove the rule ids that always answer 404, and the one on every zone.
- A `last_updated_date` that moves when a zone's rules change, or a "changed since" query.
- Parking angle, and a curb color or paint field.
- The street (CNN) id and side on each zone.
- A rule name or sign text.
- A daylighting (AB 413) flag on corner zones.
