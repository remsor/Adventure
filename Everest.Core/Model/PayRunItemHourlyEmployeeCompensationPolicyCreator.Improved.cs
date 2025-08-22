using Everest.Core.Infrastructure.nHibernate;
using Everest.Core.Repositories;
using Everest.Core.Specifications;
using Everest.ReferenceTableCodes;
using System;
using System.Collections.Generic;
using System.Linq;

namespace Everest.Core.Model
{
    public class PayRunItemHourlyEmployeeCompensationPolicyCreator : IPayRunItemEmployeeCompensationPolicyCreator
    {
        private const int EFFECTIVE_DATE_OFFSET_DAYS = 1;
        
        private readonly IPayrollInstructionOverrideRetriever _payrollInstructionOverrideRetriever;
        private readonly IStandardPayRateRetriever _standardPayRateRetriever;
        private readonly IStandardPayRateEffectivitiesRetriever _standardPayRateEffectivitiesRetriever;
        private readonly IPayRunItemOverrideRetriever _payRunItemOverrideRetriever;
        private readonly IBasicRepository _basicRepository;
        private readonly IProvincialMinimumWageRateRepository _provincialMinimumWageRateRepository;

        public PayRunItemHourlyEmployeeCompensationPolicyCreator(
            IPayrollInstructionOverrideRetriever payrollInstructionOverrideRetriever,
            IStandardPayRateRetriever standardPayRateRetriever,
            IStandardPayRateEffectivitiesRetriever standardPayRateEffectivitiesRetriever,
            IPayRunItemOverrideRetriever payRunItemOverrideRetriever,
            IBasicRepository basicRepository,
            IProvincialMinimumWageRateRepository provincialMinimumWageRateRepository)
        {
            _payrollInstructionOverrideRetriever = payrollInstructionOverrideRetriever ?? throw new ArgumentNullException(nameof(payrollInstructionOverrideRetriever));
            _standardPayRateRetriever = standardPayRateRetriever ?? throw new ArgumentNullException(nameof(standardPayRateRetriever));
            _standardPayRateEffectivitiesRetriever = standardPayRateEffectivitiesRetriever ?? throw new ArgumentNullException(nameof(standardPayRateEffectivitiesRetriever));
            _payRunItemOverrideRetriever = payRunItemOverrideRetriever ?? throw new ArgumentNullException(nameof(payRunItemOverrideRetriever));
            _basicRepository = basicRepository ?? throw new ArgumentNullException(nameof(basicRepository));
            _provincialMinimumWageRateRepository = provincialMinimumWageRateRepository ?? throw new ArgumentNullException(nameof(provincialMinimumWageRateRepository));
        }

        public IEnumerable<PayRunItem> CreatePayRunItemEmployeeCompensationPolicy(
            PayRunItem payRunItem, 
            IEnumerable<EmployeeCompensationPolicy> employeeCompensationPolicies, 
            IList<PayRunItemOverride> payRunItemOverrides)
        {
            ValidateInputParameters(payRunItem, employeeCompensationPolicies, payRunItemOverrides);

            var payRunItems = new List<PayRunItem> { payRunItem };
            var (firstPolicy, secondPolicy) = GetOrderedPolicies(employeeCompensationPolicies);

            if (firstPolicy == null)
                return payRunItems;

            return secondPolicy == null 
                ? ProcessSinglePolicy(payRunItem, firstPolicy, payRunItemOverrides, payRunItems)
                : ProcessMultiplePolicies(payRunItem, firstPolicy, secondPolicy, payRunItemOverrides, payRunItems);
        }

        private void ValidateInputParameters(
            PayRunItem payRunItem, 
            IEnumerable<EmployeeCompensationPolicy> employeeCompensationPolicies, 
            IList<PayRunItemOverride> payRunItemOverrides)
        {
            if (payRunItem == null)
                throw new ArgumentNullException(nameof(payRunItem));
            if (employeeCompensationPolicies == null)
                throw new ArgumentNullException(nameof(employeeCompensationPolicies));
            if (payRunItemOverrides == null)
                throw new ArgumentNullException(nameof(payRunItemOverrides));
        }

        private List<PayRunItem> ProcessSinglePolicy(
            PayRunItem payRunItem, 
            EmployeeCompensationPolicyHourly firstPolicy, 
            IList<PayRunItemOverride> payRunItemOverrides,
            List<PayRunItem> payRunItems)
        {
            var defaultPolicy = GetDefaultPolicy(payRunItem, firstPolicy, null);
            ApplyPolicyOnPayRunItem(payRunItem, defaultPolicy, payRunItemOverrides);

            if (ShouldSplitForStandardPolicy(firstPolicy, payRunItem))
            {
                return HandleStandardPolicySplit(payRunItem, firstPolicy, payRunItemOverrides);
            }

            if (firstPolicy.IsProvincialMinimumWage)
            {
                return HandleProvincialMinimumWagePolicySplit(payRunItem, firstPolicy, payRunItemOverrides);
            }

            return payRunItems;
        }

