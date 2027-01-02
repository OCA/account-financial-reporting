// Copyright 2026 Tecnativa - Adasat Torres
// License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl.html).
import {Component, proxy, t, useProps} from "@odoo/owl";
import {AccountReportLines} from "../AccountReportLines/accountReportLines.esm";

export class AccountReportAgedPartnerBalance extends Component {
    static template = "account_financial_report.AccountReportAgedPartnerBalance";
    props = useProps({reportState: t.object()});
    static components = {AccountReportLines};

    setup() {
        this.reportState = this.props.reportState;
        this.state = proxy({collapsedPartners: {}});
    }

    get rows() {
        return this.reportState.filteredRows;
    }
    get columns() {
        return this.reportState.columns;
    }
    get options() {
        return this.reportState.options;
    }
    get percentageColumns() {
        return this.reportState.percentageColumns;
    }
    get partnerLabelColspan() {
        return this.columns.findIndex((column) => column.key === "ref_label");
    }
    get partnerBalanceColumns() {
        return this.columns.slice(this.partnerLabelColspan);
    }

    isPartnerOpen(partner) {
        return !this.state.collapsedPartners[partner.key];
    }
    togglePartner(partner) {
        this.state.collapsedPartners[partner.key] = this.isPartnerOpen(partner);
    }
}
