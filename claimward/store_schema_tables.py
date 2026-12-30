"""Table definitions for a fresh database file, split by domain.

The concatenation order is the original table order; the resulting
SCHEMA string is byte-identical to the single-file definition.
"""

from .store_schema_bank import BANK_SCHEMA
from .store_schema_core import CORE_SCHEMA
from .store_schema_customer import CUSTOMER_SCHEMA
from .store_schema_es import ES_SCHEMA
from .store_schema_events import EVENTS_SCHEMA
from .store_schema_people import PEOPLE_SCHEMA
from .store_schema_site import SITE_SCHEMA
from .store_schema_variations import VARIATIONS_SCHEMA

SCHEMA = (
    CORE_SCHEMA
    + SITE_SCHEMA
    + EVENTS_SCHEMA
    + PEOPLE_SCHEMA
    + VARIATIONS_SCHEMA
    + ES_SCHEMA
    + BANK_SCHEMA
    + CUSTOMER_SCHEMA
)