        private List<PayRunItem> ProcessMultiplePolicies(
            PayRunItem payRunItem, 
            EmployeeCompensationPolicyHourly firstPolicy, 
            EmployeeCompensationPolicyHourly secondPolicy,
            IList<PayRunItemOverride> payRunItemOverrides,
            List<PayRunItem> payRunItems)
        {
            var defaultPolicy = GetDefaultPolicy(payRunItem, firstPolicy, secondPolicy);
            ApplyPolicyOnPayRunItem(payRunItem, defaultPolicy, payRunItemOverrides);

            // Case: Second policy exists and not using specific pay rate
            if (!payRunItem.IsSpecificPayRate())
            {
                SetPayRunItemSplitStatus(payRunItem, PayRunItemSplitStatusCode.FirstHalf);
                var splitPayRunItemItem = CreateSplitPayRunItem(payRunItem, payRunItemOverrides, secondPolicy, secondPolicy.EffectiveDate);
                payRunItems.Add(splitPayRunItemItem);
            }

            return payRunItems;
        }

        private (EmployeeCompensationPolicyHourly firstPolicy, EmployeeCompensationPolicyHourly secondPolicy) GetOrderedPolicies(IEnumerable<EmployeeCompensationPolicy> policies)
        {
            var ordered = policies
                .OfType<EmployeeCompensationPolicyHourly>()
                .OrderBy(p => p.EffectiveDate)
                .ToList();

            return (ordered.FirstOrDefault(), ordered.Skip(1).FirstOrDefault());
        }

        private List<PayRunItem> HandleProvincialMinimumWagePolicySplit(PayRunItem payRunItem, EmployeeCompensationPolicyHourly policy, IList<PayRunItemOverride> overrides)
        {
            var payRunItems = new List<PayRunItem> { payRunItem };
            var regionId = GetEmployeeRegionId(payRunItem);
            
            if (regionId == null)
                return payRunItems;

            var effectiveMinimumWage = _provincialMinimumWageRateRepository.FetchByRegionIdAndReferenceDate(
                regionId.Value, 
                payRunItem.PayRun.PayPeriodStartDate);

            if (effectiveMinimumWage == null)
                return payRunItems;

            var splitPayRunItemItem = CreateSplitPayRunItem(payRunItem, overrides, policy, effectiveMinimumWage.EffectiveStartDate);

            return UpdatePayRunItems(payRunItem, payRunItems, splitPayRunItemItem);
        }

        private bool ShouldSplitForStandardPolicy(EmployeeCompensationPolicyHourly firstPolicy, PayRunItem payRunItem)
        {
            return firstPolicy.IsStandard && firstPolicy.EffectiveDate <= payRunItem.PayRun.PayPeriodStartDate;
        }

        private List<PayRunItem> HandleStandardPolicySplit(PayRunItem payRunItem, EmployeeCompensationPolicyHourly policy, IList<PayRunItemOverride> overrides)
        {
            var payRunItems = new List<PayRunItem> { payRunItem };

            var effectiveGrid = _standardPayRateEffectivitiesRetriever.FindFor(
                payRunItem.PayRun.Organization.StandardPayRateEffectivities,
                payRunItem.PayRun.PayPeriodStartDate.AddDays(EFFECTIVE_DATE_OFFSET_DAYS),
                payRunItem.PayRun.PayPeriodEndDate);

            if (effectiveGrid == null)
                return payRunItems;

            var splitPayRunItemItem = CreateSplitPayRunItem(payRunItem, overrides, policy, effectiveGrid.EffectiveDate);

            return UpdatePayRunItems(payRunItem, payRunItems, splitPayRunItemItem);
        }

        private List<PayRunItem> UpdatePayRunItems(PayRunItem payRunItem, List<PayRunItem> payRunItems, PayRunItem splitPayRunItemItem)
        {
            if (payRunItem.IsSpecificPayRate())
            {
                if (payRunItem.IsUsingNewPayRate())
                {
                    splitPayRunItemItem.InputValue = payRunItem.InputValue;
                    return new List<PayRunItem> { splitPayRunItemItem };
                }
            }
            else
            {
                SetPayRunItemSplitStatus(payRunItem, PayRunItemSplitStatusCode.FirstHalf);
                payRunItems.Add(splitPayRunItemItem);
            }

            return payRunItems;
        }

        private static EmployeeCompensationPolicyHourly GetDefaultPolicy(PayRunItem payRunItem, EmployeeCompensationPolicyHourly firstPolicy, EmployeeCompensationPolicyHourly secondPolicy)
        {
            if (payRunItem.IsSpecificPayRate() && secondPolicy != null && payRunItem.IsUsingNewPayRate())
                return secondPolicy;

            return firstPolicy;
        }

