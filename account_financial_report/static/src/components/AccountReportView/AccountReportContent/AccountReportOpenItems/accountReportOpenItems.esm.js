// Copyright 2026 Tecnativa - Adasat Torres
// License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl.html).
import {Component, t, useProps} from "@odoo/owl";
import {AccountReportLines} from "../AccountReportLines/accountReportLines.esm";

export class AccountReportOpenItems extends Component {
    static template = "account_financial_report.AccountReportOpenItems";
    props = useProps({reportState: t.object()});
    static components = {AccountReportLines};

    get rows() {
        return this.props.reportState.filteredRows;
    }
    get columns() {
        return this.props.reportState.columns.filter((column) => column.show);
    }
}
