"""Page-mixin composition for the Claimward web UI.

Every screen's mixin, in the order App has always inherited them;
split out of web.py so each file stays under 500 lines.  Move only:
the import list and the base order are unchanged.
"""

from __future__ import annotations

from .pages.acceleration_proposals import AccelerationProposalsMixin
from .pages.accommodation_inspection import AccommodationInspectionMixin
from .pages.adjudicator import AdjudicatorMixin
from .pages.advance_forecast import AdvanceForecastMixin
from .pages.advance_instalments import AdvanceInstalmentsMixin
from .pages.advance_use import AdvanceUseMixin
from .pages.aging import AgingMixin
from .pages.alcohol_drugs import AlcoholDrugsMixin
from .pages.area_activities import AreaActivitiesMixin
from .pages.area_permits import AreaPermitsMixin
from .pages.arms_ammunition import ArmsAmmunitionMixin
from .pages.avoidable_costs import AvoidableCostsMixin
from .pages.award_notifications import AwardNotificationsMixin
from .pages.award_rejections import AwardRejectionsMixin
from .pages.backup_home_contract import BackupHomeContractMixin
from .pages.bank_audit import BankAuditMixin
from .pages.bank_sanctions import BankSanctionsMixin
from .pages.beneficial_ownership import BeneficialOwnershipMixin
from .pages.bid_exchange_rates import BidExchangeRatesMixin
from .pages.bid_securities import BidSecuritiesMixin
from .pages.bid_validity import BidValidityMixin
from .pages.blasting import BlastingMixin
from .pages.bonds import BondsMixin
from .pages.boq_variations import BoqVariationsMixin
from .pages.certificates import CertificatesMixin
from .pages.cesmp_compliance import CesmpComplianceMixin
from .pages.child_labor import ChildLaborMixin
from .pages.claim_actions import ClaimActionsMixin
from .pages.claim_calendar import ClaimCalendarMixin
from .pages.claim_create import ClaimCreateMixin
from .pages.claim_page import ClaimPageMixin
from .pages.code_of_conduct import CodeOfConductMixin
from .pages.commencement import CommencementMixin
from .pages.commissions import CommissionsMixin
from .pages.community_liaison import CommunityLiaisonMixin
from .pages.compensation_events import CompensationEventsMixin
from .pages.completion_requests import CompletionRequestsMixin
from .pages.consent_permit_compliance import ConsentPermitComplianceMixin
from .pages.contract_documents import ContractDocumentsMixin
from .pages.contract_exchange_rates import ContractExchangeRatesMixin
from .pages.cost_codes import CostCodesMixin
from .pages.currency_proportions import CurrencyProportionsMixin
from .pages.cyber_security import CyberSecurityMixin
from .pages.dayworks import DayworksMixin
from .pages.defect_checks import DefectChecksMixin
from .pages.defect_tests import DefectTestsMixin
from .pages.defects import DefectsMixin
from .pages.design_parts import DesignPartsMixin
from .pages.disorderly_conduct import DisorderlyConductMixin
from .pages.disputes import DisputesMixin
from .pages.dust_control import DustControlMixin
from .pages.early_warnings import EarlyWarningsMixin
from .pages.earned_value import EarnedValueMixin
from .pages.employer_insurance import EmployerInsuranceMixin
from .pages.employment_records import EmploymentRecordsMixin
from .pages.environment import EnvironmentMixin
from .pages.environmentalist import EnvironmentalistMixin
from .pages.erosion_control import ErosionControlMixin
from .pages.ethics_requirements import EthicsRequirementsMixin
from .pages.events_final import EventsFinalMixin
from .pages.extensions import ExtensionsMixin
from .pages.extraction_areas import ExtractionAreasMixin
from .pages.final_accounts import FinalAccountsMixin
from .pages.foodstuffs import FoodstuffsMixin
from .pages.forced_labor import ForcedLaborMixin
from .pages.forecasts import ForecastsMixin
from .pages.foreign_personnel import ForeignPersonnelMixin
from .pages.frustration_events import FrustrationEventsMixin
from .pages.funeral_arrangements import FuneralArrangementsMixin
from .pages.gender_metric import GenderMetricMixin
from .pages.grievances import GrievancesMixin
from .pages.grievances_metric import GrievancesMetricMixin
from .pages.handover import HandoverMixin
from .pages.health_safety import HealthSafetyMixin
from .pages.health_services import HealthServicesMixin
from .pages.hsmp_compliance import HsmpComplianceMixin
from .pages.incident_notifications import IncidentNotificationsMixin
from .pages.index_corrections import IndexCorrectionsMixin
from .pages.induction_training import InductionTrainingMixin
from .pages.insurance import InsuranceMixin
from .pages.insurance_alterations import InsuranceAlterationsMixin
from .pages.insurance_conditions import InsuranceConditionsMixin
from .pages.interpretation_queries import InterpretationQueriesMixin
from .pages.key_personnel import KeyPersonnelMixin
from .pages.labor_conditions import LaborConditionsMixin
from .pages.landowner_agreements import LandownerAgreementsMixin
from .pages.language_law import LanguageLawMixin
from .pages.ld_forecast import LdForecastMixin
from .pages.ld_overpayments import LdOverpaymentsMixin
from .pages.loan_suspensions import LoanSuspensionsMixin
from .pages.local_labor import LocalLaborMixin
from .pages.materials import MaterialsMixin
from .pages.measure_book import MeasureBookMixin
from .pages.meetings import MeetingsMixin
from .pages.misprocurement import MisprocurementMixin
from .pages.mobilization import MobilizationMixin
from .pages.next_claim import NextClaimMixin
from .pages.nominated_parties import NominatedPartiesMixin
from .pages.non_discrimination import NonDiscriminationMixin
from .pages.non_project_incidents import NonProjectIncidentsMixin
from .pages.ordered_delays import OrderedDelaysMixin
from .pages.other_contractors import OtherContractorsMixin
from .pages.payments_portfolio import PaymentsPortfolioMixin
from .pages.personnel_leave import PersonnelLeaveMixin
from .pages.personnel_training import PersonnelTrainingMixin
from .pages.pest_nuisance import PestNuisanceMixin
from .pages.plant_hire import PlantHireMixin
from .pages.pm_communications import PmCommunicationsMixin
from .pages.practice_classifications import PracticeClassificationsMixin
from .pages.preliminaries import PreliminariesMixin
from .pages.procurement import ProcurementMixin
from .pages.program_reports import ProgramReportsMixin
from .pages.progress_es_metrics import ProgressEsMetricsMixin
from .pages.project_vehicle_incidents import ProjectVehicleIncidentsMixin
from .pages.purchase import PurchaseMixin
from .pages.qc_tests import QcTestsMixin
from .pages.quarry_relocation import QuarryRelocationMixin
from .pages.rate_adjustment_cap import RateAdjustmentCapMixin
from .pages.rate_breakdowns import RateBreakdownsMixin
from .pages.rate_variance import RateVarianceMixin
from .pages.regulator_interactions import RegulatorInteractionsMixin
from .pages.repairs import RepairsMixin
from .pages.repatriation import RepatriationMixin
from .pages.retention_forecast import RetentionForecastMixin
from .pages.retention_substitutions import RetentionSubstitutionsMixin
from .pages.risk_events import RiskEventsMixin
from .pages.road_safety import RoadSafetyMixin
from .pages.safety_officer import SafetyOfficerMixin
from .pages.sanctioned_participation import SanctionedParticipationMixin
from .pages.sea_sh_prevention_training import SeaShPreventionTrainingMixin
from .pages.seash_compliance import SeashComplianceMixin
from .pages.seash_declaration import SeashDeclarationMixin
from .pages.sectional_completion import SectionalCompletionMixin
from .pages.securities import SecuritiesMixin
from .pages.sensitization_training import SensitizationTrainingMixin
from .pages.signage import SignageMixin
from .pages.site_access import SiteAccessMixin
from .pages.site_data import SiteDataMixin
from .pages.site_diary import SiteDiaryMixin
from .pages.site_findings import SiteFindingsMixin
from .pages.site_possession import SitePossessionMixin
from .pages.site_property import SitePropertyMixin
from .pages.site_security import SiteSecurityMixin
from .pages.snagging import SnaggingMixin
from .pages.sociologist import SociologistMixin
from .pages.spill_cleanups import SpillCleanupsMixin
from .pages.staff_facilities import StaffFacilitiesMixin
from .pages.stakeholders import StakeholdersMixin
from .pages.subcontract_approvals import SubcontractApprovalsMixin
from .pages.subcontractors import SubcontractorsMixin
from .pages.suppliers import SuppliersMixin
from .pages.tax_adjustments import TaxAdjustmentsMixin
from .pages.temporary_works import TemporaryWorksMixin
from .pages.tender_bids import TenderBidsMixin
from .pages.termination_payments import TerminationPaymentsMixin
from .pages.terminations import TerminationsMixin
from .pages.toolbox_talks import ToolboxTalksMixin
from .pages.transmittals import TransmittalsMixin
from .pages.tree_plantings import TreePlantingsMixin
from .pages.unpriced_items import UnpricedItemsMixin
from .pages.unresolved_es_issues import UnresolvedEsIssuesMixin
from .pages.value_engineering import ValueEngineeringMixin
from .pages.variation_decisions import VariationDecisionsMixin
from .pages.variation_programs import VariationProgramsMixin
from .pages.variation_quotations import VariationQuotationsMixin
from .pages.variation_rates import VariationRatesMixin
from .pages.variations_settings_reports import VariationsSettingsReportsMixin
from .pages.vehicle_condition import VehicleConditionMixin
from .pages.vo_aging import VoAgingMixin
from .pages.wastage import WastageMixin
from .pages.waste_management import WasteManagementMixin
from .pages.water_supply import WaterSupplyMixin
from .pages.water_swamp_protection import WaterSwampProtectionMixin
from .pages.work_permits import WorkPermitsMixin
from .pages.worker_accommodations import WorkerAccommodationsMixin
from .pages.worker_ppe import WorkerPpeMixin
from .pages.workers_organizations import WorkersOrganizationsMixin


