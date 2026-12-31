# Materials on site

**Materials on site**: search on the five screens folds Arabic
spelling variants — ة/ه, ى/ي, hamza forms, diacritics, tatweel,
Arabic-Indic digits — records show as written, totals count
standing records only for the whole register, the screen says
showing how many of how many and how many of those are
cancelled, and a diacritics-or-tatweel-only search has no
letters to match, shows none, and says so; clearing the search
("Show all") restores the whole register without resetting
screen context the engineer entered, such as the RFI as-of
date, and every action from any of the five screens — create,
correct, cancel, restore, decision, import — returns to that
same entered search, on the RFI screen together with the same
entered as-of, so the engineer stays on the filtered register
and overdue is never silently re-judged as of today; an error's
back link keeps the search too, and search reads the record history shown on the screen, so a cancel or correction reason the engineer typed is findable, and on the purchase screen it also reads the delivery-note and supplier-invoice references and dates shown in the order block.
Materials delivered but not yet installed enter the claim
cumulatively at the contract percentage the user writes on
each record — no default: on-site quantity x unit value x
percentage, current claim carrying the change from the last
certified claim. A claim carries the position at its period
end: material recorded after that date enters a later claim,
never this one, however late this claim is certified. Once
installed the value leaves the
materials position and the measured BOQ work carries it, so
it is never counted twice. Materials, purchase payable and cost
position money all round by the contract's chosen rounding rule,
and the screen shows the same figures the CSV export carries.
A cancelled record's claim figure reads zero on screen, in print
and in the export, so it never contradicts the standing total.
The same rule holds across the five: a cancelled diary day's
derived gross/productive hours and a cancelled supplier
invoice's invoiced, payable and not-payable figures read zero
on screen and in the export, so summing a derived column never
counts a cancelled record.
The measure book, the site diary, the measurement file or
subcontractors states the reason in English with the same
values -- code, line and numbers -- never a generic category.
From the contract page: **Materials on site**. Each record is one
material linked to a BOQ item: the reference, name, item, unit,
quantity received, quantity installed, unit value, contract
percentage, and record date. The percentage is the one the contract
states and the user writes it on every record — there is no default
percentage, it is written as the percentage number itself (75 where
the contract says 75%, not 0.75), and a blank percentage or one
outside (0,100] is refused by name with nothing recorded.

In the claim itself, the item-table total is the sum of its items,
followed by a "Materials on site" line — previous, current, and
cumulative — and the price adjustment line, and their sum is the
claim total: on the page, in print, and in the CSV, and in earlier
certified claims when they are reprinted. In the installation
month the current line shows negative. Previous price adjustment is
read from the certified claims themselves, not as the remainder of
the previous total, and any difference left over prints on a line
named "Previous rounding difference".

Installed more than received is refused by name, as are a BOQ item
that does not exist and a duplicate reference. CSV import uses the
same columns declared on the screen: any wrong line means
0 imported with every error by line number, and the CSV export
carries what is on site and the claim value for each material.
Correction, cancellation, and restoration take a written reason
with the history kept. No published rule fixes the percentage here:
it comes from the user's own contract and the user writes it; the
program does not invent it.
