# Insect and pest nuisance

**Insect and pest nuisance** — GCC 9.4.10, SPD Small Works,
September 2025:
<https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt>.
The Contractor shall at all times take the necessary
precautions to protect the Contractor's Personnel employed on
the Site from insect and pest nuisance, and to reduce the
danger to their health, and shall comply with all the
regulations of the local health authorities, including use of
appropriate insecticide. Nuisance type, review
state and insecticide state are explicit choices with no
defaults; not yet reviewed and insecticide not used are named
and no review interval is invented.

- Each precaution is recorded at `/contracts/{id}/pest-nuisance` with
  its reference, the precaution, the personnel group, the place, the
  person responsible, the local health regulation exactly as typed (no
  regulation is invented), and the date the precaution started; the
  nuisance type is an explicit choice, insect or pest, with no default.
- The review state is an explicit choice: reviewed, with date and
  outcome; or not yet reviewed, named as such with no fields, and no
  review period is invented for "at all times".
- The insecticide state is an explicit choice: used, with its name
  exactly as written on the container and its date; or not used, named
  against the clause. A review or use date before the precaution started
  is refused.
- Totals cover standing precautions, breakdown by nuisance type,
  reviewed and not yet reviewed, and insecticide used and not used.
  Correcting the review or insecticide, cancelling, and restoring each
  need a written reason and preserve the history; a duplicate reference
  (differing only in letter case, spacing, or an invisible character) is
  refused by name.
- Source: SPD Small Works Sep 2025 GCC 9.4.10.
