// Copyright 2026 Tecnativa - Adasat Torres
// License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl.html).
import {formatDate, parseDate} from "@web/core/l10n/dates";
import {Domain} from "@web/core/domain";
import {AccountReportController} from "./accountReportController.esm";
import {_t} from "@web/core/l10n/translation";
import {accountReportControllerRegistry} from "./registry.esm";

export class TrialBalanceController extends AccountReportController {
    getHeader() {
        return {
            company_name: this.datas.company_name,
            company_currency: this.datas.company_currency,
            currency_name: this.datas.currency_name,
            report_name: this.params.report_name,
        };
    }

    getFilters() {
        return [
            {
                key: "date_range",
                label: _t("Date Range"),
                value: _t(
                    "From: %s To: %s",
                    formatDate(parseDate(this.datas.date_from)),
                    formatDate(parseDate(this.datas.date_to))
                ),
            },
            {
                key: "hide_account_at_0",
                label: _t("Account at 0"),
                value: this.datas.hide_account_at_0 ? _t("Hide") : _t("Show"),
            },
            {
                key: "only_posted_moves",
                label: _t("Only Posted Moves"),
                value: this.datas.only_posted_moves
                    ? _t("Posted entries")
                    : _t("All entries"),
            },
            {
                key: "limit_hierarchy_level",
                label: _t("Limit hierarchy levels"),
                value: this.datas.limit_hierarchy_level
                    ? _t("Level %s", this.datas.show_hierarchy_level)
                    : _t("No limit"),
            },
        ];
    }
    getColumns() {
        const showPartnerDetails = this.datas.show_partner_details;
        if (!showPartnerDetails) return this._getTrialBalancesColumns();
        return this._getShowPartnerDetailsColumns();
    }

    getRows() {
        const showPartnerDetails = this.datas.show_partner_details;
        if (!showPartnerDetails && this.datas.trial_balance_grouped) {
            return this._getAnalyticBalances();
        }
        if (!showPartnerDetails) return this._getTrialBalances();
        return this._getShowPartnerDetails();
    }

    getSidebarAccounts(rows) {
        return rows.map((row) => ({
            code:
                row.account?.code ??
                row.values.find((cell) => cell.key === "code")?.value,
            name:
                row.account?.name ??
                row.values.find((cell) => cell.key === "account")?.value,
        }));
    }

    extraData() {
        const res = super.extraData();
        Object.assign(res, {
            options: this._getOptions(),
        });
        return res;
    }

    _getTrialBalancesColumns() {
        return [
            {
                key: "code",
                label: _t("Code"),
                show: true,
            },
            {
                key: "account",
                label: _t("Account"),
                show: true,
            },
            ...this._getCommonColumns(),
        ];
    }

    _getShowPartnerDetailsColumns() {
        return [
            {
                key: "partner",
                label: _t("Partner"),
                show: true,
            },
            ...this._getCommonColumns(),
        ];
    }

    _getTrialBalances() {
        const array = [];
        const currencyId = this.datas.company_currency_id;
        for (const trialBalance of this.datas.trial_balance) {
            const id = trialBalance.id;
            const hierarchy = this.datas.show_hierarchy
                ? {
                      level: trialBalance.level,
                      parentId: trialBalance.parent_id,
                      type: trialBalance.type,
                      completeCode: trialBalance.complete_code,
                  }
                : {};

            if (
                this.datas.show_hierarchy &&
                this.datas.limit_hierarchy_level &&
                (hierarchy.level >= this.datas.show_hierarchy_level ||
                    (this.datas.hide_parent_hierarchy_level &&
                        hierarchy.level !== this.datas.show_hierarchy_level - 1))
            ) {
                continue;
            }
            array.push({
                ...hierarchy,
                key: `${trialBalance.type || "account_type"}:${id}`,
                id: id,
                currencyId: trialBalance.currency_id
                    ? trialBalance.currency_id
                    : currencyId,
                values: [
                    {
                        key: "code",
                        value: trialBalance.code,
                        model:
                            trialBalance.type === "group_type"
                                ? "account.group"
                                : "account.account",
                        resId: id,
                        clickable: Boolean(id),
                        openType: "record",
                    },
                    {
                        key: "account",
                        value: trialBalance.name,
                        model:
                            trialBalance.type === "group_type"
                                ? "account.group"
                                : "account.account",
                        resId: id,
                        clickable: Boolean(id),
                        openType: "record",
                    },
                    ...(trialBalance.type === "group_type"
                        ? this._getTotalValues(trialBalance)
                        : this._getCommonRows(trialBalance, id)),
                ],
            });
        }
        return array;
    }

