# Day 1 data quality summary

The ten assigned CSVs contain 87,533 rows. The 40 unique master codes all occur in the 46,000 NAV records. Each scheme has 1,150 dates, from 3 January 2022 to 29 May 2026. There are no unmatched codes, repeated scheme-date keys or exact duplicate records. All ten input files match the archived source checksums.

Twelve year-on-year SIP growth cells are blank for January to December 2022. A 2021 comparison is unavailable. These cells remain empty because a zero would imply flat growth.

The master contains 10 fund houses, 2 broad categories, 12 subcategories and 5 risk grades. Each six-digit scheme code is kept as text. It links the fund master to recorded observations within the assignment and does not encode a risk grade.

## External NAV downloads

The five task codes and the separate example were fetched by number. The saved MFAPI responses differ from the training labels. Five are different fund families. Code 118632 is a Direct plan in the response and a Regular plan in the course data. Source names have been preserved. The public snapshots were excluded from the course joins.

| Code | Assignment label | Returned fund, abbreviated |
| --- | --- | --- |
| 125497 | HDFC Top 100 Direct | SBI Small Cap Direct |
| 119551 | SBI Bluechip | Aditya Birla Sun Life Banking & PSU Debt |
| 120503 | ICICI Bluechip | Axis ELSS Tax Saver |
| 118632 | Nippon Large Cap | Nippon India Large Cap Direct |
| 119092 | Axis Bluechip | HDFC Money Market |
| 120841 | Kotak Bluechip | Quant Mid Cap |

One external observation for 120503 is zero on 7 April 2013. Preserve the raw value and investigate it before calculating any returns. No nonpositive NAV was found in the supplied history. The local manifest records the exact response names, retrieval times and checksums. These findings describe the saved snapshot.
