# Child labor checks

The Contractor, including its Subcontractors, shall not employ
or engage a child under the age of 14 unless the national law
specifies a higher minimum age; a child between the minimum
age and 18 shall not be engaged in hazardous work, and only
after an appropriate risk assessment with the Project
Manager's approval, subject to regular monitoring of health,
working conditions and hours, GCC 9.4.15. Employer, outcome,
hazardous category, risk assessment and monitoring are
explicit choices with no defaults; engagement below the
minimum age, hazardous engagement of a minor, and engagement
without the assessment are refused by name. Source: SPD GCC 9.4.15
(<https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt>).

- A child between the minimum age and 18 must not be engaged in work
  that is hazardous, interferes with education, or harms health or
  physical, mental, spiritual, moral, or social development, and then
  only after an appropriate risk assessment approved by the Project
  Manager and regular monitoring by the Project Manager of health,
  working conditions, and hours (GCC 9.4.15).
- Each check is recorded at `/contracts/{id}/child-labor` with its
  reference, name, age in whole years, the minimum age and national-law
  reference exactly as typed (no law is invented, and a minimum age
  below 14 is refused naming the clause limit), the work, the place, and
  the check date; the employer is an explicit choice, Contractor or
  Subcontractor, with no default.
- The outcome is an explicit choice, engaged or not engaged: engaging
  below the minimum age is refused naming GCC 9.4.15 and recorded as not
  engaged; engaging someone between the minimum age and 18 in a
  hazardous category (a)–(f) from the clause's words is refused; and
  engagement without a risk assessment done on its date with the Project
  Manager's approval reference is refused.
- Monitoring is an explicit choice: monitored, with a date not before
  the check and a health, conditions, and hours observation; or not yet
  monitored, with no fields, named for an engaged minor.
- Totals cover standing checks, engaged and not engaged, engaged minors
  and adults, monitored, minors not yet monitored, and the hazardous
  categories. Correcting monitoring, cancelling, and restoring each need
  a written reason and preserve the history; a duplicate reference
  (differing only in letter case, spacing, or an invisible character) is
  refused by name.
- Source: SPD Small Works Sep 2025 GCC 9.4.15.
