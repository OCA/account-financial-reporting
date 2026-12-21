// Copyright 2026 Tecnativa - Adasat Torres
// License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl.html).
import {Component, proxy, t, useProps} from "@odoo/owl";

export class AccountReportFilters extends Component {
    static template = "account_financial_report.AccountReportFilters";

    props = useProps({
        reportState: t.object(),
    });

    setup() {
        super.setup();
        this.reportState = this.props.reportState;
        this.state = proxy({open: true});
    }

    toggleFilters() {
        this.state.open = !this.state.open;
    }

    get filters() {
        return this.reportState.filters;
    }
}
