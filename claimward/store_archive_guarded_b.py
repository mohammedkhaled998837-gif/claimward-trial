"""Archived-guard method groups (work_permit to preliminary)."""

ARCHIVED_GUARDED_B = {
    "work_permit": (
        "correct_work_permit",
        "set_work_permit_status",
    ),
    "quarry_relocation": (
        "correct_quarry_relocation",
        "set_quarry_relocation_status",
    ),
    "worker_ppe": (
        "correct_worker_ppe",
        "set_worker_ppe_status",
    ),
    "accommodation_inspection": (
        "correct_accommodation_inspection",
        "set_accommodation_inspection_status",
    ),
    "worker_accommodations": (
        "correct_worker_accommodations",
        "set_worker_accommodations_status",
    ),
    "gender_metric": (
        "correct_gender_metric",
        "set_gender_metric_status",
    ),
    "induction_training": (
        "correct_induction_training",
        "set_induction_training_status",
    ),
    "sea_sh_prevention_training": (
        "correct_sea_sh_prevention_training",
        "set_sea_sh_prevention_training_status",
    ),
    "environmentalist": (
        "correct_environmentalist",
        "set_environmentalist_status",
    ),
    "vehicle_condition": (
        "correct_vehicle_condition",
        "set_vehicle_condition_status",
    ),
    "blasting": (
        "correct_blasting",
        "set_blasting_status",
    ),
    "extraction_areas": (
        "correct_extraction_area",
        "set_extraction_area_status",
    ),
    "consent_permit_compliance": (
        "correct_consent_permit_compliance",
        "set_consent_permit_compliance_status",
    ),
    "seash_declarations": (
        "correct_seash_declaration",
        "set_seash_declaration_status",
    ),
    "grievances_metric": (
        "correct_grievances_metric",
        "set_grievances_metric_status",
    ),
    "project_vehicle_incident": (
        "correct_project_vehicle_incident",
        "set_project_vehicle_incident_status",
    ),
    "non_project_incidents": (
        "correct_non_project_incidents",
        "set_non_project_incidents_status",
    ),
    "erosion_control": (
        "correct_erosion_control",
        "set_erosion_control_status",
    ),
    "dust_control": (
        "correct_dust_control",
        "set_dust_control_status",
    ),
    "water_swamp_protection": (
        "correct_water_swamp_protection",
        "set_water_swamp_protection_status",
    ),
    "hsmp_compliance": (
        "correct_hsmp_compliance",
        "set_hsmp_compliance_status",
    ),
    "award_notifications": (
        "correct_award_notifications",
        "set_award_notifications_status",
    ),
    "award_rejections": (
        "correct_award_rejections",
        "set_award_rejections_status",
    ),
    "beneficial_ownership": (
        "correct_beneficial_ownership",
        "set_beneficial_ownership_status",
    ),
    "spill_cleanups": (
        "correct_spill_cleanups",
        "set_spill_cleanups_status",
    ),
    "waste_management": (
        "correct_waste_management",
        "set_waste_management_status",
    ),
    "bank_sanctions": (
        "correct_bank_sanction",
        "set_bank_sanction_status",
    ),
    "misprocurement": (
        "correct_misprocurement",
        "set_misprocurement_status",
    ),
    "sanctioned_participation": (
        "correct_sanctioned_participation",
        "set_sanctioned_participation_status",
    ),
    "nominated_parties": (
        "correct_nominated_party",
        "set_nominated_party_status",
    ),
    "seash_compliance": (
        "correct_seash_compliance",
        "set_seash_compliance_status",
    ),
    "bank_audit": (
        "correct_bank_audit",
        "set_bank_audit_status",
    ),
    "practice_classification": (
        "correct_practice_classification",
        "set_practice_classification_status",
    ),
    "tree_plantings": (
        "correct_tree_plantings",
        "set_tree_plantings_status",
    ),
    "cesmp_compliance": (
        "correct_cesmp_compliance",
        "set_cesmp_compliance_status",
    ),
    "unresolved_es_issues": (
        "correct_unresolved_es_issues",
        "set_unresolved_es_issues_status",
    ),
    "ethics_requirements": (
        "correct_ethics_requirements",
        "set_ethics_requirements_status",
    ),
    "bid_validity": (
        "correct_bid_validity",
        "set_bid_validity_status",
    ),
    "material": (
        "correct_material",
        "set_material_status",
    ),
    "plant_hire": (
        "correct_plant_hire",
        "set_plant_hire_status",
    ),
    "measure_book": (
        "correct_measure_book",
        "set_measure_book_status",
    ),
    "bid_securities": (
        "correct_bid_securities",
        "set_bid_securities_status",
    ),
    "site_diary": (
        "correct_site_diary",
        "set_site_diary_status",
        "link_diary_measurement",
        "unlink_diary_measurement",
        "link_diary_delay",
        "unlink_diary_delay",
    ),
    "purchase_order": (
        "add_purchase_line",
        "import_purchase_lines",
        "record_delivery",
        "record_supplier_invoice",
        "set_purchase_order_status",
        "correct_purchase_terms",
    ),
    "delivery_note": ("set_delivery_status",),
    "supplier_invoice": ("set_supplier_invoice_status",),
    "unpriced_items": (
        "correct_unpriced_items",
        "set_unpriced_items_status",
    ),
    "rate_breakdowns": (
        "correct_rate_breakdowns",
        "set_rate_breakdowns_status",
    ),
    "variation_programs": (
        "correct_variation_programs",
        "set_variation_programs_status",
    ),
    "variation_rates": (
        "correct_variation_rates",
        "set_variation_rates_status",
    ),
    "completion_requests": (
        "correct_completion_requests",
        "set_completion_requests_status",
    ),
    "rate_adjustment_cap": (
        "correct_rate_adjustment_cap",
        "set_rate_adjustment_cap_status",
    ),
    "incident_notification": (
        "correct_incident_notification",
        "set_incident_notification_status",
    ),
    "employment_record": (
        "correct_employment_record",
        "set_employment_record_status",
    ),
    "cyber_security": (
        "correct_cyber_security",
        "set_cyber_security_status",
    ),
    "compensation_event": (
        "correct_compensation_event",
        "set_compensation_event_status",
    ),
    "employer_insurance": (
        "correct_employer_insurance",
        "set_employer_insurance_status",
    ),
    "local_labor": (
        "correct_local_labor",
        "set_local_labor_status",
    ),
    "personnel_training": (
        "correct_personnel_training",
        "set_personnel_training_status",
    ),
    "labor_conditions": (
        "correct_labor_condition",
        "set_labor_condition_status",
    ),
    "staff_facility": (
        "correct_staff_facility",
        "set_staff_facility_status",
    ),
    "key_personnel": (
        "record_key_personnel_decision",
        "record_key_personnel_removal",
        "withdraw_key_personnel_fact",
        "correct_key_personnel",
        "set_key_personnel_status",
    ),
    "commission": (
        "record_commission_paid",
        "withdraw_commission_paid",
        "correct_commission",
        "set_commission_status",
    ),
    "contract_document": (
        "correct_contract_document",
        "set_contract_document_status",
    ),
    "termination_payment": (
        "correct_termination_payment",
        "set_termination_payment_status",
    ),
    "language_law": (
        "correct_language_law",
        "set_language_law_status",
    ),
    "loan_suspension": (
        "notify_loan_suspension",
        "record_loan_suspension_sums",
        "termination_notice_loan_suspension",
        "withdraw_loan_suspension_fact",
        "correct_loan_suspension",
        "set_loan_suspension_status",
    ),
    "frustration_event": (
        "correct_frustration_event",
        "set_frustration_event_status",
    ),
    "value_engineering": (
        "correct_value_engineering",
        "set_value_engineering_status",
    ),
    "variation_quotation": (
        "correct_variation_quotation",
        "set_variation_quotation_status",
    ),
    "variation_decision": (
        "correct_variation_decision",
        "set_variation_decision_status",
    ),
    "final_account": (
        "correct_final_account",
        "set_final_account_status",
    ),
    "advance_use": (
        "correct_advance_use",
        "set_advance_use_status",
    ),
    "grievance": (
        "correct_grievance",
        "set_grievance_status",
    ),
    "disorderly_conduct": (
        "correct_disorderly_conduct",
        "set_disorderly_conduct_status",
    ),
    "pest_nuisance": (
        "correct_pest_nuisance",
        "set_pest_nuisance_status",
    ),
    "child_labor": (
        "correct_child_labor",
        "set_child_labor_status",
    ),
    "sectional_completion": (
        "correct_sectional_completion",
        "set_sectional_completion_status",
    ),
    "repatriation": (
        "correct_repatriation",
        "set_repatriation_status",
    ),
    "water_supply": (
        "correct_water_supply",
        "set_water_supply_status",
    ),
    "forced_labor": (
        "correct_forced_labor",
        "set_forced_labor_status",
    ),
    "road_safety": (
        "correct_road_safety",
        "set_road_safety_status",
    ),
    "insurance_conditions": (
        "correct_insurance_conditions",
        "set_insurance_conditions_status",
    ),
    "ld_overpayment": (
        "correct_ld_overpayment",
        "set_ld_overpayment_status",
    ),
    "insurance_alteration": (
        "correct_insurance_alteration",
        "set_insurance_alteration_status",
    ),
    "area_activity": (
        "correct_area_activity",
        "set_area_activity_status",
    ),
    "regulator_interaction": (
        "correct_regulator_interaction",
        "set_regulator_interaction_status",
    ),
    "contract_exchange_rate": (
        "correct_contract_exchange_rate",
        "set_contract_exchange_rate_status",
    ),
    "area_permit": (
        "correct_area_permit",
        "set_area_permit_status",
    ),
    "landowner_agreement": (
        "correct_landowner_agreement",
        "set_landowner_agreement_status",
    ),
    "safety_officer": (
        "correct_safety_officer",
        "set_safety_officer_status",
    ),
    "health_services": (
        "correct_health_service",
        "set_health_service_status",
    ),
    "toolbox_talks": (
        "correct_toolbox_talk",
        "set_toolbox_talk_status",
    ),
    "sensitization_training": (
        "correct_sensitization_training",
        "set_sensitization_training_status",
    ),
    "sociologist": (
        "correct_sociologist",
        "set_sociologist_status",
    ),
    "community_liaison": (
        "correct_community_liaison",
        "set_community_liaison_status",
    ),
    "signage": (
        "approve_signage",
        "withdraw_signage_approval",
        "remove_signage",
        "withdraw_signage_removal",
        "correct_signage",
        "set_signage_status",
    ),
    "environment": (
        "agree_environment_remedy",
        "complete_environment_remedy",
        "withdraw_environment_agreement",
        "withdraw_environment_completion",
        "correct_environment",
        "set_environment_status",
    ),
    "health_safety": (
        "approve_health_safety_manual",
        "withdraw_health_safety_approval",
        "complete_health_safety",
        "withdraw_health_safety_completion",
        "record_health_safety_return",
        "withdraw_health_safety_return",
        "correct_health_safety",
        "set_health_safety_status",
    ),
    "termination": (
        "pm_decide_termination",
        "withdraw_pm_decision",
        "terminate",
        "withdraw_termination",
        "record_termination_duty",
        "withdraw_termination_duty",
        "correct_termination",
        "set_termination_status",
    ),
    "program_report": (
        "approve_program_report",
        "withdraw_program_approval",
        "set_program_report_status",
    ),
    "monthly_progress": (
        "correct_monthly_progress",
        "set_monthly_progress_status",
    ),
    "qc_test": ("record_qc_result", "correct_qc_test", "set_qc_test_status"),
    "wastage": ("correct_wastage", "set_wastage_status"),
    "rate_variance": ("correct_rate_variance", "set_rate_variance_status"),
    "preliminary": ("correct_preliminary", "set_preliminary_status"),
}