    _getAnalyticBalances() {
        return this.datas.trial_balance_grouped.flatMap((group) =>
            group.account_data.map((account) => ({
                key: `analytic_${group.id}_account_${account.id}`,
                id: account.id,
                analyticId: group.id,
                analyticName: group.name,
                currencyId: account.currency_id || this.datas.company_currency_id,
                values: [
                    {
                        key: "code",
                        value: account.code,
                        model: "account.account",
                        resId: account.id,
                        clickable: Boolean(account.id),
                        openType: "record",
                    },
                    {
                        key: "account",
                        value: account.name,
                        model: "account.account",
                        resId: account.id,
                        clickable: Boolean(account.id),
                        openType: "record",
                    },
                    ...this._getCommonRows(account, account.id).map((cell) => ({
                        ...cell,
                        domain: Domain.and([
                            cell.domain,
                            [
                                [
                                    "analytic_account_ids",
                                    "=",
                                    group.id > 0 ? group.id : false,
                                ],
                            ],
                        ]).toList(),
                    })),
                ],
            }))
        );
    }

    _getAnalyticTotal(data) {
        return {
            currencyId: this.datas.company_currency_id,
            values: [
                {key: "code", value: ""},
                {key: "account", value: data.name},
                ...this._getTotalValues(data),
            ],
        };
    }

    _getShowPartnerDetails() {
        const array = [];
        const currencyId = this.datas.company_currency_id;
        for (const amount of Object.entries(this.datas.total_amount)) {
            var account = this.datas.accounts_data[amount[0]];
            const partners = [];
            const partnerIds = Object.keys(this.datas.partners_data);
            for (const id of partnerIds) {
                if (!amount[1][id]) continue;
                var partnerData = amount[1][id];
                partners.push({
                    id: parseInt(id, 10),
                    currencyId: partnerData.currency_id
                        ? partnerData.currency_id
                        : currencyId,
                    values: [
                        {
                            key: "partner",
                            value: partnerData.partner_name,
                            model: "res.partner",
                            resId: parseInt(id, 10),
                            clickable: parseInt(id, 10) > 0,
                            openType: "record",
                        },
                        ...this._getCommonRows(
                            partnerData,
                            parseInt(amount[0], 10),
                            parseInt(id, 10)
                        ),
                    ],
                });
            }
            array.push({
                id: parseInt(amount[0], 10),
                currencyId: account.currency_id ? account.currency_id : currencyId,
                account: {
                    code: account.code,
                    name: account.name,
                },
                partners: partners,
                values: this._getTotalValues(amount[1]),
            });
        }
        return array;
    }

    _getOptions() {
        return {
            showPartnerDetails: this.datas.show_partner_details,
            reportType: this.params.report_type,
            filterByAccount: true,
            companyCurrencyId: this.datas.company_currency_id,
            analyticGroups: this.datas.trial_balance_grouped
                ? this.datas.trial_balance_grouped.map((group) => ({
                      id: group.id,
                      total: this._getAnalyticTotal(group),
                  }))
                : false,
            analyticTotal: this.datas.trial_balance_grouped
                ? this._getAnalyticTotal(this.datas.total_amount_grouped)
                : false,
            showHierarchy: Boolean(this.datas.show_hierarchy),
            showHierarchyLevel: this.datas.show_hierarchy_level,
        };
    }

    _getCommonColumns() {
        return [
            {
                key: "initial_balance",
                label: _t("Initial balance"),
                show: true,
                type: "monetary",
            },
            {
                key: "debit",
                label: _t("Debit"),
                show: true,
                type: "monetary",
            },
            {
                key: "credit",
                label: _t("Credit"),
                show: true,
                type: "monetary",
            },
            {
                key: "period_balance",
                label: _t("Period Balance"),
                show: true,
                type: "monetary",
            },
            {
                key: "ending_balance",
                label: _t("Ending Balance"),
                show: true,
                type: "monetary",
            },
            {
                key: "initial_currency_balance",
                label: _t("Initial Curr Balance"),
                show: this.datas.foreign_currency,
                type: "monetary",
            },
            {
                key: "ending_currency_balance",
                label: _t("Ending Curr Balance"),
                show: this.datas.foreign_currency,
                type: "monetary",
            },
        ];
    }

