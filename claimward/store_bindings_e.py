"""Store method bindings: store_qc_tests to store_site_security domains."""

from .store_qc_tests import (
    _correct_qc_test,
    _create_qc_test,
    _get_qc_test,
    _list_qc_tests,
    _qc_test_totals,
    _record_qc_result,
    _set_qc_test_status,
)
from .store_quarry_relocation import (
    _correct_quarry_relocation,
    _create_quarry_relocation,
    _get_quarry_relocation,
    _list_quarry_relocation,
    _quarry_relocation_totals,
    _set_quarry_relocation_status,
)
from .store_rate_adjustment_cap import (
    _correct_rate_adjustment_cap,
    _create_rate_adjustment_cap,
    _get_rate_adjustment_cap,
    _list_rate_adjustment_cap,
    _rate_adjustment_cap_totals,
    _set_rate_adjustment_cap_status,
)
from .store_rate_breakdowns import (
    _correct_rate_breakdowns,
    _create_rate_breakdowns,
    _get_rate_breakdowns,
    _list_rate_breakdowns,
    _rate_breakdowns_totals,
    _set_rate_breakdowns_status,
)
from .store_rate_variance import (
    _correct_rate_variance,
    _create_rate_variance,
    _get_rate_variance_record,
    _rate_variance,
    _rate_variance_totals,
    _set_rate_variance_status,
)
from .store_regulator_interactions import (
    _correct_regulator_interaction,
    _create_regulator_interaction,
    _get_regulator_interaction,
    _list_regulator_interactions,
    _regulator_interaction_totals,
    _set_regulator_interaction_status,
)
from .store_repairs import (
    _create_repair,
    _get_repair,
    _list_repairs,
    _record_repair_remedy,
    _repair_totals,
    _set_repair_status,
    _withdraw_repair_remedy,
)
from .store_repatriation import (
    _correct_repatriation,
    _create_repatriation,
    _get_repatriation,
    _list_repatriation,
    _repatriation_totals,
    _set_repatriation_status,
)
from .store_retention_forecast import (
    _correct_retention_forecast,
    _create_retention_forecast,
    _get_retention_forecast,
    _list_retention_forecast,
    _retention_forecast_totals,
    _set_retention_forecast_status,
)
from .store_retention_substitutions import (
    _correct_retention_substitutions,
    _create_retention_substitutions,
    _get_retention_substitutions,
    _list_retention_substitutions,
    _retention_substitutions_totals,
    _set_retention_substitutions_status,
)
from .store_risk_events import (
    _correct_risk_event,
    _create_risk_event,
    _get_risk_event,
    _list_risk_events,
    _record_risk_rectification,
    _risk_event_totals,
    _set_risk_event_status,
    _withdraw_risk_rectification,
)
from .store_road_safety import (
    _correct_road_safety,
    _create_road_safety,
    _get_road_safety,
    _list_road_safety,
    _road_safety_totals,
    _set_road_safety_status,
)
from .store_safety_officer import (
    _correct_safety_officer,
    _create_safety_officer,
    _get_safety_officer,
    _list_safety_officer,
    _safety_officer_totals,
    _set_safety_officer_status,
)
from .store_sanctioned_participation import (
    _correct_sanctioned_participation,
    _create_sanctioned_participation,
    _get_sanctioned_participation,
    _list_sanctioned_participation,
    _sanctioned_participation_totals,
    _set_sanctioned_participation_status,
)
from .store_sea_sh_prevention_training import (
    _correct_sea_sh_prevention_training,
    _create_sea_sh_prevention_training,
    _get_sea_sh_prevention_training,
    _list_sea_sh_prevention_training,
    _sea_sh_prevention_training_totals,
    _set_sea_sh_prevention_training_status,
)
from .store_seash_compliance import (
    _correct_seash_compliance,
    _create_seash_compliance,
    _get_seash_compliance,
    _list_seash_compliance,
    _seash_compliance_totals,
    _set_seash_compliance_status,
)
from .store_seash_declaration import (
    _correct_seash_declaration,
    _create_seash_declaration,
    _get_seash_declaration,
    _list_seash_declarations,
    _seash_declaration_totals,
    _set_seash_declaration_status,
)
from .store_sectional_completion import (
    _correct_sectional_completion,
    _create_sectional_completion,
    _get_sectional_completion,
    _list_sectional_completion,
    _sectional_completion_totals,
    _set_sectional_completion_status,
)
from .store_securities import (
    _completion_certificate_date,
    _correct_security,
    _create_security,
    _get_security,
    _list_securities,
    _security_required_valid_until,
    _set_security_status,
)
from .store_sensitization_training import (
    _correct_sensitization_training,
    _create_sensitization_training,
    _get_sensitization_training,
    _list_sensitization_training,
    _sensitization_training_totals,
    _set_sensitization_training_status,
)
from .store_signage import (
    _approve_signage,
    _correct_signage,
    _create_signage,
    _get_signage,
    _list_signage,
    _remove_signage,
    _set_signage_status,
    _signage_totals,
    _withdraw_signage_approval,
    _withdraw_signage_removal,
)
from .store_site_access import (
    _complete_site_access_event,
    _correct_site_access_event,
    _create_site_access_event,
    _get_site_access_event,
    _list_site_access_events,
    _set_site_access_event_status,
    _site_access_counts,
    _withdraw_site_access_completion,
)
from .store_site_data import (
    _correct_site_data,
    _create_site_data,
    _examine_site_data,
    _get_site_data,
    _list_site_data,
    _set_site_data_status,
    _site_data_totals,
    _withdraw_site_data_examination,
)
from .store_site_diary import (
    _correct_site_diary,
    _create_site_diary,
    _get_site_diary,
    _link_delay,
    _link_measurement,
    _list_site_diary,
    _set_site_diary_status,
    _site_diary_totals,
    _unlink_delay,
    _unlink_measurement,
)
from .store_site_diary_import import _import_site_diary
from .store_site_findings import (
    _create_site_finding,
    _get_site_finding,
    _list_site_findings,
    _record_site_finding_fact,
    _set_site_finding_status,
    _site_finding_totals,
    _withdraw_site_finding_fact,
)
from .store_site_possession import (
    _correct_site_possession,
    _create_site_possession,
    _get_site_possession,
    _list_site_possessions,
    _record_possession_given,
    _set_site_possession_status,
    _site_possession_counts,
    _withdraw_possession_given,
)
from .store_site_property import (
    _correct_site_property,
    _create_site_property,
    _get_site_property,
    _list_site_property,
    _set_site_property_status,
    _site_property_totals,
)
from .store_site_security import (
    _correct_site_security_record,
    _create_site_security_record,
    _get_site_security_record,
    _list_site_security_records,
    _record_site_security_decision,
    _record_site_security_fact,
    _set_site_security_record_status,
    _site_security_counts,
    _withdraw_site_security_decision,
    _withdraw_site_security_fact,
)


