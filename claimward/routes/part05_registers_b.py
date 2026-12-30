"""Route table part 5 of 10, in the original dispatch order.

Sections: sectional-completion, repatriation, water-supply, forced-labor, road-safety, insurance-conditions, ld-forecast, cost-codes, ld-overpayments, insurance-alterations, area-activities, regulator-interactions, contract-exchange-rates, area-permits, landowner-agreements, safety-officer, health-services, toolbox-talks, sensitization-training, sociologist, community-liaison.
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
            r"^/contracts/(\d+)/sectional-completion$",
            lambda m: app.sectional_completion_page(int(m.group(1)), query),
        ),
        (
            "POST",
            r"^/contracts/(\d+)/sectional-completion$",
            lambda m: app.create_sectional_completion(int(m.group(1)), form),
        ),
        (
            "POST",
            r"^/sectional-completion/(\d+)/(correct|cancel|restore)$",
            lambda m: app.sectional_completion_action(int(m.group(1)), form, m.group(2)),
        ),
        (
            "GET",
            r"^/contracts/(\d+)/repatriation$",
            lambda m: app.repatriation_page(int(m.group(1)), query),
        ),
        (
            "POST",
            r"^/contracts/(\d+)/repatriation$",
            lambda m: app.create_repatriation(int(m.group(1)), form),
        ),
        (
            "POST",
            r"^/repatriation/(\d+)/(correct|cancel|restore)$",
            lambda m: app.repatriation_action(int(m.group(1)), form, m.group(2)),
        ),
        (
            "GET",
            r"^/contracts/(\d+)/water-supply$",
            lambda m: app.water_supply_page(int(m.group(1)), query),
        ),
        (
            "POST",
            r"^/contracts/(\d+)/water-supply$",
            lambda m: app.create_water_supply(int(m.group(1)), form),
        ),
        (
            "POST",
            r"^/water-supply/(\d+)/(correct|cancel|restore)$",
            lambda m: app.water_supply_action(int(m.group(1)), form, m.group(2)),
        ),
        (
            "GET",
            r"^/contracts/(\d+)/forced-labor$",
            lambda m: app.forced_labor_page(int(m.group(1)), query),
        ),
        (
            "POST",
            r"^/contracts/(\d+)/forced-labor$",
            lambda m: app.create_forced_labor(int(m.group(1)), form),
        ),
        (
            "POST",
            r"^/forced-labor/(\d+)/(correct|cancel|restore)$",
            lambda m: app.forced_labor_action(int(m.group(1)), form, m.group(2)),
        ),
        (
            "GET",
            r"^/contracts/(\d+)/road-safety$",
            lambda m: app.road_safety_page(int(m.group(1)), query),
        ),
        (
            "POST",
            r"^/contracts/(\d+)/road-safety$",
            lambda m: app.create_road_safety(int(m.group(1)), form),
        ),
        (
            "POST",
            r"^/road-safety/(\d+)/(correct|cancel|restore)$",
            lambda m: app.road_safety_action(int(m.group(1)), form, m.group(2)),
        ),
        (
            "GET",
            r"^/contracts/(\d+)/insurance-conditions$",
            lambda m: app.insurance_conditions_page(int(m.group(1)), query),
        ),
        (
            "POST",
            r"^/contracts/(\d+)/insurance-conditions$",
            lambda m: app.create_insurance_conditions(int(m.group(1)), form),
        ),
        (
            "POST",
            r"^/insurance-conditions/(\d+)/(correct|cancel|restore)$",
            lambda m: app.insurance_conditions_action(int(m.group(1)), form, m.group(2)),
        ),
        ("GET", r"^/contracts/(\d+)/ld-forecast$", lambda m: app.ld_forecast_page(int(m.group(1)))),
        ("GET", r"^/contracts/(\d+)/cost-codes$", lambda m: app.cost_codes_page(int(m.group(1)))),
        ("GET", r"^/contracts/(\d+)/cost-codes\.csv$", lambda m: app.cost_codes_csv(int(m.group(1)))),
        ("POST", r"^/contracts/(\d+)/cost-codes$", lambda m: app.create_cost_code(int(m.group(1)), form)),
        (
            "POST",
            r"^/cost-codes/(\d+)/(correct|cancel|restore)$",
            lambda m: app.cost_code_action(int(m.group(1)), form, m.group(2)),
        ),
        ("GET", r"^/contracts/(\d+)/ld-forecast\.csv$", lambda m: app.ld_forecast_csv(int(m.group(1)))),
        ("POST", r"^/contracts/(\d+)/ld-forecast$", lambda m: app.create_ld_forecast(int(m.group(1)), form)),
        (
            "POST",
            r"^/ld-forecast/(\d+)/(correct|cancel|restore)$",
            lambda m: app.ld_forecast_action(int(m.group(1)), form, m.group(2)),
        ),
        (
            "GET",
            r"^/contracts/(\d+)/ld-overpayments$",
            lambda m: app.ld_overpayments_page(int(m.group(1)), query),
        ),
        (
            "POST",
            r"^/contracts/(\d+)/ld-overpayments$",
            lambda m: app.create_ld_overpayment(int(m.group(1)), form),
        ),
        (
            "POST",
            r"^/ld-overpayments/(\d+)/(correct|cancel|restore)$",
            lambda m: app.ld_overpayment_action(int(m.group(1)), form, m.group(2)),
        ),
        (
            "GET",
            r"^/contracts/(\d+)/insurance-alterations$",
            lambda m: app.insurance_alterations_page(int(m.group(1)), query),
        ),
        (
            "POST",
            r"^/contracts/(\d+)/insurance-alterations$",
            lambda m: app.create_insurance_alteration(int(m.group(1)), form),
        ),
        (
            "POST",
            r"^/insurance-alterations/(\d+)/(correct|cancel|restore)$",
            lambda m: app.insurance_alteration_action(int(m.group(1)), form, m.group(2)),
        ),
        (
            "GET",
            r"^/contracts/(\d+)/area-activities$",
            lambda m: app.area_activities_page(int(m.group(1)), query),
        ),
        (
            "POST",
            r"^/contracts/(\d+)/area-activities$",
            lambda m: app.create_area_activity(int(m.group(1)), form),
        ),
        (
            "POST",
            r"^/area-activities/(\d+)/(correct|cancel|restore)$",
            lambda m: app.area_activity_action(int(m.group(1)), form, m.group(2)),
        ),
        (
            "GET",
            r"^/contracts/(\d+)/regulator-interactions$",
            lambda m: app.regulator_interactions_page(int(m.group(1)), query),
        ),
        (
            "POST",
            r"^/contracts/(\d+)/regulator-interactions$",
            lambda m: app.create_regulator_interaction(int(m.group(1)), form),
        ),
        (
            "POST",
            r"^/regulator-interactions/(\d+)/(correct|cancel|restore)$",
            lambda m: app.regulator_interaction_action(int(m.group(1)), form, m.group(2)),
        ),
        (
            "GET",
            r"^/contracts/(\d+)/contract-exchange-rates$",
            lambda m: app.contract_exchange_rates_page(int(m.group(1)), query),
        ),
        (
            "POST",
            r"^/contracts/(\d+)/contract-exchange-rates$",
            lambda m: app.create_contract_exchange_rate(int(m.group(1)), form),
        ),
        (
            "POST",
            r"^/contract-exchange-rates/(\d+)/(correct|cancel|restore)$",
            lambda m: app.contract_exchange_rate_action(int(m.group(1)), form, m.group(2)),
        ),
        (
            "GET",
            r"^/contracts/(\d+)/area-permits$",
            lambda m: app.area_permits_page(int(m.group(1)), query),
        ),
        (
            "POST",
            r"^/contracts/(\d+)/area-permits$",
            lambda m: app.create_area_permit(int(m.group(1)), form),
        ),
        (
            "POST",
            r"^/area-permits/(\d+)/(correct|cancel|restore)$",
            lambda m: app.area_permit_action(int(m.group(1)), form, m.group(2)),
        ),
        (
            "GET",
            r"^/contracts/(\d+)/landowner-agreements$",
            lambda m: app.landowner_agreements_page(int(m.group(1)), query),
        ),
        (
            "POST",
            r"^/contracts/(\d+)/landowner-agreements$",
            lambda m: app.create_landowner_agreement(int(m.group(1)), form),
        ),
        (
            "POST",
            r"^/landowner-agreements/(\d+)/(correct|cancel|restore)$",
            lambda m: app.landowner_agreement_action(int(m.group(1)), form, m.group(2)),
        ),
        (
            "GET",
            r"^/contracts/(\d+)/safety-officer$",
            lambda m: app.safety_officer_page(int(m.group(1)), query),
        ),
        (
            "POST",
            r"^/contracts/(\d+)/safety-officer$",
            lambda m: app.create_safety_officer(int(m.group(1)), form),
        ),
        (
            "POST",
            r"^/safety-officer/(\d+)/(correct|cancel|restore)$",
            lambda m: app.safety_officer_action(int(m.group(1)), form, m.group(2)),
        ),
        (
            "GET",
            r"^/contracts/(\d+)/health-services$",
            lambda m: app.health_services_page(int(m.group(1)), query),
        ),
        (
            "POST",
            r"^/contracts/(\d+)/health-services$",
            lambda m: app.create_health_service(int(m.group(1)), form),
        ),
        (
            "POST",
            r"^/health-services/(\d+)/(correct|cancel|restore)$",
            lambda m: app.health_service_action(int(m.group(1)), form, m.group(2)),
        ),
        (
            "GET",
            r"^/contracts/(\d+)/toolbox-talks$",
            lambda m: app.toolbox_talks_page(int(m.group(1)), query),
        ),
        (
            "POST",
            r"^/contracts/(\d+)/toolbox-talks$",
            lambda m: app.create_toolbox_talk(int(m.group(1)), form),
        ),
        (
            "POST",
            r"^/toolbox-talks/(\d+)/(correct|cancel|restore)$",
            lambda m: app.toolbox_talk_action(int(m.group(1)), form, m.group(2)),
        ),
        (
            "GET",
            r"^/contracts/(\d+)/sensitization-training$",
            lambda m: app.sensitization_training_page(int(m.group(1)), query),
        ),
        (
            "POST",
            r"^/contracts/(\d+)/sensitization-training$",
            lambda m: app.create_sensitization_training(int(m.group(1)), form),
        ),
        (
            "POST",
            r"^/sensitization-training/(\d+)/(correct|cancel|restore)$",
            lambda m: app.sensitization_training_action(int(m.group(1)), form, m.group(2)),
        ),
        (
            "GET",
            r"^/contracts/(\d+)/sociologist$",
            lambda m: app.sociologist_page(int(m.group(1)), query),
        ),
        (
            "POST",
            r"^/contracts/(\d+)/sociologist$",
            lambda m: app.create_sociologist(int(m.group(1)), form),
        ),
        (
            "POST",
            r"^/sociologist/(\d+)/(correct|cancel|restore)$",
            lambda m: app.sociologist_action(int(m.group(1)), form, m.group(2)),
        ),
        (
            "GET",
            r"^/contracts/(\d+)/community-liaison$",
            lambda m: app.community_liaison_page(int(m.group(1)), query),
        ),
        (
            "POST",
            r"^/contracts/(\d+)/community-liaison$",
            lambda m: app.create_community_liaison(int(m.group(1)), form),
        ),
    ]
