# Plant hire

(Plant hire: each hired machine with on/off hire dates,
idle days, and daily and idle rates written by the user
from the hire agreement — no default rate. Hire days
include both end dates; a machine still on hire is costed
to the written statement date. Cost = working days x daily
rate + idle days x idle rate, in Decimal, exported as a
cost-statement CSV with a total line.)
From the contract page: **Plant hire**. Each hired machine has one
record: the reference, machine name, lessor, hire start date, hire
end date (blank means still on hire), statement date, idle days,
daily rate, and idle-day rate. The rates come from the hire
agreement and the user writes them on every record — there is no
default rate and no published rule fixing a hire rate here, so a
blank rate is refused by name. The idle days are recorded by the
user and must fall inside the hire period, and working days are the
hire days minus the idle days. An end before the start, idle days
more than the hire period, and a duplicate reference are refused by
name with nothing recorded. Correction, cancellation, and
restoration take a written reason with the history kept. Daily
machine hours and hourly idleness belong in the site diary; this
register is for the hire agreement and its cost by the day.