class BindingsEMixin:
    create_qc_test = _create_qc_test
    list_qc_tests = _list_qc_tests
    get_qc_test = _get_qc_test
    record_qc_result = _record_qc_result
    correct_qc_test = _correct_qc_test
    set_qc_test_status = _set_qc_test_status
    qc_test_totals = _qc_test_totals
    create_quarry_relocation = _create_quarry_relocation
    list_quarry_relocation = _list_quarry_relocation
    get_quarry_relocation = _get_quarry_relocation
    correct_quarry_relocation = _correct_quarry_relocation
    set_quarry_relocation_status = _set_quarry_relocation_status
    quarry_relocation_totals = _quarry_relocation_totals
    create_rate_adjustment_cap = _create_rate_adjustment_cap
    list_rate_adjustment_cap = _list_rate_adjustment_cap
    get_rate_adjustment_cap = _get_rate_adjustment_cap
    correct_rate_adjustment_cap = _correct_rate_adjustment_cap
    set_rate_adjustment_cap_status = _set_rate_adjustment_cap_status
    rate_adjustment_cap_totals = _rate_adjustment_cap_totals
    create_rate_breakdowns = _create_rate_breakdowns
    list_rate_breakdowns = _list_rate_breakdowns
    get_rate_breakdowns = _get_rate_breakdowns
    correct_rate_breakdowns = _correct_rate_breakdowns
    set_rate_breakdowns_status = _set_rate_breakdowns_status
    rate_breakdowns_totals = _rate_breakdowns_totals
    create_rate_variance = _create_rate_variance
    get_rate_variance_record = _get_rate_variance_record
    rate_variance = _rate_variance
    rate_variance_totals = _rate_variance_totals
    correct_rate_variance = _correct_rate_variance
    set_rate_variance_status = _set_rate_variance_status
    create_regulator_interaction = _create_regulator_interaction
    list_regulator_interactions = _list_regulator_interactions
    get_regulator_interaction = _get_regulator_interaction
    correct_regulator_interaction = _correct_regulator_interaction
    set_regulator_interaction_status = _set_regulator_interaction_status
    regulator_interaction_totals = _regulator_interaction_totals
    create_repair = _create_repair
    list_repairs = _list_repairs
    get_repair = _get_repair
    record_repair_remedy = _record_repair_remedy
    withdraw_repair_remedy = _withdraw_repair_remedy
    set_repair_status = _set_repair_status
    repair_totals = _repair_totals
    create_repatriation = _create_repatriation
    list_repatriation = _list_repatriation
    get_repatriation = _get_repatriation
    correct_repatriation = _correct_repatriation
    set_repatriation_status = _set_repatriation_status
    repatriation_totals = _repatriation_totals
    create_retention_forecast = _create_retention_forecast
    list_retention_forecast = _list_retention_forecast
    get_retention_forecast = _get_retention_forecast
    correct_retention_forecast = _correct_retention_forecast
    set_retention_forecast_status = _set_retention_forecast_status
    retention_forecast_totals = _retention_forecast_totals
    create_retention_substitutions = _create_retention_substitutions
    list_retention_substitutions = _list_retention_substitutions
    get_retention_substitutions = _get_retention_substitutions
    correct_retention_substitutions = _correct_retention_substitutions
    set_retention_substitutions_status = _set_retention_substitutions_status
    retention_substitutions_totals = _retention_substitutions_totals
    create_risk_event = _create_risk_event
    list_risk_events = _list_risk_events
    get_risk_event = _get_risk_event
    record_risk_rectification = _record_risk_rectification
    withdraw_risk_rectification = _withdraw_risk_rectification
    correct_risk_event = _correct_risk_event
    set_risk_event_status = _set_risk_event_status
    risk_event_totals = _risk_event_totals
    create_road_safety = _create_road_safety
    list_road_safety = _list_road_safety
    get_road_safety = _get_road_safety
    correct_road_safety = _correct_road_safety
    set_road_safety_status = _set_road_safety_status
    road_safety_totals = _road_safety_totals
    create_safety_officer = _create_safety_officer
    list_safety_officer = _list_safety_officer
    get_safety_officer = _get_safety_officer
    correct_safety_officer = _correct_safety_officer
    set_safety_officer_status = _set_safety_officer_status
    safety_officer_totals = _safety_officer_totals
    create_sanctioned_participation = _create_sanctioned_participation
    list_sanctioned_participation = _list_sanctioned_participation
    get_sanctioned_participation = _get_sanctioned_participation
    correct_sanctioned_participation = _correct_sanctioned_participation
    set_sanctioned_participation_status = _set_sanctioned_participation_status
    sanctioned_participation_totals = _sanctioned_participation_totals
    create_sea_sh_prevention_training = _create_sea_sh_prevention_training
    list_sea_sh_prevention_training = _list_sea_sh_prevention_training
    get_sea_sh_prevention_training = _get_sea_sh_prevention_training
    correct_sea_sh_prevention_training = _correct_sea_sh_prevention_training
    set_sea_sh_prevention_training_status = _set_sea_sh_prevention_training_status
    sea_sh_prevention_training_totals = _sea_sh_prevention_training_totals
    create_seash_compliance = _create_seash_compliance
    list_seash_compliance = _list_seash_compliance
    get_seash_compliance = _get_seash_compliance
    correct_seash_compliance = _correct_seash_compliance
    set_seash_compliance_status = _set_seash_compliance_status
    seash_compliance_totals = _seash_compliance_totals
    create_seash_declaration = _create_seash_declaration
    list_seash_declarations = _list_seash_declarations
    get_seash_declaration = _get_seash_declaration
    correct_seash_declaration = _correct_seash_declaration
    set_seash_declaration_status = _set_seash_declaration_status
    seash_declaration_totals = _seash_declaration_totals
    create_sectional_completion = _create_sectional_completion
    list_sectional_completion = _list_sectional_completion
    get_sectional_completion = _get_sectional_completion
    correct_sectional_completion = _correct_sectional_completion
    set_sectional_completion_status = _set_sectional_completion_status
    sectional_completion_totals = _sectional_completion_totals
    create_security = _create_security
    list_securities = _list_securities
    get_security = _get_security
    correct_security = _correct_security
    set_security_status = _set_security_status
    completion_certificate_date = _completion_certificate_date
    security_required_valid_until = _security_required_valid_until
    create_sensitization_training = _create_sensitization_training
    list_sensitization_training = _list_sensitization_training
    get_sensitization_training = _get_sensitization_training
    correct_sensitization_training = _correct_sensitization_training
    set_sensitization_training_status = _set_sensitization_training_status
    sensitization_training_totals = _sensitization_training_totals
    create_signage = _create_signage
    list_signage = _list_signage
    get_signage = _get_signage
    approve_signage = _approve_signage
    withdraw_signage_approval = _withdraw_signage_approval
    remove_signage = _remove_signage
    withdraw_signage_removal = _withdraw_signage_removal
    correct_signage = _correct_signage
    set_signage_status = _set_signage_status
    signage_totals = _signage_totals
    create_site_access_event = _create_site_access_event
    list_site_access_events = _list_site_access_events
    get_site_access_event = _get_site_access_event
    complete_site_access_event = _complete_site_access_event
    withdraw_site_access_completion = _withdraw_site_access_completion
    correct_site_access_event = _correct_site_access_event
    set_site_access_event_status = _set_site_access_event_status
    site_access_counts = _site_access_counts
    create_site_data = _create_site_data
    list_site_data = _list_site_data
    get_site_data = _get_site_data
    examine_site_data = _examine_site_data
    withdraw_site_data_examination = _withdraw_site_data_examination
    correct_site_data = _correct_site_data
    set_site_data_status = _set_site_data_status
    site_data_totals = _site_data_totals
    create_site_diary = _create_site_diary
    list_site_diary = _list_site_diary
    get_site_diary = _get_site_diary
    correct_site_diary = _correct_site_diary
    set_site_diary_status = _set_site_diary_status
    link_diary_measurement = _link_measurement
    unlink_diary_measurement = _unlink_measurement
    link_diary_delay = _link_delay
    unlink_diary_delay = _unlink_delay
    site_diary_totals = _site_diary_totals
    import_site_diary = _import_site_diary
    create_site_finding = _create_site_finding
    list_site_findings = _list_site_findings
    get_site_finding = _get_site_finding
    record_site_finding_fact = _record_site_finding_fact
    withdraw_site_finding_fact = _withdraw_site_finding_fact
    set_site_finding_status = _set_site_finding_status
    site_finding_totals = _site_finding_totals
    create_site_possession = _create_site_possession
    list_site_possessions = _list_site_possessions
    get_site_possession = _get_site_possession
    record_possession_given = _record_possession_given
    withdraw_possession_given = _withdraw_possession_given
    correct_site_possession = _correct_site_possession
    set_site_possession_status = _set_site_possession_status
    site_possession_counts = _site_possession_counts
    create_site_property = _create_site_property
    list_site_property = _list_site_property
    get_site_property = _get_site_property
    correct_site_property = _correct_site_property
    set_site_property_status = _set_site_property_status
    site_property_totals = _site_property_totals
    create_site_security_record = _create_site_security_record
    list_site_security_records = _list_site_security_records
    get_site_security_record = _get_site_security_record
    record_site_security_decision = _record_site_security_decision
    withdraw_site_security_decision = _withdraw_site_security_decision
    record_site_security_fact = _record_site_security_fact
    withdraw_site_security_fact = _withdraw_site_security_fact
    correct_site_security_record = _correct_site_security_record
    set_site_security_record_status = _set_site_security_record_status
    site_security_counts = _site_security_counts
