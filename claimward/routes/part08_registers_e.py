"""Route table part 8 of 10, in the original dispatch order.

Sections: sanctioned-participation, nominated-parties, seash-compliance, bank-audits, practice-classifications, tree-plantings, cesmp-compliance, unresolved-es-issues, ethics-requirements, award-notifications, purchase-orders, deliveries, supplier-invoices, bid-validity, bonds, materials, next-claim-forecast, plant-hire, measure-book, bid-securities, site-diary.
"""

from __future__ import annotations

import re
from collections.abc import Callable
from typing import Any

Route = tuple[str, str, Callable[[re.Match[str]], tuple[int, str, bytes, dict[str, str]]]]


def routes(app: Any, form: dict[str, Any], files: dict[str, tuple[str, bytes]], query: dict[str, str]) -> list[Route]:
    return [
        (
            "POST",
            r"^/contracts/(\d+)/sanctioned-participation$",
            lambda m: app.create_sanctioned_participation(int(m.group(1)), form),
        ),
        (
            "POST",
            r"^/sanctioned-participation/(\d+)/(correct|cancel|restore)$",
            lambda m: app.sanctioned_participation_action(int(m.group(1)), form, m.group(2)),
        ),
        (
            "GET",
            r"^/contracts/(\d+)/nominated-parties$",
            lambda m: app.nominated_parties_page(int(m.group(1)), query),
        ),
        (
            "POST",
            r"^/contracts/(\d+)/nominated-parties$",
            lambda m: app.create_nominated_party(int(m.group(1)), form),
        ),
        (
            "POST",
            r"^/nominated-parties/(\d+)/(correct|cancel|restore)$",
            lambda m: app.nominated_parties_action(int(m.group(1)), form, m.group(2)),
        ),
        (
            "GET",
            r"^/contracts/(\d+)/seash-compliance$",
            lambda m: app.seash_compliance_page(int(m.group(1)), query),
        ),
        (
            "POST",
            r"^/contracts/(\d+)/seash-compliance$",
            lambda m: app.create_seash_compliance(int(m.group(1)), form),
        ),
        (
            "POST",
            r"^/seash-compliance/(\d+)/(correct|cancel|restore)$",
            lambda m: app.seash_compliance_action(int(m.group(1)), form, m.group(2)),
        ),
        (
            "GET",
            r"^/contracts/(\d+)/bank-audits$",
            lambda m: app.bank_audits_page(int(m.group(1)), query),
        ),
        (
            "POST",
            r"^/contracts/(\d+)/bank-audits$",
            lambda m: app.create_bank_audit(int(m.group(1)), form),
        ),
        (
            "POST",
            r"^/bank-audits/(\d+)/(correct|cancel|restore)$",
            lambda m: app.bank_audit_action(int(m.group(1)), form, m.group(2)),
        ),
        (
            "GET",
            r"^/contracts/(\d+)/practice-classifications$",
            lambda m: app.practice_classifications_page(int(m.group(1)), query),
        ),
        (
            "POST",
            r"^/contracts/(\d+)/practice-classifications$",
            lambda m: app.create_practice_classification(int(m.group(1)), form),
        ),
        (
            "POST",
            r"^/practice-classifications/(\d+)/(correct|cancel|restore)$",
            lambda m: app.practice_classification_action(int(m.group(1)), form, m.group(2)),
        ),
        (
            "GET",
            r"^/contracts/(\d+)/tree-plantings$",
            lambda m: app.tree_plantings_page(int(m.group(1)), query),
        ),
        (
            "POST",
            r"^/contracts/(\d+)/tree-plantings$",
            lambda m: app.create_tree_plantings(int(m.group(1)), form),
        ),
        (
            "POST",
            r"^/tree-plantings/(\d+)/(correct|cancel|restore)$",
            lambda m: app.tree_plantings_action(int(m.group(1)), form, m.group(2)),
        ),
        (
            "GET",
            r"^/contracts/(\d+)/cesmp-compliance$",
            lambda m: app.cesmp_compliance_page(int(m.group(1)), query),
        ),
        (
            "POST",
            r"^/contracts/(\d+)/cesmp-compliance$",
            lambda m: app.create_cesmp_compliance(int(m.group(1)), form),
        ),
        (
            "POST",
            r"^/cesmp-compliance/(\d+)/(correct|cancel|restore)$",
            lambda m: app.cesmp_compliance_action(int(m.group(1)), form, m.group(2)),
        ),
        (
            "GET",
            r"^/contracts/(\d+)/unresolved-es-issues$",
            lambda m: app.unresolved_es_issues_page(int(m.group(1)), query),
        ),
        (
            "POST",
            r"^/contracts/(\d+)/unresolved-es-issues$",
            lambda m: app.create_unresolved_es_issues(int(m.group(1)), form),
        ),
        (
            "POST",
            r"^/unresolved-es-issues/(\d+)/(correct|cancel|restore)$",
            lambda m: app.unresolved_es_issues_action(int(m.group(1)), form, m.group(2)),
        ),
        (
            "GET",
            r"^/contracts/(\d+)/ethics-requirements$",
            lambda m: app.ethics_requirements_page(int(m.group(1)), query),
        ),
        (
            "POST",
            r"^/contracts/(\d+)/ethics-requirements$",
            lambda m: app.create_ethics_requirements(int(m.group(1)), form),
        ),
        (
            "POST",
            r"^/ethics-requirements/(\d+)/(correct|cancel|restore)$",
            lambda m: app.ethics_requirements_action(int(m.group(1)), form, m.group(2)),
        ),
        (
            "GET",
            r"^/contracts/(\d+)/award-notifications$",
            lambda m: app.award_notifications_page(int(m.group(1)), query),
        ),
        (
            "POST",
            r"^/contracts/(\d+)/award-notifications$",
            lambda m: app.create_award_notifications(int(m.group(1)), form),
        ),
        (
            "POST",
            r"^/award-notifications/(\d+)/(correct|cancel|restore)$",
            lambda m: app.award_notifications_action(int(m.group(1)), form, m.group(2)),
        ),
        (
            "GET",
            r"^/contracts/(\d+)/purchase-orders$",
            lambda m: app.purchase_orders_page(int(m.group(1)), query),
        ),
        (
            "POST",
            r"^/contracts/(\d+)/purchase-orders$",
            lambda m: app.create_purchase_order(int(m.group(1)), form),
        ),
        (
            "POST",
            r"^/purchase-orders/(\d+)/(lines|import-lines|deliveries|invoices|correct|cancel|restore)$",
            lambda m: app.purchase_order_action(int(m.group(1)), form, m.group(2), files),
        ),
        (
            "POST",
            r"^/deliveries/(\d+)/(cancel|restore)$",
            lambda m: app.delivery_action(int(m.group(1)), form, m.group(2)),
        ),
        (
            "POST",
            r"^/supplier-invoices/(\d+)/(cancel|restore)$",
            lambda m: app.supplier_invoice_action(int(m.group(1)), form, m.group(2)),
        ),
        (
            "GET",
            r"^/purchase-orders/(\d+)/match\.csv$",
            lambda m: app.purchase_match_csv(int(m.group(1))),
        ),
        (
            "GET",
            r"^/contracts/(\d+)/bid-validity$",
            lambda m: app.bid_validity_page(int(m.group(1)), query),
        ),
        (
            "POST",
            r"^/contracts/(\d+)/bid-validity$",
            lambda m: app.create_bid_validity(int(m.group(1)), form),
        ),
        (
            "POST",
            r"^/bid-validity/(\d+)/(correct|cancel|restore)$",
            lambda m: app.bid_validity_action(int(m.group(1)), form, m.group(2)),
        ),
        (
            "GET",
            r"^/contracts/(\d+)/bonds$",
            lambda m: app.bonds_page(int(m.group(1)), query),
        ),
        (
            "GET",
            r"^/contracts/(\d+)/bonds\.csv$",
            lambda m: app.bonds_csv(int(m.group(1)), query),
        ),
        (
            "POST",
            r"^/contracts/(\d+)/bonds/deadline$",
            lambda m: app.set_bond_deadline(int(m.group(1)), form),
        ),
        (
            "GET",
            r"^/contracts/(\d+)/materials$",
            lambda m: app.materials_page(int(m.group(1)), query),
        ),
        (
            "GET",
            r"^/contracts/(\d+)/materials\.csv$",
            lambda m: app.materials_csv(int(m.group(1))),
        ),
        (
            "POST",
            r"^/contracts/(\d+)/materials$",
            lambda m: app.create_material(int(m.group(1)), form),
        ),
        (
            "POST",
            r"^/contracts/(\d+)/materials/import$",
            lambda m: app.import_materials(int(m.group(1)), form, files),
        ),
        (
            "POST",
            r"^/materials/(\d+)/(correct|cancel|restore)$",
            lambda m: app.material_action(int(m.group(1)), form, m.group(2)),
        ),
        (
            "GET",
            r"^/contracts/(\d+)/next-claim-forecast$",
            lambda m: app.next_claim_forecast_page(int(m.group(1)), query),
        ),
        (
            "GET",
            r"^/contracts/(\d+)/next-claim-forecast\.csv$",
            lambda m: app.next_claim_forecast_csv(int(m.group(1)), query),
        ),
        (
            "GET",
            r"^/contracts/(\d+)/plant-hire$",
            lambda m: app.plant_hire_page(int(m.group(1)), query),
        ),
        (
            "GET",
            r"^/contracts/(\d+)/plant-hire\.csv$",
            lambda m: app.plant_hire_csv(int(m.group(1))),
        ),
        (
            "POST",
            r"^/contracts/(\d+)/plant-hire$",
            lambda m: app.create_plant_hire(int(m.group(1)), form),
        ),
        (
            "POST",
            r"^/plant-hire/(\d+)/(correct|cancel|restore)$",
            lambda m: app.plant_hire_action(int(m.group(1)), form, m.group(2)),
        ),
        (
            "GET",
            r"^/contracts/(\d+)/measure-book$",
            lambda m: app.measure_book_page(int(m.group(1)), query),
        ),
        (
            "GET",
            r"^/contracts/(\d+)/measure-book\.csv$",
            lambda m: app.measure_book_csv(int(m.group(1))),
        ),
        (
            "POST",
            r"^/contracts/(\d+)/measure-book$",
            lambda m: app.create_measure_book(int(m.group(1)), form),
        ),
        (
            "POST",
            r"^/measure-book/(\d+)/(correct|cancel|restore)$",
            lambda m: app.measure_book_action(int(m.group(1)), form, m.group(2)),
        ),
        (
            "GET",
            r"^/contracts/(\d+)/bid-securities$",
            lambda m: app.bid_securities_page(int(m.group(1)), query),
        ),
        (
            "POST",
            r"^/contracts/(\d+)/bid-securities$",
            lambda m: app.create_bid_securities(int(m.group(1)), form),
        ),
        (
            "POST",
            r"^/bid-securities/(\d+)/(correct|cancel|restore)$",
            lambda m: app.bid_securities_action(int(m.group(1)), form, m.group(2)),
        ),
        (
            "GET",
            r"^/contracts/(\d+)/site-diary$",
            lambda m: app.site_diary_page(int(m.group(1)), query),
        ),
        (
            "GET",
            r"^/contracts/(\d+)/site-diary\.csv$",
            lambda m: app.site_diary_csv(int(m.group(1))),
        ),
        (
            "POST",
            r"^/contracts/(\d+)/site-diary$",
            lambda m: app.create_site_diary(int(m.group(1)), form),
        ),
        (
            "POST",
            r"^/contracts/(\d+)/site-diary/import$",
            lambda m: app.import_site_diary(int(m.group(1)), files, form),
        ),
        (
            "POST",
            r"^/site-diary/(\d+)/(correct|cancel|restore|link-measurement|unlink-measurement|link-delay|unlink-delay)$",
            lambda m: app.site_diary_action(int(m.group(1)), form, m.group(2)),
        ),
    ]