        private void ApplyPolicyOnPayRunItem(PayRunItem payRunItem, EmployeeCompensationPolicyHourly employeeCompensationPolicyHourly, IList<PayRunItemOverride> payRunItemOverrides)
        {
            SetPayRunItemEmployeeCompensationPolicy(payRunItem, employeeCompensationPolicyHourly, GetEffectiveDateToUse(payRunItem, employeeCompensationPolicyHourly));

            var payRunItemOverride = _payRunItemOverrideRetriever.FindFor(payRunItem, payRunItemOverrides, employeeCompensationPolicyHourly);

            if (payRunItemOverride != null)
            {
                ApplyOverrideToPayRunItem(payRunItem, payRunItemOverride);
            }
        }

        private void ApplyOverrideToPayRunItem(PayRunItem payRunItem, PayRunItemOverride payRunItemOverride)
        {
            payRunItem.InputValue = payRunItemOverride.InputValue;
            payRunItem.CompensationValue = payRunItemOverride.CompensationValue;
            payRunItem.IsProtected = payRunItemOverride.IsProtected;
            payRunItem.ExternalSystemImportValue = payRunItemOverride.ExternalSystemImportValue;
            payRunItem.ExternalSystem = payRunItemOverride.ExternalSystem;
        }

        private DateTime GetEffectiveDateToUse(PayRunItem payRunItem, EmployeeCompensationPolicyHourly employeeCompensationPolicyHourly)
        {
            if (employeeCompensationPolicyHourly.IsStandard)
            {
                var effectivePayGrid = _standardPayRateEffectivitiesRetriever.FindForEffective(
                    payRunItem.PayRun.Organization.StandardPayRateEffectivities,
                    payRunItem.PayRun.PayPeriodStartDate);

                if (effectivePayGrid != null && employeeCompensationPolicyHourly.EffectiveDate < effectivePayGrid.EffectiveDate)
                {
                    return effectivePayGrid.EffectiveDate;
                }
            }

            return employeeCompensationPolicyHourly.EffectiveDate;
        }

        private PayRunItem CreateSplitPayRunItem(PayRunItem payRunItem, IList<PayRunItemOverride> payRunItemOverrides, EmployeeCompensationPolicyHourly employeeCompensationPolicyHourly, DateTime effectiveDate)
        {
            var payrollInstructionOverride = _payrollInstructionOverrideRetriever.FindFor(
                payRunItem.PayRunItemGroup.PayRunEmployee.PayRun.Organization,
                payRunItem.PayRunItemGroup.Department,
                payRunItem.PayRunItemGroup.PayRunEmployee.Employee,
                payRunItem.PayrollInstruction,
                payRunItem.PayRunItemGroup.PayRunEmployee.PayRun);

            var newPayRunItem = CreateNewPayRunItem(payRunItem, payrollInstructionOverride);

            SetPayRunItemEmployeeCompensationPolicy(newPayRunItem, employeeCompensationPolicyHourly, effectiveDate);
            SetPayRunItemSplitStatus(newPayRunItem, PayRunItemSplitStatusCode.SecondHalf);

            ConfigureAccrualSettings(payRunItem, newPayRunItem);
            ApplyOverridesToNewPayRunItem(newPayRunItem, payRunItemOverrides, employeeCompensationPolicyHourly, payRunItem);

            return newPayRunItem;
        }

        private PayRunItem CreateNewPayRunItem(PayRunItem payRunItem, dynamic payrollInstructionOverride)
        {
            return new PayRunItem
            {
                OrganizationPayrollInstruction = payRunItem.OrganizationPayrollInstruction,
                PayrollInstruction = payRunItem.PayrollInstruction,
                PayRunItemGroup = payRunItem.PayRunItemGroup,
                OriginalValue = payRunItem.InputValue,
                Formula = payrollInstructionOverride.GetEffectiveFormula() ?? string.Empty,
                FormulaDependencies = payrollInstructionOverride.GetEffectiveFormulaDependencies() ?? string.Empty,
            };
        }

        private void ConfigureAccrualSettings(PayRunItem payRunItem, PayRunItem newPayRunItem)
        {
            if (payRunItem.PayrollInstruction.EarningDetails != null)
                newPayRunItem.AllowWithdrawAllFromAccrual = payRunItem.PayrollInstruction.EarningDetails.AllowWithdrawAllFromAccrual;
        }

