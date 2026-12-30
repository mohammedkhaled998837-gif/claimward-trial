"""Store method bindings: store_variation_rates to store_workers_organizations domains."""

from .store_variation_rates import (
    _correct_variation_rates,
    _create_variation_rates,
    _get_variation_rates,
    _list_variation_rates,
    _set_variation_rates_status,
    _variation_rates_totals,
)
from .store_vehicle_condition import (
    _correct_vehicle_condition,
    _create_vehicle_condition,
    _get_vehicle_condition,
    _list_vehicle_condition,
    _set_vehicle_condition_status,
    _vehicle_condition_totals,
)
from .store_vo_aging import _vo_aging
from .store_wastage import (
    _correct_wastage,
    _create_wastage,
    _get_wastage,
    _list_wastage,
    _set_wastage_status,
    _wastage_totals,
)
from .store_waste_management import (
    _correct_waste_management,
    _create_waste_management,
    _get_waste_management,
    _list_waste_management,
    _set_waste_management_status,
    _waste_management_totals,
)
from .store_water_supply import (
    _correct_water_supply,
    _create_water_supply,
    _get_water_supply,
    _list_water_supply,
    _set_water_supply_status,
    _water_supply_totals,
)
from .store_water_swamp_protection import (
    _correct_water_swamp_protection,
    _create_water_swamp_protection,
    _get_water_swamp_protection,
    _list_water_swamp_protection,
    _set_water_swamp_protection_status,
    _water_swamp_protection_totals,
)
from .store_work_permits import (
    _correct_work_permit,
    _create_work_permit,
    _get_work_permit,
    _list_work_permits,
    _set_work_permit_status,
    _work_permit_totals,
)
from .store_worker_accommodations import (
    _correct_worker_accommodations,
    _create_worker_accommodations,
    _get_worker_accommodations,
    _list_worker_accommodations,
    _set_worker_accommodations_status,
    _worker_accommodations_totals,
)
from .store_worker_ppe import (
    _correct_worker_ppe,
    _create_worker_ppe,
    _get_worker_ppe,
    _list_worker_ppe,
    _set_worker_ppe_status,
    _worker_ppe_totals,
)
from .store_workers_organizations import (
    _correct_workers_organizations,
    _create_workers_organizations,
    _get_workers_organizations,
    _list_workers_organizations,
    _set_workers_organizations_status,
    _workers_organizations_totals,
)


class BindingsGMixin:
    create_variation_rates = _create_variation_rates
    list_variation_rates = _list_variation_rates
    get_variation_rates = _get_variation_rates
    correct_variation_rates = _correct_variation_rates
    set_variation_rates_status = _set_variation_rates_status
    variation_rates_totals = _variation_rates_totals
    create_vehicle_condition = _create_vehicle_condition
    list_vehicle_condition = _list_vehicle_condition
    get_vehicle_condition = _get_vehicle_condition
    correct_vehicle_condition = _correct_vehicle_condition
    set_vehicle_condition_status = _set_vehicle_condition_status
    vehicle_condition_totals = _vehicle_condition_totals
    vo_aging = _vo_aging
    create_wastage = _create_wastage
    list_wastage = _list_wastage
    get_wastage = _get_wastage
    correct_wastage = _correct_wastage
    set_wastage_status = _set_wastage_status
    wastage_totals = _wastage_totals
    create_waste_management = _create_waste_management
    list_waste_management = _list_waste_management
    get_waste_management = _get_waste_management
    correct_waste_management = _correct_waste_management
    set_waste_management_status = _set_waste_management_status
    waste_management_totals = _waste_management_totals
    create_water_supply = _create_water_supply
    list_water_supply = _list_water_supply
    get_water_supply = _get_water_supply
    correct_water_supply = _correct_water_supply
    set_water_supply_status = _set_water_supply_status
    water_supply_totals = _water_supply_totals
    create_water_swamp_protection = _create_water_swamp_protection
    list_water_swamp_protection = _list_water_swamp_protection
    get_water_swamp_protection = _get_water_swamp_protection
    correct_water_swamp_protection = _correct_water_swamp_protection
    set_water_swamp_protection_status = _set_water_swamp_protection_status
    water_swamp_protection_totals = _water_swamp_protection_totals
    create_work_permit = _create_work_permit
    list_work_permits = _list_work_permits
    get_work_permit = _get_work_permit
    correct_work_permit = _correct_work_permit
    set_work_permit_status = _set_work_permit_status
    work_permit_totals = _work_permit_totals
    create_worker_accommodations = _create_worker_accommodations
    list_worker_accommodations = _list_worker_accommodations
    get_worker_accommodations = _get_worker_accommodations
    correct_worker_accommodations = _correct_worker_accommodations
    set_worker_accommodations_status = _set_worker_accommodations_status
    worker_accommodations_totals = _worker_accommodations_totals
    create_worker_ppe = _create_worker_ppe
    list_worker_ppe = _list_worker_ppe
    get_worker_ppe = _get_worker_ppe
    correct_worker_ppe = _correct_worker_ppe
    set_worker_ppe_status = _set_worker_ppe_status
    worker_ppe_totals = _worker_ppe_totals
    create_workers_organizations = _create_workers_organizations
    list_workers_organizations = _list_workers_organizations
    get_workers_organizations = _get_workers_organizations
    correct_workers_organizations = _correct_workers_organizations
    set_workers_organizations_status = _set_workers_organizations_status
    workers_organizations_totals = _workers_organizations_totals
