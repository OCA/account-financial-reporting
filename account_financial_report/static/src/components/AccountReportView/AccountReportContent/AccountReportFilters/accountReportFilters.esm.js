// Copyright 2026 Tecnativa - Adasat Torres
// License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl.html).
import {Component, useState} from "@odoo/owl";

export class AccountReportFilters extends Component {
    static template = "account_financial_report.AccountReportFilters";

    static props = {
        reportState: Object,
    };

    setup() {
        super.setup();
        this.reportState = this.props.reportState;
        this.state = useState({open: true});
    }

    toggleFilters() {
        this.state.open = !this.state.open;
    }

    get filters() {
        return this.reportState.filters;
    }
}
