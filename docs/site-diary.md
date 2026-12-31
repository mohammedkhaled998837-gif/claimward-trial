# Site diary

One diary entry per day: weather as written, stopped hours, work
done, labor and equipment lines with idle hours; days link to
measurement sheets and delay records. Totals are count x hours
minus idle, standing days only; no weather threshold, standard
day or productivity rate is invented. CSV import columns are
`diary_date,weather,stopped_hours,work_done,resource_kind,resource_name,count,hours_each,idle_hours`;
the import names its delimiter and every bad line, and imports
0 on any error.
From the contract page: **Site diary**. Each day is one record: the
weather as written, stopped-work hours, the work done, and labor
(trade, count, hours each, idle hours) and equipment (name, count,
hours, idle) on lines of the form
`kind|name|count|hours_each|idle_hours`. A day links to the
measurement sheets that prove the quantities and to the delay
records it supports — a claim event or an ordered delay — and
unlinking takes a written reason. Idle hours are the whole line's
total, not per person, and the totals — gross, productive, and idle
for labor and equipment, and stopped hours — cover standing days
only. The same date twice is refused by date, idle hours above
count times hours are refused by name, and a blank field is refused
by name with nothing recorded. Correction, cancellation, and
restoration take a written reason with the history kept.

CSV import carries one line per resource with the day's fields
repeated, and the repeated fields must agree. The encoding is the
user's choice (UTF-8 or Windows-1256) and the delimiter, `,` or
`;`, is read and named; every error is reported by line number, any
error means 0 imported, and a date already recorded is refused, so
the same file twice never doubles the diary. The CSV export is one
line per resource with gross and productive hours and the day's
linked sheets and delays. Records and inspection come from the
contract work (GCC 22.1 and progress reports, GCC 30), compensation
events from GCC 46, and ordered delay from GCC 33.

Source: SPD Small Works September 2025
(<https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt>).
