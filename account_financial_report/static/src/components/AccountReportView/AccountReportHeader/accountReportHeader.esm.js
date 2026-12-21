// Copyright 2026 Tecnativa - Adasat Torres
// License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl.html).
import {Component, t, useProps} from "@odoo/owl";

export class AccountReportHeader extends Component {
    static template = "account_financial_report.AccountReportHeader";

    props = useProps({
        reportState: t.object(),
    });

    setup() {
        super.setup();
        this.reportState = this.props.reportState;
    }

    get report_name() {
        return this.reportState.header.report_name;
    }

    get company_name() {
        return this.reportState.header.company_name;
    }

    get currency_name() {
        return this.reportState.header.currency_name;
    }

    get currency() {
        return this.reportState.header.currency;
    }

    get currency_model() {
        return this.reportState.header.currency_model;
    }
}
