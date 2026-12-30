"""Route table part 7 of 10, in the original dispatch order.

Sections: worker-accommodations, gender-metric, induction-training, sea-sh-prevention-training, environmentalist, grievances-metric, project-vehicle-incidents, vehicle-condition, blasting, non-project-incidents, erosion-control, dust-control, water-swamp-protection, hsmp-compliance, award-rejections, beneficial-ownership, extraction-areas, spill-cleanups, waste-management, bank-sanctions, misprocurement, sanctioned-participation.
"""

from __future__ import annotations

import re
from collections.abc import Callable
from typing import Any

Route = tuple[str, str, Callable[[re.Match[str]], tuple[int, str, bytes, dict[str, str]]]]


def routes(app: Any, form: dict[str, Any], files: dict[str, tuple[str, bytes]], query: dict[str, str]) -> list[Route]:
    return [
        (
            "GET",
            r"^/contracts/(\d+)/worker-accommodations$",
            lambda m: app.worker_accommodations_page(int(m.group(1)), query),
        ),
        (
            "POST",
            r"^/contracts/(\d+)/worker-accommodations$",
            lambda m: app.create_worker_accommodations(int(m.group(1)), form),
        ),
        (
            "POST",
            r"^/worker-accommodations/(\d+)/(correct|cancel|restore)$",
            lambda m: app.worker_accommodations_action(int(m.group(1)), form, m.group(2)),
        ),
        (
            "GET",
            r"^/contracts/(\d+)/gender-metric$",
            lambda m: app.gender_metric_page(int(m.group(1)), query),
        ),
        (
            "POST",
            r"^/contracts/(\d+)/gender-metric$",
            lambda m: app.create_gender_metric(int(m.group(1)), form),
        ),
        (
            "POST",
            r"^/gender-metric/(\d+)/(correct|cancel|restore)$",
            lambda m: app.gender_metric_action(int(m.group(1)), form, m.group(2)),
        ),
        (
            "GET",
            r"^/contracts/(\d+)/induction-training$",
            lambda m: app.induction_training_page(int(m.group(1)), query),
        ),
        (
            "POST",
            r"^/contracts/(\d+)/induction-training$",
            lambda m: app.create_induction_training(int(m.group(1)), form),
        ),
        (
            "POST",
            r"^/induction-training/(\d+)/(correct|cancel|restore)$",
            lambda m: app.induction_training_action(int(m.group(1)), form, m.group(2)),
        ),
        (
            "GET",
            r"^/contracts/(\d+)/sea-sh-prevention-training$",
            lambda m: app.sea_sh_prevention_training_page(int(m.group(1)), query),
        ),
        (
            "POST",
            r"^/contracts/(\d+)/sea-sh-prevention-training$",
            lambda m: app.create_sea_sh_prevention_training(int(m.group(1)), form),
        ),
        (
            "POST",
            r"^/sea-sh-prevention-training/(\d+)/(correct|cancel|restore)$",
            lambda m: app.sea_sh_prevention_training_action(int(m.group(1)), form, m.group(2)),
        ),
        (
            "GET",
            r"^/contracts/(\d+)/environmentalist$",
            lambda m: app.environmentalist_page(int(m.group(1)), query),
        ),
        (
            "POST",
            r"^/contracts/(\d+)/environmentalist$",
            lambda m: app.create_environmentalist(int(m.group(1)), form),
        ),
        (
            "POST",
            r"^/environmentalist/(\d+)/(correct|cancel|restore)$",
            lambda m: app.environmentalist_action(int(m.group(1)), form, m.group(2)),
        ),
        (
            "GET",
            r"^/contracts/(\d+)/grievances-metric$",
            lambda m: app.grievances_metric_page(int(m.group(1)), query),
        ),
        (
            "POST",
            r"^/contracts/(\d+)/grievances-metric$",
            lambda m: app.create_grievances_metric(int(m.group(1)), form),
        ),
        (
            "POST",
            r"^/grievances-metric/(\d+)/(correct|cancel|restore)$",
            lambda m: app.grievances_metric_action(int(m.group(1)), form, m.group(2)),
        ),
        (
            "GET",
            r"^/contracts/(\d+)/project-vehicle-incidents$",
            lambda m: app.project_vehicle_incidents_page(int(m.group(1)), query),
        ),
        (
            "POST",
            r"^/contracts/(\d+)/project-vehicle-incidents$",
            lambda m: app.create_project_vehicle_incident(int(m.group(1)), form),
        ),
        (
            "POST",
            r"^/project-vehicle-incidents/(\d+)/(correct|cancel|restore)$",
            lambda m: app.project_vehicle_incident_action(int(m.group(1)), form, m.group(2)),
        ),
        (
            "GET",
            r"^/contracts/(\d+)/vehicle-condition$",
            lambda m: app.vehicle_condition_page(int(m.group(1)), query),
        ),
        (
            "POST",
            r"^/contracts/(\d+)/vehicle-condition$",
            lambda m: app.create_vehicle_condition(int(m.group(1)), form),
        ),
        (
            "POST",
            r"^/vehicle-condition/(\d+)/(correct|cancel|restore)$",
            lambda m: app.vehicle_condition_action(int(m.group(1)), form, m.group(2)),
        ),
        (
            "GET",
            r"^/contracts/(\d+)/blasting$",
            lambda m: app.blasting_page(int(m.group(1)), query),
        ),
        (
            "POST",
            r"^/contracts/(\d+)/blasting$",
            lambda m: app.create_blasting(int(m.group(1)), form),
        ),
        (
            "POST",
            r"^/blasting/(\d+)/(correct|cancel|restore)$",
            lambda m: app.blasting_action(int(m.group(1)), form, m.group(2)),
        ),
        (
            "GET",
            r"^/contracts/(\d+)/non-project-incidents$",
            lambda m: app.non_project_incidents_page(int(m.group(1)), query),
        ),
        (
            "POST",
            r"^/contracts/(\d+)/non-project-incidents$",
            lambda m: app.create_non_project_incidents(int(m.group(1)), form),
        ),
        (
            "POST",
            r"^/non-project-incidents/(\d+)/(correct|cancel|restore)$",
            lambda m: app.non_project_incidents_action(int(m.group(1)), form, m.group(2)),
        ),
        (
            "GET",
            r"^/contracts/(\d+)/erosion-control$",
            lambda m: app.erosion_control_page(int(m.group(1)), query),
        ),
        (
            "POST",
            r"^/contracts/(\d+)/erosion-control$",
            lambda m: app.create_erosion_control(int(m.group(1)), form),
        ),
        (
            "POST",
            r"^/erosion-control/(\d+)/(correct|cancel|restore)$",
            lambda m: app.erosion_control_action(int(m.group(1)), form, m.group(2)),
        ),
        (
            "GET",
            r"^/contracts/(\d+)/dust-control$",
            lambda m: app.dust_control_page(int(m.group(1)), query),
        ),
        (
            "POST",
            r"^/contracts/(\d+)/dust-control$",
            lambda m: app.create_dust_control(int(m.group(1)), form),
        ),
        (
            "POST",
            r"^/dust-control/(\d+)/(correct|cancel|restore)$",
            lambda m: app.dust_control_action(int(m.group(1)), form, m.group(2)),
        ),
        (
            "GET",
            r"^/contracts/(\d+)/water-swamp-protection$",
            lambda m: app.water_swamp_protection_page(int(m.group(1)), query),
        ),
        (
            "POST",
            r"^/contracts/(\d+)/water-swamp-protection$",
            lambda m: app.create_water_swamp_protection(int(m.group(1)), form),
        ),
        (
            "POST",
            r"^/water-swamp-protection/(\d+)/(correct|cancel|restore)$",
            lambda m: app.water_swamp_protection_action(int(m.group(1)), form, m.group(2)),
        ),
        (
            "GET",
            r"^/contracts/(\d+)/hsmp-compliance$",
            lambda m: app.hsmp_compliance_page(int(m.group(1)), query),
        ),
        (
            "POST",
            r"^/contracts/(\d+)/hsmp-compliance$",
            lambda m: app.create_hsmp_compliance(int(m.group(1)), form),
        ),
        (
            "POST",
            r"^/hsmp-compliance/(\d+)/(correct|cancel|restore)$",
            lambda m: app.hsmp_compliance_action(int(m.group(1)), form, m.group(2)),
        ),
        (
            "GET",
            r"^/contracts/(\d+)/award-rejections$",
            lambda m: app.award_rejections_page(int(m.group(1)), query),
        ),
        (
            "POST",
            r"^/contracts/(\d+)/award-rejections$",
            lambda m: app.create_award_rejections(int(m.group(1)), form),
        ),
        (
            "POST",
            r"^/award-rejections/(\d+)/(correct|cancel|restore)$",
            lambda m: app.award_rejections_action(int(m.group(1)), form, m.group(2)),
        ),
        (
            "GET",
            r"^/contracts/(\d+)/beneficial-ownership$",
            lambda m: app.beneficial_ownership_page(int(m.group(1)), query),
        ),
        (
            "POST",
            r"^/contracts/(\d+)/beneficial-ownership$",
            lambda m: app.create_beneficial_ownership(int(m.group(1)), form),
        ),
        (
            "POST",
            r"^/beneficial-ownership/(\d+)/(correct|cancel|restore)$",
            lambda m: app.beneficial_ownership_action(int(m.group(1)), form, m.group(2)),
        ),
        (
            "GET",
            r"^/contracts/(\d+)/extraction-areas$",
            lambda m: app.extraction_areas_page(int(m.group(1)), query),
        ),
        (
            "POST",
            r"^/contracts/(\d+)/extraction-areas$",
            lambda m: app.create_extraction_area(int(m.group(1)), form),
        ),
        (
            "POST",
            r"^/extraction-areas/(\d+)/(correct|cancel|restore)$",
            lambda m: app.extraction_area_action(int(m.group(1)), form, m.group(2)),
        ),
        (
            "GET",
            r"^/contracts/(\d+)/spill-cleanups$",
            lambda m: app.spill_cleanups_page(int(m.group(1)), query),
        ),
        (
            "POST",
            r"^/contracts/(\d+)/spill-cleanups$",
            lambda m: app.create_spill_cleanups(int(m.group(1)), form),
        ),
        (
            "POST",
            r"^/spill-cleanups/(\d+)/(correct|cancel|restore)$",
            lambda m: app.spill_cleanups_action(int(m.group(1)), form, m.group(2)),
        ),
        (
            "GET",
            r"^/contracts/(\d+)/waste-management$",
            lambda m: app.waste_management_page(int(m.group(1)), query),
        ),
        (
            "POST",
            r"^/contracts/(\d+)/waste-management$",
            lambda m: app.create_waste_management(int(m.group(1)), form),
        ),
        (
            "POST",
            r"^/waste-management/(\d+)/(correct|cancel|restore)$",
            lambda m: app.waste_management_action(int(m.group(1)), form, m.group(2)),
        ),
        (
            "GET",
            r"^/contracts/(\d+)/bank-sanctions$",
            lambda m: app.bank_sanctions_page(int(m.group(1)), query),
        ),
        (
            "POST",
            r"^/contracts/(\d+)/bank-sanctions$",
            lambda m: app.create_bank_sanction(int(m.group(1)), form),
        ),
        (
            "POST",
            r"^/bank-sanctions/(\d+)/(correct|cancel|restore)$",
            lambda m: app.bank_sanctions_action(int(m.group(1)), form, m.group(2)),
        ),
        (
            "GET",
            r"^/contracts/(\d+)/misprocurement$",
            lambda m: app.misprocurement_page(int(m.group(1)), query),
        ),
        (
            "POST",
            r"^/contracts/(\d+)/misprocurement$",
            lambda m: app.create_misprocurement(int(m.group(1)), form),
        ),
        (
            "POST",
            r"^/misprocurement/(\d+)/(correct|cancel|restore)$",
            lambda m: app.misprocurement_action(int(m.group(1)), form, m.group(2)),
        ),
        (
            "GET",
            r"^/contracts/(\d+)/sanctioned-participation$",
            lambda m: app.sanctioned_participation_page(int(m.group(1)), query),
        ),
    ]