        private void ApplyOverridesToNewPayRunItem(PayRunItem newPayRunItem, IList<PayRunItemOverride> payRunItemOverrides, EmployeeCompensationPolicyHourly employeeCompensationPolicyHourly, PayRunItem originalPayRunItem)
        {
            var payRunItemOverride = _payRunItemOverrideRetriever.FindFor(newPayRunItem, payRunItemOverrides, employeeCompensationPolicyHourly);

            if (payRunItemOverride != null)
            {
                ApplyOverrideToNewPayRunItem(newPayRunItem, payRunItemOverride);
            }
            else
            {
                SetDefaultValuesForNewPayRunItem(newPayRunItem, originalPayRunItem);
            }
        }

        private void ApplyOverrideToNewPayRunItem(PayRunItem newPayRunItem, PayRunItemOverride payRunItemOverride)
        {
            newPayRunItem.InputValue = payRunItemOverride.InputValue;
            newPayRunItem.CompensationValue = payRunItemOverride.CompensationValue;
            newPayRunItem.IsManualAddition = payRunItemOverride.IsManualAddition;
            newPayRunItem.IsProtected = payRunItemOverride.IsProtected;

            if (newPayRunItem.AllowWithdrawAllFromAccrual)
                newPayRunItem.WithdrawAllFromAccrual = payRunItemOverride.WithdrawAllFromAccrual;
        }

        private void SetDefaultValuesForNewPayRunItem(PayRunItem newPayRunItem, PayRunItem originalPayRunItem)
        {
            newPayRunItem.InputValue = 0;
            newPayRunItem.IsProtected = originalPayRunItem.IsProtected;
        }

        private void SetPayRunItemSplitStatus(PayRunItem payRunItem, string splitStatusCode)
        {
            payRunItem.SplitStatus = _basicRepository.FetchByCode<PayRunItemSplitStatus>(splitStatusCode);
        }

        private void SetPayRunItemEmployeeCompensationPolicy(PayRunItem payRunItem, EmployeeCompensationPolicyHourly employeeCompensationPolicyHourly, DateTime effectiveDate)
        {
            var payRunItemEmployeeCompensationPolicy = new PayRunItemEmployeeCompensationPolicy
            {
                EmployeeCompensationPolicy = employeeCompensationPolicyHourly,
                PayRunItem = payRunItem
            };

            if (employeeCompensationPolicyHourly.IsStandard)
            {
                UpdatePayRunItemForStandardPayRate(payRunItem, employeeCompensationPolicyHourly, effectiveDate, payRunItemEmployeeCompensationPolicy);
            }
            else if (employeeCompensationPolicyHourly.IsProvincialMinimumWage)
            {
                UpdatePayRunItemForProvincialMinimumWage(payRunItem, employeeCompensationPolicyHourly, effectiveDate, payRunItemEmployeeCompensationPolicy);
            }
            else
            {
                payRunItem.CompensationValue = employeeCompensationPolicyHourly.CustomPayRate;
            }

            payRunItem.PayRunItemEmployeeCompensationPolicies = new List<PayRunItemEmployeeCompensationPolicy> { payRunItemEmployeeCompensationPolicy };
        }

        private void UpdatePayRunItemForStandardPayRate(PayRunItem payRunItem, EmployeeCompensationPolicyHourly employeeCompensationPolicyHourly, DateTime effectiveDate, PayRunItemEmployeeCompensationPolicy payRunItemEmployeeCompensationPolicy)
        {
            var standardPayRate = _standardPayRateRetriever.FindEffective(payRunItem, employeeCompensationPolicyHourly.StandardPayRateClass, effectiveDate);
            payRunItem.CompensationValue = standardPayRate?.PayRate ?? 0;
            payRunItemEmployeeCompensationPolicy.IsStandard = true;
            payRunItemEmployeeCompensationPolicy.StandardPayRate = standardPayRate;
        }

        private void UpdatePayRunItemForProvincialMinimumWage(PayRunItem payRunItem, EmployeeCompensationPolicyHourly employeeCompensationPolicyHourly, DateTime effectiveDate, PayRunItemEmployeeCompensationPolicy payRunItemEmployeeCompensationPolicy)
        {
            var regionId = GetEmployeeRegionId(payRunItem);
            
            if (regionId == null)
            {
                payRunItem.CompensationValue = 0;
                return;
            }

            var provincialMinimumWage = _provincialMinimumWageRateRepository.FetchByRegionIdAndReferenceDate(regionId.Value, effectiveDate);
            
            if (provincialMinimumWage == null)
            {
                payRunItem.CompensationValue = 0;
            }
            else
            {
                payRunItem.CompensationValue = provincialMinimumWage.PayRate;
                payRunItemEmployeeCompensationPolicy.ProvincialMinimumWageRate = provincialMinimumWage;
            }
        }

        private Guid? GetEmployeeRegionId(PayRunItem payRunItem)
        {
            // Use consistent region access pattern
            return payRunItem?.PayRunEmployee?.Employee?.RegionOfWork?.ObjId;
        }
    }
}