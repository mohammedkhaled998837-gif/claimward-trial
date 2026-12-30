# Road safety

(<https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt>).
(The Contractor shall take all necessary safety measures to avoid
incidents and injuries to any third party associated with the use
of Equipment on public roads or other public infrastructure, and
shall monitor road safety incidents and accidents to identify
negative safety issues and establish and implement necessary
measures to resolve them, GCC 9.3. Monitoring, incident and
resolution states are explicit choices with no defaults; not yet
monitored and not yet implemented are named and no interval is
invented.)

- Each Equipment use is recorded at `/contracts/{id}/road-safety` with
  its reference, the Equipment, the road or place, the third parties
  exposed, the safety measure, and the effective date, exactly as typed.
- The monitoring state is an explicit choice: monitored, with date and
  outcome; or not yet monitored, named as such, with no monitoring
  period invented. The incident state is an explicit choice: none, or
  one occurred, in its form from the clause's two words (incident or
  accident), with date and description; the resolution state is an
  explicit choice: implemented, with a date not before the incident and
  its measure, or not yet implemented, named against the clause.
- Totals cover standing uses, monitored and not yet monitored, incidents
  and no incident, and resolved and not yet resolved. Correcting
  monitoring or resolution, cancelling, and restoring each need a
  written reason and preserve the history; a duplicate reference
  (differing only in letter case, spacing, or an invisible character) is
  refused by name.
- Source: SPD Small Works Sep 2025 GCC 9.3.