class PageMixins(
    AdvanceInstalmentsMixin,
    SecuritiesMixin,
    EarlyWarningsMixin,
    MeetingsMixin,
    SitePossessionMixin,
    SiteAccessMixin,
    PmCommunicationsMixin,
    AdjudicatorMixin,
    MobilizationMixin,
    SiteSecurityMixin,
    DayworksMixin,
    ExtensionsMixin,
    ForecastsMixin,
    AgingMixin,
    CertificatesMixin,
    VoAgingMixin,
    HandoverMixin,
    OrderedDelaysMixin,
    SiteFindingsMixin,
    DisputesMixin,
    OtherContractorsMixin,
    StakeholdersMixin,
    SiteDataMixin,
    SuppliersMixin,
    TaxAdjustmentsMixin,
    RiskEventsMixin,
    BidExchangeRatesMixin,
    DesignPartsMixin,
    DisorderlyConductMixin,
    WaterSupplyMixin,
    ForcedLaborMixin,
    RoadSafetyMixin,
    InsuranceConditionsMixin,
    LdForecastMixin,
    CostCodesMixin,
    LdOverpaymentsMixin,
    AreaPermitsMixin,
    SafetyOfficerMixin,
    SociologistMixin,
    HealthServicesMixin,
    ToolboxTalksMixin,
    SensitizationTrainingMixin,
    CommunityLiaisonMixin,
    InsuranceAlterationsMixin,
    AreaActivitiesMixin,
    RegulatorInteractionsMixin,
    ContractExchangeRatesMixin,
    LandownerAgreementsMixin,
    GrievancesMixin,
    ChildLaborMixin,
    SectionalCompletionMixin,
    PestNuisanceMixin,
    RepatriationMixin,
    CurrencyProportionsMixin,
    IndexCorrectionsMixin,
    SitePropertyMixin,
    CommencementMixin,
    ForeignPersonnelMixin,
    PersonnelLeaveMixin,
    FoodstuffsMixin,
    ArmsAmmunitionMixin,
    AlcoholDrugsMixin,
    FuneralArrangementsMixin,
    WorkersOrganizationsMixin,
    ProgressEsMetricsMixin,
    NonDiscriminationMixin,
    InterpretationQueriesMixin,
    AccelerationProposalsMixin,
    AvoidableCostsMixin,
    RetentionSubstitutionsMixin,
    WorkPermitsMixin,
    AccommodationInspectionMixin,
    InductionTrainingMixin,
    EnvironmentalistMixin,
    VehicleConditionMixin,
    BlastingMixin,
    ExtractionAreasMixin,
    ProjectVehicleIncidentsMixin,
    NonProjectIncidentsMixin,
    SpillCleanupsMixin,
    BankSanctionsMixin,
    SanctionedParticipationMixin,
    WasteManagementMixin,
    CesmpComplianceMixin,
    UnresolvedEsIssuesMixin,
    BidValidityMixin,
    BondsMixin,
    MaterialsMixin,
    NextClaimMixin,
    PurchaseMixin,
    PlantHireMixin,
    MeasureBookMixin,
    EthicsRequirementsMixin,
    BidSecuritiesMixin,
    SiteDiaryMixin,
    ConsentPermitComplianceMixin,
    SeashDeclarationMixin,
    QuarryRelocationMixin,
    WorkerPpeMixin,
    WorkerAccommodationsMixin,
    GenderMetricMixin,
    SeaShPreventionTrainingMixin,
    GrievancesMetricMixin,
    ErosionControlMixin,
    DustControlMixin,
    WaterSwampProtectionMixin,
    HsmpComplianceMixin,
    AwardNotificationsMixin,
    AwardRejectionsMixin,
    BeneficialOwnershipMixin,
    MisprocurementMixin,
    NominatedPartiesMixin,
    SeashComplianceMixin,
    BankAuditMixin,
    PracticeClassificationsMixin,
    TreePlantingsMixin,
    UnpricedItemsMixin,
    RateBreakdownsMixin,
    VariationProgramsMixin,
    VariationRatesMixin,
    CompletionRequestsMixin,
    RateAdjustmentCapMixin,
    IncidentNotificationsMixin,
    EmploymentRecordsMixin,
    CyberSecurityMixin,
    CompensationEventsMixin,
    EmployerInsuranceMixin,
    LaborConditionsMixin,
    LocalLaborMixin,
    PersonnelTrainingMixin,
    StaffFacilitiesMixin,
    CodeOfConductMixin,
    KeyPersonnelMixin,
    CommissionsMixin,
    LoanSuspensionsMixin,
    SignageMixin,
    EnvironmentMixin,
    HealthSafetyMixin,
    TerminationsMixin,
    ContractDocumentsMixin,
    TerminationPaymentsMixin,
    LanguageLawMixin,
    FrustrationEventsMixin,
    ValueEngineeringMixin,
    VariationQuotationsMixin,
    VariationDecisionsMixin,
    FinalAccountsMixin,
    AdvanceUseMixin,
    InsuranceMixin,
    ProgramReportsMixin,
    DefectsMixin,
    SnaggingMixin,
    QcTestsMixin,
    WastageMixin,
    RateVarianceMixin,
    PreliminariesMixin,
    EarnedValueMixin,
    TenderBidsMixin,
    RetentionForecastMixin,
    ClaimCalendarMixin,
    AdvanceForecastMixin,
    TransmittalsMixin,
    ProcurementMixin,
    DefectTestsMixin,
    DefectChecksMixin,
    RepairsMixin,
    SubcontractApprovalsMixin,
    TemporaryWorksMixin,
    EventsFinalMixin,
    PaymentsPortfolioMixin,
    SubcontractorsMixin,
    BackupHomeContractMixin,
    BoqVariationsMixin,
    ClaimCreateMixin,
    ClaimPageMixin,
    ClaimActionsMixin,
    VariationsSettingsReportsMixin,
):
    """All page mixins as one base; App adds security and dispatch."""
