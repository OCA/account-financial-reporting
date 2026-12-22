// Copyright 2026 Tecnativa - Adasat Torres
// License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl.html).
import {Component, t, useProps} from "@odoo/owl";
import {AccountReportAgedPartnerBalance} from "./AccountReportAgedPartnerBalance/accountReportAgedPartnerBalance.esm";
import {AccountReportFilters} from "./AccountReportFilters/accountReportFilters.esm";
import {AccountReportGeneralLedger} from "./AccountReportGeneralLedger/accountReportGeneralLedger.esm";
import {AccountReportJournalLedger} from "./AccountReportJournalLedger/accountReportJournalLedger.esm";
import {AccountReportOpenItems} from "./AccountReportOpenItems/accountReportOpenItems.esm";
import {AccountReportSidebar} from "./AccountReportSidebar/accountReportSidebar.esm";
import {AccountReportTrialBalance} from "./AccountReportTrialBalance/accountReportTrialBalance.esm";
import {AccountReportVATReport} from "./AccountReportVATReport/accountReportVATReport.esm";
import {Pager} from "@web/core/pager/pager";

export class AccountReportContent extends Component {
    static template = "account_financial_report.AccountReportContent";

    static components = {
        AccountReportFilters,
        AccountReportAgedPartnerBalance,
        AccountReportTrialBalance,
        AccountReportGeneralLedger,
        AccountReportJournalLedger,
        AccountReportOpenItems,
        AccountReportVATReport,
        AccountReportSidebar,
        Pager,
    };

    props = useProps({
        reportState: t.object(),
    });

    components_map = {
        vat_report: AccountReportVATReport,
        open_items: AccountReportOpenItems,
        trial_balance: AccountReportTrialBalance,
        aged_partner_balance: AccountReportAgedPartnerBalance,
        general_ledger: AccountReportGeneralLedger,
        journal_ledger: AccountReportJournalLedger,
    };

    setup() {
        super.setup();
        this.reportState = this.props.reportState;
        this.reportState.sidebarOpen = false;
        this.reportState.selectedAccountPrefix = "";
        this.reportState.filteredRows = [];
        this.updateFilteredRows();
    }

    get filterByAccount() {
        return this.reportState.options.filterByAccount;
    }

    get sidebarOpen() {
        return this.reportState.sidebarOpen;
    }

    get pagination() {
        return this.reportState.pagination;
    }

    /** Count pagination units, which may be whole sections rather than rows. */
    get totalRows() {
        return this.paginationItems.length;
    }

    /** Apply the account prefix filter before report-specific grouping. */
    get accountRows() {
        const prefix = this.reportState.selectedAccountPrefix;
        if (!this.filterByAccount || !prefix) {
            return this.reportState.rows;
        }
        if (this.component?.filterRowsByAccount) {
            return this.component.filterRowsByAccount(this.reportState.rows, prefix);
        }
        return this.reportState.rows.filter((row) => {
            const code =
                row.account?.code ??
                row.values.find((value) => value.key === "code")?.value;
            return (
                code !== undefined &&
                code !== null &&
                String(code).trim().startsWith(prefix)
            );
        });
    }

    /**
     * Let each report component prepare its own pagination units.
     * Components without this optional static hook paginate source rows directly.
     */
    get paginationItems() {
        const rows = this.accountRows;
        return this.component?.getPaginationItems
            ? this.component.getPaginationItems(rows, this.reportState.options)
            : rows;
    }

    /**
     * Apply a sidebar selection and reset the page to avoid a stale offset.
     * @param {String} prefix Account prefix; an empty string clears the filter.
     */
    onAccountPrefixSelect(prefix) {
        this.reportState.selectedAccountPrefix = prefix;
        this.pagination.offset = 0;
        this.updateFilteredRows();
    }

    get component() {
        return this.components_map[this.reportState.options.reportType];
    }

    toggleSidebar() {
        this.reportState.sidebarOpen = !this.reportState.sidebarOpen;
    }

    /** Store the current page; the report component interprets its item shape. */
    updateFilteredRows() {
        const {offset, limit} = this.pagination;
        this.reportState.filteredRows = this.paginationItems.slice(
            offset,
            offset + limit
        );
    }

    onPagerUpdate({offset, limit}) {
        this.reportState.pagination.offset = offset;
        this.reportState.pagination.limit = limit;
        this.updateFilteredRows();
    }
}