    _getCommonRows(data, accountId = null, partnerId = null) {
        return [
            {
                key: "initial_balance",
                value: data.initial_balance,
                domain: this._domain("initial_balance", accountId, partnerId),
                clickable: data.initial_balance !== 0.0,
                openType: "records",
                model: "account.move.line",
            },
            {
                key: "debit",
                value: data.debit,
                domain: this._domain("debit", accountId, partnerId),
                clickable: data.debit !== 0.0,
                openType: "records",
                model: "account.move.line",
            },
            {
                key: "credit",
                value: data.credit,
                domain: this._domain("credit", accountId, partnerId),
                clickable: data.credit !== 0.0,
                openType: "records",
                model: "account.move.line",
            },
            {
                key: "period_balance",
                value: data.balance,
                domain: this._domain("period_balance", accountId, partnerId),
                clickable: data.balance !== 0.0,
                openType: "records",
                model: "account.move.line",
            },
            {
                key: "ending_balance",
                value: data.ending_balance,
                domain: this._domain("ending_balance", accountId, partnerId),
                clickable: data.ending_balance !== 0.0,
                openType: "records",
                model: "account.move.line",
            },
            {
                key: "initial_currency_balance",
                value: data.initial_currency_balance,
                domain: this._domain("initial_currency_balance", accountId, partnerId),
                clickable: data.initial_currency_balance !== 0.0,
                openType: "records",
                model: "account.move.line",
            },
            {
                key: "ending_currency_balance",
                value: data.ending_currency_balance,
                domain: this._domain("ending_currency_balance", accountId, partnerId),
                clickable: data.ending_currency_balance !== 0.0,
                openType: "records",
                model: "account.move.line",
            },
        ];
    }

    _getTotalValues(data) {
        return [
            {
                key: "initial_balance",
                value: data.initial_balance,
            },
            {
                key: "debit",
                value: data.debit,
            },
            {
                key: "credit",
                value: data.credit,
            },
            {
                key: "period_balance",
                value: data.balance,
            },
            {
                key: "ending_balance",
                value: data.ending_balance,
            },
            {
                key: "initial_currency_balance",
                value: data.initial_currency_balance,
            },
            {
                key: "ending_currency_balance",
                value: data.ending_currency_balance,
            },
        ];
    }

    _getDateDomain(key) {
        const fiscalYearDomain = [
            "|",
            ["account_id.include_initial_balance", "=", true],
            ["date", ">=", this.datas.fy_start_date],
        ];
        if (["initial_balance", "initial_currency_balance"].includes(key)) {
            return [["date", "<", this.datas.date_from], ...fiscalYearDomain];
        }
        if (["ending_balance", "ending_currency_balance"].includes(key)) {
            return [["date", "<=", this.datas.date_to], ...fiscalYearDomain];
        }
        const field = {
            debit: "debit",
            credit: "credit",
            period_balance: "balance",
        }[key];
        const domain = [
            ["date", ">=", this.datas.date_from],
            ["date", "<=", this.datas.date_to],
        ];
        return field ? [...domain, [field, "!=", 0]] : domain;
    }

    _getAccountDomain(key, accountId) {
        const domain = Domain.and([
            [["account_id", "=", accountId]],
            this._getDateDomain(key),
        ]);
        const balanceKeys = [
            "initial_balance",
            "initial_currency_balance",
            "ending_balance",
            "ending_currency_balance",
        ];
        if (
            accountId !== this.datas.unaffected_earnings_account ||
            !balanceKeys.includes(key)
        ) {
            return domain;
        }
        return Domain.or([
            domain,
            [
                ["account_id.include_initial_balance", "=", false],
                ["date", "<", this.datas.fy_start_date],
            ],
        ]);
    }

    _getCommonDomain(partnerId) {
        const domain = [
            [
                "parent_state",
                "in",
                this.datas.only_posted_moves ? ["posted"] : ["posted", "draft"],
            ],
        ];
        if (this.datas.company_id) {
            domain.push(["company_id", "=", this.datas.company_id]);
        }
        if (this.datas.journal_ids && this.datas.journal_ids.length > 0) {
            domain.push(["journal_id", "in", this.datas.journal_ids]);
        }
        if (this.datas.show_partner_details) {
            domain.push(["partner_id", "=", partnerId || false]);
            domain.push([
                "account_id.account_type",
                "in",
                ["asset_receivable", "liability_payable"],
            ]);
        }
        if (this.datas.partner_ids && this.datas.partner_ids.length > 0) {
            domain.push(["partner_id", "in", this.datas.partner_ids]);
        }
        return domain;
    }

    _domain(key, accountId = null, partnerId = null) {
        return Domain.and([
            this._getAccountDomain(key, accountId),
            this._getCommonDomain(partnerId),
        ]).toList();
    }
}

accountReportControllerRegistry.add("trial_balance", TrialBalanceController);
