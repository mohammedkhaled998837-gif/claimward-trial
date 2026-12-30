"""Route table part 6 of 10, in the original dispatch order.

Sections: community-liaison, currency-proportions, index-corrections, site-property, commencement, foreign-personnel, personnel-leave, foodstuffs, arms-ammunition, alcohol-drugs, funeral-arrangements, workers-organizations, progress-es-metrics, non-discrimination, interpretation-queries, acceleration-proposals, avoidable-costs, retention-substitutions, work-permits, quarry-relocation, worker-ppe, accommodation-inspection.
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
            r"^/community-liaison/(\d+)/(correct|cancel|restore)$",
            lambda m: app.community_liaison_action(int(m.group(1)), form, m.group(2)),
        ),
        (
            "GET",
            r"^/contracts/(\d+)/currency-proportions$",
            lambda m: app.currency_proportions_page(int(m.group(1)), query),
        ),
        (
            "POST",
            r"^/contracts/(\d+)/currency-proportions$",
            lambda m: app.create_currency_proportion(int(m.group(1)), form),
        ),
        (
            "POST",
            r"^/currency-proportions/(\d+)/(correct|cancel|restore)$",
            lambda m: app.currency_proportion_action(int(m.group(1)), form, m.group(2)),
        ),
        (
            "GET",
            r"^/contracts/(\d+)/index-corrections$",
            lambda m: app.index_corrections_page(int(m.group(1)), query),
        ),
        (
            "POST",
            r"^/contracts/(\d+)/index-corrections$",
            lambda m: app.create_index_correction(int(m.group(1)), form),
        ),
        (
            "POST",
            r"^/index-corrections/(\d+)/(correct|cancel|restore)$",
            lambda m: app.index_correction_action(int(m.group(1)), form, m.group(2)),
        ),
        (
            "GET",
            r"^/contracts/(\d+)/site-property$",
            lambda m: app.site_property_page(int(m.group(1)), query),
        ),
        (
            "POST",
            r"^/contracts/(\d+)/site-property$",
            lambda m: app.create_site_property(int(m.group(1)), form),
        ),
        (
            "POST",
            r"^/site-property/(\d+)/(correct|cancel|restore)$",
            lambda m: app.site_property_action(int(m.group(1)), form, m.group(2)),
        ),
        (
            "GET",
            r"^/contracts/(\d+)/commencement$",
            lambda m: app.commencement_page(int(m.group(1)), query),
        ),
        (
            "POST",
            r"^/contracts/(\d+)/commencement$",
            lambda m: app.create_commencement(int(m.group(1)), form),
        ),
        (
            "POST",
            r"^/commencement/(\d+)/(correct|cancel|restore)$",
            lambda m: app.commencement_action(int(m.group(1)), form, m.group(2)),
        ),
        (
            "GET",
            r"^/contracts/(\d+)/foreign-personnel$",
            lambda m: app.foreign_personnel_page(int(m.group(1)), query),
        ),
        (
            "POST",
            r"^/contracts/(\d+)/foreign-personnel$",
            lambda m: app.create_foreign_personnel(int(m.group(1)), form),
        ),
        (
            "POST",
            r"^/foreign-personnel/(\d+)/(correct|cancel|restore)$",
            lambda m: app.foreign_personnel_action(int(m.group(1)), form, m.group(2)),
        ),
        (
            "GET",
            r"^/contracts/(\d+)/personnel-leave$",
            lambda m: app.personnel_leave_page(int(m.group(1)), query),
        ),
        (
            "POST",
            r"^/contracts/(\d+)/personnel-leave$",
            lambda m: app.create_personnel_leave(int(m.group(1)), form),
        ),
        (
            "POST",
            r"^/personnel-leave/(\d+)/(correct|cancel|restore)$",
            lambda m: app.personnel_leave_action(int(m.group(1)), form, m.group(2)),
        ),
        (
            "GET",
            r"^/contracts/(\d+)/foodstuffs$",
            lambda m: app.foodstuffs_page(int(m.group(1)), query),
        ),
        (
            "POST",
            r"^/contracts/(\d+)/foodstuffs$",
            lambda m: app.create_foodstuffs(int(m.group(1)), form),
        ),
        (
            "POST",
            r"^/foodstuffs/(\d+)/(correct|cancel|restore)$",
            lambda m: app.foodstuffs_action(int(m.group(1)), form, m.group(2)),
        ),
        (
            "GET",
            r"^/contracts/(\d+)/arms-ammunition$",
            lambda m: app.arms_ammunition_page(int(m.group(1)), query),
        ),
        (
            "POST",
            r"^/contracts/(\d+)/arms-ammunition$",
            lambda m: app.create_arms_ammunition(int(m.group(1)), form),
        ),
        (
            "POST",
            r"^/arms-ammunition/(\d+)/(correct|cancel|restore)$",
            lambda m: app.arms_ammunition_action(int(m.group(1)), form, m.group(2)),
        ),
        (
            "GET",
            r"^/contracts/(\d+)/alcohol-drugs$",
            lambda m: app.alcohol_drugs_page(int(m.group(1)), query),
        ),
        (
            "POST",
            r"^/contracts/(\d+)/alcohol-drugs$",
            lambda m: app.create_alcohol_drugs(int(m.group(1)), form),
        ),
        (
            "POST",
            r"^/alcohol-drugs/(\d+)/(correct|cancel|restore)$",
            lambda m: app.alcohol_drugs_action(int(m.group(1)), form, m.group(2)),
        ),
        (
            "GET",
            r"^/contracts/(\d+)/funeral-arrangements$",
            lambda m: app.funeral_arrangements_page(int(m.group(1)), query),
        ),
        (
            "POST",
            r"^/contracts/(\d+)/funeral-arrangements$",
            lambda m: app.create_funeral_arrangements(int(m.group(1)), form),
        ),
        (
            "POST",
            r"^/funeral-arrangements/(\d+)/(correct|cancel|restore)$",
            lambda m: app.funeral_arrangements_action(int(m.group(1)), form, m.group(2)),
        ),
        (
            "GET",
            r"^/contracts/(\d+)/workers-organizations$",
            lambda m: app.workers_organizations_page(int(m.group(1)), query),
        ),
        (
            "POST",
            r"^/contracts/(\d+)/workers-organizations$",
            lambda m: app.create_workers_organizations(int(m.group(1)), form),
        ),
        (
            "POST",
            r"^/workers-organizations/(\d+)/(correct|cancel|restore)$",
            lambda m: app.workers_organizations_action(int(m.group(1)), form, m.group(2)),
        ),
        (
            "GET",
            r"^/contracts/(\d+)/progress-es-metrics$",
            lambda m: app.progress_es_metrics_page(int(m.group(1)), query),
        ),
        (
            "POST",
            r"^/contracts/(\d+)/progress-es-metrics$",
            lambda m: app.create_progress_es_metrics(int(m.group(1)), form),
        ),
        (
            "POST",
            r"^/progress-es-metrics/(\d+)/(correct|cancel|restore)$",
            lambda m: app.progress_es_metrics_action(int(m.group(1)), form, m.group(2)),
        ),
        (
            "GET",
            r"^/contracts/(\d+)/non-discrimination$",
            lambda m: app.non_discrimination_page(int(m.group(1)), query),
        ),
        (
            "POST",
            r"^/contracts/(\d+)/non-discrimination$",
            lambda m: app.create_non_discrimination(int(m.group(1)), form),
        ),
        (
            "POST",
            r"^/non-discrimination/(\d+)/(correct|cancel|restore)$",
            lambda m: app.non_discrimination_action(int(m.group(1)), form, m.group(2)),
        ),
        (
            "GET",
            r"^/contracts/(\d+)/interpretation-queries$",
            lambda m: app.interpretation_queries_page(int(m.group(1)), query),
        ),
        (
            "POST",
            r"^/contracts/(\d+)/interpretation-queries$",
            lambda m: app.create_interpretation_queries(int(m.group(1)), form),
        ),
        (
            "POST",
            r"^/interpretation-queries/(\d+)/(correct|cancel|restore)$",
            lambda m: app.interpretation_queries_action(int(m.group(1)), form, m.group(2)),
        ),
        (
            "GET",
            r"^/contracts/(\d+)/acceleration-proposals$",
            lambda m: app.acceleration_proposals_page(int(m.group(1)), query),
        ),
        (
            "POST",
            r"^/contracts/(\d+)/acceleration-proposals$",
            lambda m: app.create_acceleration_proposals(int(m.group(1)), form),
        ),
        (
            "POST",
            r"^/acceleration-proposals/(\d+)/(correct|cancel|restore)$",
            lambda m: app.acceleration_proposals_action(int(m.group(1)), form, m.group(2)),
        ),
        (
            "GET",
            r"^/contracts/(\d+)/avoidable-costs$",
            lambda m: app.avoidable_costs_page(int(m.group(1)), query),
        ),
        (
            "POST",
            r"^/contracts/(\d+)/avoidable-costs$",
            lambda m: app.create_avoidable_costs(int(m.group(1)), form),
        ),
        (
            "POST",
            r"^/avoidable-costs/(\d+)/(correct|cancel|restore)$",
            lambda m: app.avoidable_costs_action(int(m.group(1)), form, m.group(2)),
        ),
        (
            "GET",
            r"^/contracts/(\d+)/retention-substitutions$",
            lambda m: app.retention_substitutions_page(int(m.group(1)), query),
        ),
        (
            "POST",
            r"^/contracts/(\d+)/retention-substitutions$",
            lambda m: app.create_retention_substitutions(int(m.group(1)), form),
        ),
        (
            "POST",
            r"^/retention-substitutions/(\d+)/(correct|cancel|restore)$",
            lambda m: app.retention_substitutions_action(int(m.group(1)), form, m.group(2)),
        ),
        (
            "GET",
            r"^/contracts/(\d+)/work-permits$",
            lambda m: app.work_permits_page(int(m.group(1)), query),
        ),
        (
            "POST",
            r"^/contracts/(\d+)/work-permits$",
            lambda m: app.create_work_permit(int(m.group(1)), form),
        ),
        (
            "POST",
            r"^/work-permits/(\d+)/(correct|cancel|restore)$",
            lambda m: app.work_permit_action(int(m.group(1)), form, m.group(2)),
        ),
        (
            "GET",
            r"^/contracts/(\d+)/quarry-relocation$",
            lambda m: app.quarry_relocation_page(int(m.group(1)), query),
        ),
        (
            "POST",
            r"^/contracts/(\d+)/quarry-relocation$",
            lambda m: app.create_quarry_relocation(int(m.group(1)), form),
        ),
        (
            "POST",
            r"^/quarry-relocation/(\d+)/(correct|cancel|restore)$",
            lambda m: app.quarry_relocation_action(int(m.group(1)), form, m.group(2)),
        ),
        (
            "GET",
            r"^/contracts/(\d+)/worker-ppe$",
            lambda m: app.worker_ppe_page(int(m.group(1)), query),
        ),
        (
            "POST",
            r"^/contracts/(\d+)/worker-ppe$",
            lambda m: app.create_worker_ppe(int(m.group(1)), form),
        ),
        (
            "POST",
            r"^/worker-ppe/(\d+)/(correct|cancel|restore)$",
            lambda m: app.worker_ppe_action(int(m.group(1)), form, m.group(2)),
        ),
        (
            "GET",
            r"^/contracts/(\d+)/accommodation-inspection$",
            lambda m: app.accommodation_inspection_page(int(m.group(1)), query),
        ),
        (
            "POST",
            r"^/contracts/(\d+)/accommodation-inspection$",
            lambda m: app.create_accommodation_inspection(int(m.group(1)), form),
        ),
        (
            "POST",
            r"^/accommodation-inspection/(\d+)/(correct|cancel|restore)$",
            lambda m: app.accommodation_inspection_action(int(m.group(1)), form, m.group(2)),
        ),
    ]
